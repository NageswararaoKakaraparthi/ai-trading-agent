import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)

from app.config import settings
from app.models.schemas import SignalType
from app.services.indicators import FEATURE_COLUMNS, compute_technical_indicators
from app.services.market_data import fetch_market_data
from app.utils.logger import get_logger

logger = get_logger(__name__)

CLASSES = [SignalType.BUY.value, SignalType.HOLD.value, SignalType.SELL.value]


class TradingMLModel:
    def __init__(self):
        self.model_path = Path(settings.MODEL_PATH)
        self.metrics_path = Path(settings.METRICS_PATH)
        self.model: Optional[RandomForestClassifier] = None
        self.metrics: Optional[Dict[str, Any]] = None
        self._load_if_exists()

    def _load_if_exists(self) -> None:
        if self.model_path.exists() and self.metrics_path.exists():
            try:
                self.model = joblib.load(self.model_path)
                self.metrics = json.loads(self.metrics_path.read_text(encoding="utf-8"))
                logger.info(f"Loaded Random Forest model from {self.model_path}")
            except Exception as exc:
                logger.warning(f"Failed to load saved model: {exc}")
                self.model = None
                self.metrics = None

    def is_loaded(self) -> bool:
        return self.model is not None and self.metrics is not None

    def _prepare_labeled_frames(
        self,
        symbols: List[str],
        period: str = "5y",
        horizon_days: int = 5,
        buy_threshold: float = 0.015,
        sell_threshold: float = -0.015,
    ) -> Tuple[pd.DataFrame, pd.DataFrame, List[str]]:
        train_parts: List[pd.DataFrame] = []
        test_parts: List[pd.DataFrame] = []
        used_symbols: List[str] = []

        for sym in symbols:
            try:
                mkt = fetch_market_data(sym, period=period, interval="1d")
                raw_df = mkt["dataframe"]
                if len(raw_df) < 120:
                    logger.warning(f"Skipping {sym}: insufficient bars ({len(raw_df)})")
                    continue

                ind_df = compute_technical_indicators(raw_df)
                # Forward return using strictly future close for label creation only
                ind_df["fwd_return"] = ind_df["close"].shift(-horizon_days) / ind_df["close"] - 1.0
                ind_df["symbol"] = sym

                clean = ind_df.dropna(subset=FEATURE_COLUMNS + ["fwd_return"]).reset_index(drop=True)
                if len(clean) < 80:
                    continue

                def _label(r: float) -> str:
                    if r >= buy_threshold:
                        return SignalType.BUY.value
                    if r <= sell_threshold:
                        return SignalType.SELL.value
                    return SignalType.HOLD.value

                clean["target"] = clean["fwd_return"].apply(_label)

                # Chronological 80/20 split with embargo gap of horizon_days to eliminate overlap leakage
                split_idx = int(len(clean) * 0.80)
                embargo_end = min(len(clean), split_idx + horizon_days)
                tr = clean.iloc[:split_idx].copy()
                te = clean.iloc[embargo_end:].copy()

                if len(tr) >= 30 and len(te) >= 10:
                    train_parts.append(tr)
                    test_parts.append(te)
                    used_symbols.append(sym)
            except Exception as exc:
                logger.warning(f"Error preparing training data for {sym}: {exc}")

        if not train_parts or not test_parts:
            raise ValueError("Failed to prepare sufficient training/testing data from market symbols.")

        train_df = pd.concat(train_parts, ignore_index=True).sort_values("date").reset_index(drop=True)
        test_df = pd.concat(test_parts, ignore_index=True).sort_values("date").reset_index(drop=True)
        return train_df, test_df, used_symbols

    def train(
        self,
        symbols: Optional[List[str]] = None,
        period: str = "5y",
        horizon_days: int = 5,
        buy_threshold: float = 0.018,
        sell_threshold: float = -0.018,
    ) -> Dict[str, Any]:
        target_symbols = symbols or [
            "RELIANCE.NS",
            "TCS.NS",
            "INFY.NS",
            "HDFCBANK.NS",
            "ICICIBANK.NS",
            "SBIN.NS",
        ]

        train_df, test_df, used_symbols = self._prepare_labeled_frames(
            symbols=target_symbols,
            period=period,
            horizon_days=horizon_days,
            buy_threshold=buy_threshold,
            sell_threshold=sell_threshold,
        )

        X_train = train_df[FEATURE_COLUMNS].astype(float)
        y_train = train_df["target"]
        X_test = test_df[FEATURE_COLUMNS].astype(float)
        y_test = test_df["target"]

        clf = RandomForestClassifier(
            n_estimators=300,
            max_depth=6,
            min_samples_leaf=20,
            min_samples_split=40,
            max_features="sqrt",
            class_weight={"BUY": 1.2, "HOLD": 0.9, "SELL": 1.5},
            random_state=42,
            n_jobs=-1,
        )
        clf.fit(X_train, y_train)

        y_pred = clf.predict(X_test)
        acc = float(accuracy_score(y_test, y_pred))
        p_macro, r_macro, f1_macro, _ = precision_recall_fscore_support(
            y_test, y_pred, labels=CLASSES, average="macro", zero_division=0
        )
        p_weighted, r_weighted, f1_weighted, _ = precision_recall_fscore_support(
            y_test, y_pred, labels=CLASSES, average="weighted", zero_division=0
        )

        report = classification_report(y_test, y_pred, labels=CLASSES, output_dict=True, zero_division=0)
        per_class: Dict[str, Dict[str, float]] = {}
        for cls in CLASSES:
            cls_rep = report.get(cls, {})
            per_class[cls] = {
                "precision": round(float(cls_rep.get("precision", 0.0)), 4),
                "recall": round(float(cls_rep.get("recall", 0.0)), 4),
                "f1_score": round(float(cls_rep.get("f1-score", 0.0)), 4),
                "support": int(cls_rep.get("support", 0)),
            }

        cm = confusion_matrix(y_test, y_pred, labels=CLASSES).tolist()
        importances = [
            {"feature": feat, "importance": round(float(imp), 4)}
            for feat, imp in sorted(zip(FEATURE_COLUMNS, clf.feature_importances_), key=lambda x: x[1], reverse=True)
        ]

        metrics_payload: Dict[str, Any] = {
            "model_name": "RandomForestClassifier (Scikit-Learn)",
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "symbols_trained": used_symbols,
            "horizon_days": horizon_days,
            "buy_threshold_pct": round(buy_threshold * 100.0, 2),
            "sell_threshold_pct": round(sell_threshold * 100.0, 2),
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "train_date_range": f"{train_df['date'].min().strftime('%Y-%m-%d')} to {train_df['date'].max().strftime('%Y-%m-%d')}",
            "test_date_range": f"{test_df['date'].min().strftime('%Y-%m-%d')} to {test_df['date'].max().strftime('%Y-%m-%d')}",
            "classes": CLASSES,
            "accuracy": round(acc, 4),
            "precision_macro": round(float(p_macro), 4),
            "recall_macro": round(float(r_macro), 4),
            "f1_macro": round(float(f1_macro), 4),
            "precision_weighted": round(float(p_weighted), 4),
            "recall_weighted": round(float(r_weighted), 4),
            "f1_weighted": round(float(f1_weighted), 4),
            "per_class_metrics": per_class,
            "confusion_matrix": cm,
            "feature_importances": importances,
        }

        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        self.metrics_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(clf, self.model_path)
        self.metrics_path.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")

        self.model = clf
        self.metrics = metrics_payload
        logger.info(
            f"Trained RandomForestClassifier on {len(used_symbols)} symbols | "
            f"Train={len(X_train)}, Test={len(X_test)}, Accuracy={acc:.4f}"
        )
        return metrics_payload

    def ensure_trained(self) -> None:
        if not self.is_loaded():
            self.train()

    def predict_latest(self, ind_df: pd.DataFrame) -> Dict[str, Any]:
        self.ensure_trained()
        clean = ind_df.dropna(subset=FEATURE_COLUMNS)
        if clean.empty:
            raise ValueError("Insufficient historical bars to generate ML features (need >= 50 trading days).")

        latest_features = clean.iloc[[-1]][FEATURE_COLUMNS].astype(float)
        probs_arr = self.model.predict_proba(latest_features)[0]
        class_names = list(self.model.classes_)
        prob_map = {cls: round(float(p), 4) for cls, p in zip(class_names, probs_arr)}
        for cls in CLASSES:
            prob_map.setdefault(cls, 0.0)

        predicted_cls = max(prob_map, key=lambda k: prob_map[k])
        confidence = prob_map[predicted_cls]
        return {
            "predicted_signal": SignalType(predicted_cls),
            "probabilities": prob_map,
            "confidence": round(confidence, 4),
            "model_accuracy": self.metrics.get("accuracy") if self.metrics else None,
        }

    def predict_series(self, ind_df: pd.DataFrame) -> pd.DataFrame:
        """Batch-predict signals and probabilities for all valid rows (used in backtesting)."""
        self.ensure_trained()
        valid_mask = ind_df[FEATURE_COLUMNS].notna().all(axis=1)
        result = pd.DataFrame(index=ind_df.index)
        result["ml_signal"] = SignalType.HOLD.value
        result["prob_BUY"] = 0.0
        result["prob_HOLD"] = 1.0
        result["prob_SELL"] = 0.0

        if valid_mask.any():
            X = ind_df.loc[valid_mask, FEATURE_COLUMNS].astype(float)
            probs = self.model.predict_proba(X)
            classes = list(self.model.classes_)
            prob_df = pd.DataFrame(probs, index=X.index, columns=[f"prob_{c}" for c in classes])
            for c in CLASSES:
                col = f"prob_{c}"
                if col in prob_df:
                    result.loc[valid_mask, col] = prob_df[col]
            preds = self.model.predict(X)
            result.loc[valid_mask, "ml_signal"] = preds

        return result

    def get_performance(self) -> Dict[str, Any]:
        self.ensure_trained()
        return self.metrics


trading_ml_model = TradingMLModel()
