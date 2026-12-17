import React, { useState } from 'react';
import { ArrowDownRight, ArrowUpRight, CheckCircle2, AlertTriangle } from 'lucide-react';
import { formatCurrency, formatSignedCurrency, SignalBadge } from '../components/SignalBadge';
import { PRESET_SYMBOLS } from '../components/Layout';

export default function PaperTradingPage({
  selectedSymbol,
  marketData,
  portfolio,
  tradeHistory,
  riskSettings,
  onPlaceTrade,
}) {
  const [symbol, setSymbol] = useState(selectedSymbol);
  const [side, setSide] = useState('BUY');
  const [quantity, setQuantity] = useState(5);
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [msg, setMsg] = useState(null);
  const [err, setErr] = useState(null);

  const activePrice = symbol === marketData?.symbol ? marketData?.latest_price : null;
  const txCostPct = riskSettings?.transaction_cost_pct ?? 0.001;
  const estGross = activePrice ? activePrice * Number(quantity || 0) : null;
  const estCost = estGross ? estGross * txCostPct : null;

  const heldPos = (portfolio?.active_positions || []).find((p) => p.symbol === symbol);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMsg(null);
    setErr(null);
    setSubmitting(true);
    try {
      const res = await onPlaceTrade({
        symbol,
        side,
        quantity: Number(quantity),
        order_source: 'MANUAL',
        notes: notes || `Manual ${side} paper order`,
      });
      setMsg(
        `Simulated ${res.trade.side} ${res.trade.quantity} ${res.trade.symbol} @ ${formatCurrency(res.trade.price)} filled.`
      );
      setNotes('');
    } catch (error) {
      setErr(error.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-white">Paper Trading Simulator</h1>
        <p className="text-xs text-slate-400 mt-0.5">
          Execute simulated BUY and SELL orders against live/historical market prices with virtual ₹1,00,000 capital
        </p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Order Ticket */}
        <form onSubmit={handleSubmit} className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Simulated Order Ticket</h2>
            <span className="text-xs font-mono text-emerald-400">
              Cash: {formatCurrency(portfolio?.available_cash ?? 100000)}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-2 p-1 rounded-lg bg-[#060b16] border border-slate-800">
            <button
              type="button"
              onClick={() => setSide('BUY')}
              className={`py-2 rounded-md text-xs font-bold flex items-center justify-center gap-1 transition-colors ${
                side === 'BUY' ? 'bg-emerald-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              <ArrowUpRight className="w-4 h-4" />
              BUY
            </button>
            <button
              type="button"
              onClick={() => setSide('SELL')}
              className={`py-2 rounded-md text-xs font-bold flex items-center justify-center gap-1 transition-colors ${
                side === 'SELL' ? 'bg-rose-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              <ArrowDownRight className="w-4 h-4" />
              SELL
            </button>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Ticker Symbol</label>
            <select
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-xs font-mono text-white"
            >
              {PRESET_SYMBOLS.map((s) => (
                <option key={s.symbol} value={s.symbol}>
                  {s.symbol} — {s.label}
                </option>
              ))}
              {!PRESET_SYMBOLS.some((s) => s.symbol === selectedSymbol) && (
                <option value={selectedSymbol}>{selectedSymbol}</option>
              )}
            </select>
          </div>

          <div>
            <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
              <span>Quantity (Shares)</span>
              {heldPos && <span className="font-mono text-blue-400">Held: {heldPos.quantity}</span>}
            </div>
            <input
              type="number"
              min="1"
              max="100000"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-sm font-mono text-white"
              required
            />
            <div className="mt-2 flex gap-1.5">
              {[1, 5, 10, 25].map((preset) => (
                <button
                  key={preset}
                  type="button"
                  onClick={() => setQuantity(preset)}
                  className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-[11px] font-mono text-slate-300"
                >
                  {preset}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Order Notes (optional)</label>
            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g. Momentum breakout entry"
              className="w-full px-3 py-2 rounded-lg bg-[#060b16] border border-slate-700 text-xs text-white"
            />
          </div>

          {estGross !== null && (
            <div className="p-3 rounded-lg bg-[#060b16] border border-slate-800 space-y-1 text-xs font-mono">
              <div className="flex justify-between text-slate-400">
                <span>Ref Price ({symbol})</span>
                <span className="text-white">{formatCurrency(activePrice)}</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Est. Gross Value</span>
                <span className="text-white">{formatCurrency(estGross)}</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Sim. Fee ({(txCostPct * 100).toFixed(2)}%)</span>
                <span className="text-amber-400">{formatCurrency(estCost)}</span>
              </div>
            </div>
          )}

          {msg && (
            <div className="p-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-300 flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{msg}</span>
            </div>
          )}
          {err && (
            <div className="p-2.5 rounded-lg bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{err}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className={`w-full py-2.5 rounded-lg text-xs font-bold text-white transition-colors disabled:opacity-50 ${
              side === 'BUY' ? 'bg-emerald-600 hover:bg-emerald-500' : 'bg-rose-600 hover:bg-rose-500'
            }`}
          >
            {submitting ? 'Executing...' : `Submit Simulated ${side} Order`}
          </button>
        </form>

        {/* Transaction History */}
        <div className="xl:col-span-2 rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Transaction & Order History ({tradeHistory.length})</h2>
          {tradeHistory.length === 0 ? (
            <div className="py-16 text-center text-xs text-slate-400">
              No paper trades recorded yet. Place a simulated BUY order to begin tracking your ledger.
            </div>
          ) : (
            <div className="overflow-x-auto max-h-[480px] overflow-y-auto">
              <table className="w-full text-xs">
                <thead className="sticky top-0 bg-[#0c1425]">
                  <tr className="text-slate-400 border-b border-slate-800">
                    <th className="text-left pb-2.5">ID</th>
                    <th className="text-left pb-2.5">Timestamp</th>
                    <th className="text-left pb-2.5">Symbol</th>
                    <th className="text-left pb-2.5">Side</th>
                    <th className="text-right pb-2.5">Qty</th>
                    <th className="text-right pb-2.5">Price</th>
                    <th className="text-right pb-2.5">Fee</th>
                    <th className="text-right pb-2.5">Net</th>
                    <th className="text-right pb-2.5">Realized PnL</th>
                    <th className="text-right pb-2.5">Source</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {tradeHistory.map((t) => (
                    <tr key={t.id} className="hover:bg-slate-800/30">
                      <td className="py-2.5 font-mono text-slate-500">#{t.id}</td>
                      <td className="py-2.5 font-mono text-slate-400">{t.timestamp.slice(0, 19).replace('T', ' ')}</td>
                      <td className="py-2.5 font-mono font-bold text-white">{t.symbol}</td>
                      <td className="py-2.5">
                        <SignalBadge signal={t.side} size="sm" />
                      </td>
                      <td className="py-2.5 text-right font-mono">{t.quantity}</td>
                      <td className="py-2.5 text-right font-mono">{formatCurrency(t.price)}</td>
                      <td className="py-2.5 text-right font-mono text-slate-400">{formatCurrency(t.transaction_cost)}</td>
                      <td className="py-2.5 text-right font-mono">{formatCurrency(t.net_amount)}</td>
                      <td
                        className={`py-2.5 text-right font-mono font-semibold ${
                          t.realized_pnl == null
                            ? 'text-slate-500'
                            : t.realized_pnl >= 0
                            ? 'text-emerald-400'
                            : 'text-rose-400'
                        }`}
                      >
                        {t.realized_pnl == null ? '—' : formatSignedCurrency(t.realized_pnl)}
                      </td>
                      <td className="py-2.5 text-right font-mono text-blue-400">{t.order_source}</td>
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
