from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AI Trading Decision Agent"
    APP_ENV: str = "development"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"

    INITIAL_VIRTUAL_BALANCE: float = 100000.0
    DEFAULT_STOP_LOSS_PCT: float = 0.03
    DEFAULT_TAKE_PROFIT_PCT: float = 0.06
    MAX_PORTFOLIO_EXPOSURE_PCT: float = 0.80
    MAX_POSITION_SIZE_PCT: float = 0.25
    MAX_DAILY_LOSS_PCT: float = 0.05
    TRANSACTION_COST_PCT: float = 0.001

    DATABASE_PATH: str = str(BASE_DIR / "datasets" / "paper_trading.db")
    DATASETS_DIR: str = str(BASE_DIR / "datasets")
    MODEL_PATH: str = str(BASE_DIR / "saved_models" / "rf_trading_model.joblib")
    METRICS_PATH: str = str(BASE_DIR / "saved_models" / "model_metrics.json")

    DEFAULT_SYMBOLS: List[str] = [
        "RELIANCE.NS",
        "TCS.NS",
        "INFY.NS",
        "HDFCBANK.NS",
        "ICICIBANK.NS",
        "SBIN.NS",
        "AAPL",
        "MSFT",
    ]

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
