import React, { useEffect, useState } from 'react';
import { CheckCircle2, Save, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';

export default function SettingsPage({ riskSettings, health, onSettingsUpdated }) {
  const [form, setForm] = useState({
    default_stop_loss_pct: 3.0,
    default_take_profit_pct: 6.0,
    max_portfolio_exposure_pct: 80.0,
    max_position_size_pct: 25.0,
    max_daily_loss_pct: 5.0,
    transaction_cost_pct: 0.1,
  });
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState(null);
  const [err, setErr] = useState(null);

  useEffect(() => {
    if (riskSettings) {
      setForm({
        default_stop_loss_pct: Number((riskSettings.default_stop_loss_pct * 100).toFixed(2)),
        default_take_profit_pct: Number((riskSettings.default_take_profit_pct * 100).toFixed(2)),
        max_portfolio_exposure_pct: Number((riskSettings.max_portfolio_exposure_pct * 100).toFixed(2)),
        max_position_size_pct: Number((riskSettings.max_position_size_pct * 100).toFixed(2)),
        max_daily_loss_pct: Number((riskSettings.max_daily_loss_pct * 100).toFixed(2)),
        transaction_cost_pct: Number((riskSettings.transaction_cost_pct * 100).toFixed(3)),
      });
    }
  }, [riskSettings]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSavedMsg(null);
    setErr(null);
    try {
      const payload = {
        default_stop_loss_pct: Number(form.default_stop_loss_pct) / 100,
        default_take_profit_pct: Number(form.default_take_profit_pct) / 100,
        max_portfolio_exposure_pct: Number(form.max_portfolio_exposure_pct) / 100,
        max_position_size_pct: Number(form.max_position_size_pct) / 100,
        max_daily_loss_pct: Number(form.max_daily_loss_pct) / 100,
        transaction_cost_pct: Number(form.transaction_cost_pct) / 100,
      };
      const res = await api.updateSettings(payload);
      onSettingsUpdated(res.risk_settings);
      setSavedMsg('Risk management guardrails updated.');
    } catch (error) {
      setErr(error.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-xl font-bold text-white">Risk Controls & Terminal Settings</h1>
        <p className="text-xs text-slate-400 mt-0.5">
          Configure deterministic risk management thresholds enforced on both manual and AI paper trades
        </p>
      </div>

      <form onSubmit={handleSave} className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-6 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs text-slate-300 mb-1">Default Stop-Loss (%)</label>
            <input
              type="number"
              step="0.1"
              value={form.default_stop_loss_pct}
              onChange={(e) => setForm({ ...form, default_stop_loss_pct: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-sm font-mono text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Default Take-Profit (%)</label>
            <input
              type="number"
              step="0.1"
              value={form.default_take_profit_pct}
              onChange={(e) => setForm({ ...form, default_take_profit_pct: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-sm font-mono text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Max Portfolio Exposure (%)</label>
            <input
              type="number"
              step="1"
              value={form.max_portfolio_exposure_pct}
              onChange={(e) => setForm({ ...form, max_portfolio_exposure_pct: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-sm font-mono text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Max Single Position Size (%)</label>
            <input
              type="number"
              step="1"
              value={form.max_position_size_pct}
              onChange={(e) => setForm({ ...form, max_position_size_pct: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-sm font-mono text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Max Daily Simulated Loss (%)</label>
            <input
              type="number"
              step="0.5"
              value={form.max_daily_loss_pct}
              onChange={(e) => setForm({ ...form, max_daily_loss_pct: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-sm font-mono text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Simulated Transaction Cost (%)</label>
            <input
              type="number"
              step="0.01"
              value={form.transaction_cost_pct}
              onChange={(e) => setForm({ ...form, transaction_cost_pct: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-sm font-mono text-white"
            />
          </div>
        </div>

        {savedMsg && (
          <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-300 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4" />
            <span>{savedMsg}</span>
          </div>
        )}
        {err && <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300">{err}</div>}

        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-semibold text-white"
        >
          <Save className="w-4 h-4" />
          {saving ? 'Saving...' : 'Save Risk Settings'}
        </button>
      </form>

      <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-6 space-y-3 text-xs text-slate-300">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <ShieldCheck className="w-4 h-4 text-emerald-400" />
          Gemini API & Safety Architecture
        </div>
        <p className="text-slate-400">
          Gemini API Status:{' '}
          <span className={`font-mono font-semibold ${health?.gemini_configured ? 'text-emerald-400' : 'text-amber-400'}`}>
            {health?.gemini_configured ? 'Configured via backend GEMINI_API_KEY' : 'Not configured (using deterministic quantitative explainer fallback)'}
          </span>
        </p>
        <p className="text-slate-400 leading-relaxed">
          To enable Gemini natural-language reasoning, add <code className="text-blue-300">GEMINI_API_KEY=your_key</code> to{' '}
          <code className="text-blue-300">backend/.env</code> and restart the FastAPI server. All trades are simulated paper trades
          starting at ₹1,00,000; this application is built for academic AI/ML demonstration and does not connect to any live brokerage or promise guaranteed profits.
        </p>
      </div>
    </div>
  );
}
