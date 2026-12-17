import React, { useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Cpu, RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { StatCard } from '../components/SignalBadge';

export default function ModelPerformancePage({ modelMetrics, onModelUpdated }) {
  const [training, setTraining] = useState(false);
  const [err, setErr] = useState(null);

  const handleRetrain = async () => {
    setTraining(true);
    setErr(null);
    try {
      const updated = await api.trainModel();
      onModelUpdated(updated);
    } catch (error) {
      setErr(error.message);
    } finally {
      setTraining(false);
    }
  };

  if (!modelMetrics) {
    return <div className="text-sm text-slate-400 p-8">Loading ML model metrics...</div>;
  }

  const classes = modelMetrics.classes || ['BUY', 'HOLD', 'SELL'];
  const cm = modelMetrics.confusion_matrix || [];
  const topFeatures = (modelMetrics.feature_importances || []).slice(0, 12);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <Cpu className="w-5 h-5 text-blue-400" />
            Random Forest Model Evaluation
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Chronological 80/20 train-test split with {modelMetrics.horizon_days}-day embargo gap (zero future data leakage)
          </p>
        </div>

        <button
          onClick={handleRetrain}
          disabled={training}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-semibold text-white disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${training ? 'animate-spin' : ''}`} />
          {training ? 'Retraining...' : 'Retrain Random Forest'}
        </button>
      </div>

      {err && <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300">{err}</div>}

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Out-of-Sample Accuracy"
          value={`${(modelMetrics.accuracy * 100).toFixed(2)}%`}
          subtitle={`${modelMetrics.test_samples} test observations`}
          accent="blue"
        />
        <StatCard
          title="Macro Precision"
          value={`${(modelMetrics.precision_macro * 100).toFixed(2)}%`}
          subtitle={`Weighted: ${(modelMetrics.precision_weighted * 100).toFixed(2)}%`}
          accent="green"
        />
        <StatCard
          title="Macro Recall"
          value={`${(modelMetrics.recall_macro * 100).toFixed(2)}%`}
          subtitle={`Weighted: ${(modelMetrics.recall_weighted * 100).toFixed(2)}%`}
          accent="amber"
        />
        <StatCard
          title="Macro F1-Score"
          value={`${(modelMetrics.f1_macro * 100).toFixed(2)}%`}
          subtitle={`Weighted: ${(modelMetrics.f1_weighted * 100).toFixed(2)}%`}
          accent="blue"
        />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Confusion Matrix */}
        <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Confusion Matrix (Test Split)</h2>
            <span className="text-xs font-mono text-slate-400">Rows = Actual | Cols = Predicted</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs font-mono border-collapse">
              <thead>
                <tr>
                  <th className="p-2 text-left text-slate-400">Actual \ Pred</th>
                  {classes.map((c) => (
                    <th key={c} className="p-2 text-center text-slate-300">
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {classes.map((rowCls, rIdx) => (
                  <tr key={rowCls}>
                    <td className="p-2 font-bold text-slate-300">{rowCls}</td>
                    {classes.map((colCls, cIdx) => {
                      const val = cm[rIdx]?.[cIdx] ?? 0;
                      const isDiag = rIdx === cIdx;
                      return (
                        <td key={colCls} className="p-1.5">
                          <div
                            className={`py-3 rounded-lg text-center font-bold border ${
                              isDiag
                                ? 'bg-emerald-500/20 border-emerald-500/40 text-emerald-300'
                                : 'bg-[#060b16] border-slate-800 text-slate-300'
                            }`}
                          >
                            {val}
                          </div>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Per-Class Metrics */}
          <div className="pt-2">
            <h3 className="text-xs font-semibold text-slate-300 mb-2">Per-Class Classification Metrics</h3>
            <table className="w-full text-xs font-mono">
              <thead>
                <tr className="text-slate-400 border-b border-slate-800">
                  <th className="text-left pb-1.5">Class</th>
                  <th className="text-right pb-1.5">Precision</th>
                  <th className="text-right pb-1.5">Recall</th>
                  <th className="text-right pb-1.5">F1-Score</th>
                  <th className="text-right pb-1.5">Support</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {classes.map((cls) => {
                  const m = modelMetrics.per_class_metrics?.[cls] || {};
                  return (
                    <tr key={cls}>
                      <td className="py-2 font-bold text-white">{cls}</td>
                      <td className="py-2 text-right">{((m.precision ?? 0) * 100).toFixed(1)}%</td>
                      <td className="py-2 text-right">{((m.recall ?? 0) * 100).toFixed(1)}%</td>
                      <td className="py-2 text-right">{((m.f1_score ?? 0) * 100).toFixed(1)}%</td>
                      <td className="py-2 text-right text-slate-400">{m.support ?? 0}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* Feature Importances */}
        <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5 flex flex-col">
          <h2 className="text-sm font-semibold text-white mb-4">Top Feature Importances (Gini Importance)</h2>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={topFeatures} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis type="category" dataKey="feature" tick={{ fill: '#cbd5e1', fontSize: 11 }} width={115} />
                <Tooltip contentStyle={{ backgroundColor: '#0c1425', borderColor: '#334155', fontSize: '12px' }} />
                <Bar dataKey="importance" name="Importance" fill="#3b82f6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-4 p-3 rounded-lg bg-[#060b16] border border-slate-800 text-xs text-slate-400 space-y-1">
            <div>
              <span className="text-slate-300 font-semibold">Train Split:</span> {modelMetrics.train_date_range} (
              {modelMetrics.train_samples} rows)
            </div>
            <div>
              <span className="text-slate-300 font-semibold">Test Split:</span> {modelMetrics.test_date_range} (
              {modelMetrics.test_samples} rows)
            </div>
            <div>
              <span className="text-slate-300 font-semibold">Symbols:</span>{' '}
              {(modelMetrics.symbols_trained || []).join(', ')}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
