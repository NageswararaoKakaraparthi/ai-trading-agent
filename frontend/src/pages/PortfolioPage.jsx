import React, { useState } from 'react';
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import { RotateCcw, Trash2 } from 'lucide-react';
import { formatCurrency, formatSignedCurrency } from '../components/SignalBadge';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#a855f7', '#06b6d4', '#ec4899'];

export default function PortfolioPage({ portfolio, onClosePosition, onResetPortfolio }) {
  const [busySym, setBusySym] = useState(null);
  const [feedback, setFeedback] = useState(null);

  const positions = portfolio?.active_positions || [];
  const allocationData = [
    { name: 'Available Cash', value: Math.max(0, portfolio?.available_cash ?? 0) },
    ...positions.map((p) => ({ name: p.symbol, value: Math.max(0, p.market_value) })),
  ];

  const handleClose = async (pos) => {
    setBusySym(pos.symbol);
    setFeedback(null);
    try {
      await onClosePosition(pos.symbol, pos.quantity);
      setFeedback(`Closed simulated position: SELL ${pos.quantity} ${pos.symbol}.`);
    } catch (err) {
      setFeedback(`Error closing ${pos.symbol}: ${err.message}`);
    } finally {
      setBusySym(null);
    }
  };

  const handleReset = async () => {
    setFeedback(null);
    await onResetPortfolio();
    setFeedback('Virtual paper trading portfolio reset to ₹1,00,000.00.');
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white">Portfolio Management</h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Track virtual capital allocation, unrealized/realized PnL, and active stop-loss / take-profit targets
          </p>
        </div>
        <button
          onClick={handleReset}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-rose-500/15 hover:bg-rose-500/25 border border-rose-500/30 text-xs font-semibold text-rose-300 transition-colors"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          Reset Virtual Account (₹1,00,000)
        </button>
      </div>

      {feedback && (
        <div className="p-3 rounded-lg bg-blue-500/10 border border-blue-500/30 text-xs text-blue-300">{feedback}</div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Allocation Chart */}
        <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
          <h2 className="text-sm font-semibold text-white mb-2">Capital Allocation</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={allocationData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={85}
                  paddingAngle={2}
                >
                  {allocationData.map((entry, idx) => (
                    <Cell key={entry.name} fill={COLORS[idx % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(v) => formatCurrency(v)}
                  contentStyle={{ backgroundColor: '#0c1425', borderColor: '#334155', fontSize: '12px' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-1.5 text-xs">
            {allocationData.map((item, idx) => (
              <div key={item.name} className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: COLORS[idx % COLORS.length] }} />
                  <span className="text-slate-300 font-mono">{item.name}</span>
                </div>
                <span className="font-mono text-slate-400">{formatCurrency(item.value)}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Holdings Table */}
        <div className="xl:col-span-2 rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-white">Active Holdings ({positions.length})</h2>
            <div className="text-xs font-mono text-slate-400">
              Unrealized PnL:{' '}
              <span className={portfolio?.unrealized_pnl >= 0 ? 'text-emerald-400' : 'text-rose-400'}>
                {formatSignedCurrency(portfolio?.unrealized_pnl ?? 0)}
              </span>
            </div>
          </div>

          {positions.length === 0 ? (
            <div className="py-12 text-center text-xs text-slate-400">
              No active holdings. Buy shares via the Paper Trading terminal or AI Trading Agent.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="text-slate-400 border-b border-slate-800">
                    <th className="text-left pb-2.5">Symbol</th>
                    <th className="text-right pb-2.5">Qty</th>
                    <th className="text-right pb-2.5">Avg Buy</th>
                    <th className="text-right pb-2.5">Current</th>
                    <th className="text-right pb-2.5">Value</th>
                    <th className="text-right pb-2.5">Unrealized PnL</th>
                    <th className="text-right pb-2.5">SL / TP</th>
                    <th className="text-right pb-2.5">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {positions.map((p) => (
                    <tr key={p.symbol} className="hover:bg-slate-800/30">
                      <td className="py-3 font-mono font-bold text-white">{p.symbol}</td>
                      <td className="py-3 text-right font-mono">{p.quantity}</td>
                      <td className="py-3 text-right font-mono">{formatCurrency(p.avg_buy_price)}</td>
                      <td className="py-3 text-right font-mono">{formatCurrency(p.current_price)}</td>
                      <td className="py-3 text-right font-mono font-semibold">{formatCurrency(p.market_value)}</td>
                      <td
                        className={`py-3 text-right font-mono font-semibold ${
                          p.unrealized_pnl >= 0 ? 'text-emerald-400' : 'text-rose-400'
                        }`}
                      >
                        {formatSignedCurrency(p.unrealized_pnl)} ({p.unrealized_pnl_pct >= 0 ? '+' : ''}
                        {p.unrealized_pnl_pct.toFixed(2)}%)
                      </td>
                      <td className="py-3 text-right font-mono text-[11px] text-slate-400">
                        {p.stop_loss_price ? formatCurrency(p.stop_loss_price) : '—'} /{' '}
                        {p.take_profit_price ? formatCurrency(p.take_profit_price) : '—'}
                      </td>
                      <td className="py-3 text-right">
                        <button
                          onClick={() => handleClose(p)}
                          disabled={busySym === p.symbol}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-rose-500/15 hover:bg-rose-500/25 text-rose-400 border border-rose-500/30 disabled:opacity-50"
                        >
                          <Trash2 className="w-3 h-3" />
                          Close
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
