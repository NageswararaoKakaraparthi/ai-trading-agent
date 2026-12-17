import React, { useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Play } from 'lucide-react';
import { api } from '../services/api';
import { formatCurrency, formatSignedCurrency, StatCard } from '../components/SignalBadge';
import { PRESET_SYMBOLS } from '../components/Layout';

export default function BacktestingPage({ selectedSymbol }) {
  const [symbol, setSymbol] = useState(selectedSymbol);
  const [period, setPeriod] = useState('2y');
  const [strategy, setStrategy] = useState('ai_hybrid');
  const [initialCapital, setInitialCapital] = useState(100000);
  const [stopLossPct, setStopLossPct] = useState(3);
  const [takeProfitPct, setTakeProfitPct] = useState(6);
  const [txCostPct, setTxCostPct] = useState(0.1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  const handleRun = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await api.runBacktest({
        symbol,
        period,
        strategy,
        initial_capital: Number(initialCapital),
        stop_loss_pct: Number(stopLossPct) / 100,
        take_profit_pct: Number(takeProfitPct) / 100,
        transaction_cost_pct: Number(txCostPct) / 100,
      });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-white">Historical Strategy Backtesting</h1>
        <p className="text-xs text-slate-400 mt-0.5">
          Leak-free simulation executing bar t close signals at bar t+1 open with transaction costs, stop-loss, and take-profit
        </p>
      </div>

      {/* Controls */}
      <form
        onSubmit={handleRun}
        className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-7 gap-3 items-end"
      >
        <div>
          <label className="block text-xs text-slate-400 mb-1">Symbol</label>
          <select
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-xs font-mono text-white"
          >
            {PRESET_SYMBOLS.map((s) => (
              <option key={s.symbol} value={s.symbol}>
                {s.symbol}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Period</label>
          <select
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-xs font-mono text-white"
          >
            <option value="6mo">6 Months</option>
            <option value="1y">1 Year</option>
            <option value="2y">2 Years</option>
            <option value="5y">5 Years</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Strategy</label>
          <select
            value={strategy}
            onChange={(e) => setStrategy(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-xs text-white"
          >
            <option value="ai_hybrid">AI Hybrid (ML + Tech)</option>
            <option value="ml_only">Random Forest Only</option>
            <option value="technical_momentum">Technical Momentum</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Capital (₹)</label>
          <input
            type="number"
            value={initialCapital}
            onChange={(e) => setInitialCapital(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-xs font-mono text-white"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Stop-Loss %</label>
          <input
            type="number"
            step="0.5"
            value={stopLossPct}
            onChange={(e) => setStopLossPct(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-xs font-mono text-white"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Take-Profit %</label>
          <input
            type="number"
            step="0.5"
            value={takeProfitPct}
            onChange={(e) => setTakeProfitPct(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-xs font-mono text-white"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-semibold text-white transition-colors disabled:opacity-50 h-[34px]"
        >
          <Play className="w-3.5 h-3.5" />
          {loading ? 'Running...' : 'Run Backtest'}
        </button>
      </form>

      {error && (
        <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300">{error}</div>
      )}

      {result && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <StatCard
              title="Strategy Cumulative Return"
              value={`${result.cumulative_return_pct >= 0 ? '+' : ''}${result.cumulative_return_pct.toFixed(2)}%`}
              subtitle={`Final: ${formatCurrency(result.final_strategy_equity)}`}
              accent={result.cumulative_return_pct >= 0 ? 'green' : 'red'}
            />
            <StatCard
              title="Buy & Hold Return"
              value={`${result.buy_hold_return_pct >= 0 ? '+' : ''}${result.buy_hold_return_pct.toFixed(2)}%`}
              subtitle={`Excess: ${result.excess_return_pct >= 0 ? '+' : ''}${result.excess_return_pct.toFixed(2)}%`}
              accent="blue"
            />
            <StatCard
              title="Max Drawdown"
              value={`-${result.max_drawdown_pct.toFixed(2)}%`}
              subtitle={`Buy & Hold DD: -${result.buy_hold_max_drawdown_pct.toFixed(2)}%`}
              accent="red"
            />
            <StatCard
              title="Sharpe & Win Rate"
              value={`${result.sharpe_ratio.toFixed(2)} SR`}
              subtitle={`Win Rate: ${result.win_rate_pct.toFixed(1)}% (${result.winning_trades}/${result.total_trades})`}
              accent="amber"
            />
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
            <div className="xl:col-span-2 rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
              <h2 className="text-sm font-semibold text-white mb-4">
                Strategy Equity vs Buy & Hold ({result.symbol})
              </h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={result.equity_curve}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 11 }} minTickGap={25} />
                    <YAxis domain={['auto', 'auto']} tick={{ fill: '#94a3b8', fontSize: 11 }} width={70} />
                    <Tooltip contentStyle={{ backgroundColor: '#0c1425', borderColor: '#334155', fontSize: '12px' }} />
                    <Line
                      type="monotone"
                      dataKey="strategy_equity"
                      name="AI Strategy"
                      stroke="#10b981"
                      strokeWidth={2}
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="buy_hold_equity"
                      name="Buy & Hold"
                      stroke="#3b82f6"
                      strokeWidth={1.8}
                      strokeDasharray="4 4"
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
              <h2 className="text-sm font-semibold text-white mb-4">Strategy Drawdown (%)</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={result.equity_curve}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 10 }} minTickGap={25} />
                    <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} width={45} />
                    <Tooltip contentStyle={{ backgroundColor: '#0c1425', borderColor: '#334155', fontSize: '12px' }} />
                    <Area
                      type="monotone"
                      dataKey="drawdown_pct"
                      name="Drawdown %"
                      stroke="#ef4444"
                      fill="#ef4444"
                      fillOpacity={0.2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
            <h2 className="text-sm font-semibold text-white mb-3">Simulated Backtest Trades ({result.trades.length})</h2>
            <div className="overflow-x-auto max-h-72 overflow-y-auto">
              <table className="w-full text-xs">
                <thead className="sticky top-0 bg-[#0c1425]">
                  <tr className="text-slate-400 border-b border-slate-800">
                    <th className="text-left pb-2">Entry Date</th>
                    <th className="text-left pb-2">Exit Date</th>
                    <th className="text-right pb-2">Qty</th>
                    <th className="text-right pb-2">Entry Price</th>
                    <th className="text-right pb-2">Exit Price</th>
                    <th className="text-right pb-2">PnL</th>
                    <th className="text-right pb-2">Return %</th>
                    <th className="text-right pb-2">Exit Reason</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {result.trades.map((t, i) => (
                    <tr key={i}>
                      <td className="py-2 font-mono text-slate-300">{t.entry_date}</td>
                      <td className="py-2 font-mono text-slate-300">{t.exit_date}</td>
                      <td className="py-2 text-right font-mono">{t.quantity}</td>
                      <td className="py-2 text-right font-mono">{formatCurrency(t.entry_price)}</td>
                      <td className="py-2 text-right font-mono">{formatCurrency(t.exit_price)}</td>
                      <td className={`py-2 text-right font-mono ${t.pnl >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                        {formatSignedCurrency(t.pnl)}
                      </td>
                      <td
                        className={`py-2 text-right font-mono ${
                          t.return_pct >= 0 ? 'text-emerald-400' : 'text-rose-400'
                        }`}
                      >
                        {t.return_pct >= 0 ? '+' : ''}
                        {t.return_pct.toFixed(2)}%
                      </td>
                      <td className="py-2 text-right font-mono text-slate-400">{t.exit_reason}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
