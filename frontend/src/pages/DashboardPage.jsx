import React from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  Activity,
  Bot,
  Briefcase,
  TrendingUp,
  Wallet,
} from 'lucide-react';
import { formatCurrency, formatSignedCurrency, SignalBadge, StatCard } from '../components/SignalBadge';

export default function DashboardPage({
  selectedSymbol,
  marketData,
  indicatorsData,
  portfolio,
  agentResult,
  watchlist,
  onSelectSymbol,
  onRunAgent,
  onNavigate,
  agentLoading,
}) {
  const chartData = (indicatorsData?.series || []).slice(-90);
  const pnl = portfolio?.total_pnl ?? 0;
  const pnlPct = portfolio?.total_pnl_pct ?? 0;

  return (
    <div className="space-y-6">
      {/* Header Row */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight">Trading Command Dashboard</h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Real-time Yahoo Finance market feed, Random Forest ML signals, and simulated paper portfolio
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={onRunAgent}
            disabled={agentLoading}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-gradient-to-r from-blue-600 to-emerald-600 hover:from-blue-500 hover:to-emerald-500 text-xs font-semibold text-white shadow-lg shadow-blue-900/30 transition-all disabled:opacity-50"
          >
            <Bot className={`w-4 h-4 ${agentLoading ? 'animate-spin' : ''}`} />
            {agentLoading ? 'Analyzing...' : `Run AI Agent on ${selectedSymbol}`}
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Portfolio Value"
          value={formatCurrency(portfolio?.total_portfolio_value ?? 100000)}
          trend={pnlPct}
          subtitle="vs ₹1,00,000 initial"
          icon={Briefcase}
          accent="blue"
        />
        <StatCard
          title="Available Balance"
          value={formatCurrency(portfolio?.available_cash ?? 100000)}
          subtitle={`Exposure: ${(portfolio?.exposure_pct ?? 0).toFixed(1)}% invested`}
          icon={Wallet}
          accent="green"
        />
        <StatCard
          title="Total Profit / Loss"
          value={formatSignedCurrency(pnl)}
          trend={pnlPct}
          subtitle={`Realized: ${formatSignedCurrency(portfolio?.realized_pnl ?? 0)}`}
          icon={TrendingUp}
          accent={pnl >= 0 ? 'green' : 'red'}
        />
        <StatCard
          title="Active Positions"
          value={String(portfolio?.active_positions?.length ?? 0)}
          subtitle={`Holdings: ${formatCurrency(portfolio?.holdings_value ?? 0)}`}
          icon={Activity}
          accent="amber"
        />
      </div>

      {/* Main Grid: Market Chart + AI Signal Card */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <div>
              <div className="flex items-center gap-2.5">
                <h2 className="text-base font-bold text-white font-mono">{marketData?.symbol || selectedSymbol}</h2>
                <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                  {marketData?.exchange || 'NSE'}
                </span>
                <span className="text-[11px] text-slate-400">{marketData?.name}</span>
              </div>
              <div className="mt-1 flex items-baseline gap-3">
                <span className="text-2xl font-bold font-mono text-white">
                  {formatCurrency(marketData?.latest_price ?? 0, marketData?.currency)}
                </span>
                <span
                  className={`text-xs font-mono font-semibold ${
                    (marketData?.change ?? 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'
                  }`}
                >
                  {(marketData?.change ?? 0) >= 0 ? '+' : ''}
                  {marketData?.change?.toFixed(2)} ({marketData?.change_pct?.toFixed(2)}%)
                </span>
              </div>
            </div>

            <div className="flex items-center gap-2 text-xs">
              <span className="px-2.5 py-1 rounded-md bg-slate-800/80 text-slate-300 font-mono">
                Regime: {indicatorsData?.trend_regime || 'Loading...'}
              </span>
              <button
                onClick={() => onNavigate('market')}
                className="px-2.5 py-1 rounded-md bg-blue-500/15 text-blue-400 border border-blue-500/30 hover:bg-blue-500/25"
              >
                Full Indicators
              </button>
            </div>
          </div>

          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient id="priceFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 11 }} minTickGap={24} />
                <YAxis
                  domain={['auto', 'auto']}
                  tick={{ fill: '#94a3b8', fontSize: 11 }}
                  width={65}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0c1425',
                    borderColor: '#334155',
                    borderRadius: '8px',
                    fontSize: '12px',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="close"
                  name="Close"
                  stroke="#3b82f6"
                  strokeWidth={2}
                  fill="url(#priceFill)"
                />
                <Area
                  type="monotone"
                  dataKey="sma_20"
                  name="SMA 20"
                  stroke="#10b981"
                  strokeWidth={1.5}
                  fill="none"
                  dot={false}
                />
                <Area
                  type="monotone"
                  dataKey="sma_50"
                  name="SMA 50"
                  stroke="#f59e0b"
                  strokeWidth={1.5}
                  fill="none"
                  dot={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* AI Signal Card */}
        <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
                AI Agent Signal
              </h2>
              {agentResult && <SignalBadge signal={agentResult.signal} size="lg" />}
            </div>

            {agentResult ? (
              <div className="mt-4 space-y-4">
                <div className="grid grid-cols-2 gap-2.5 text-xs">
                  <div className="p-2.5 rounded-lg bg-[#060b16] border border-slate-800">
                    <div className="text-slate-400">Confidence</div>
                    <div className="mt-1 text-lg font-bold font-mono text-white">
                      {(agentResult.confidence * 100).toFixed(1)}%
                    </div>
                  </div>
                  <div className="p-2.5 rounded-lg bg-[#060b16] border border-slate-800">
                    <div className="text-slate-400">ML Prediction</div>
                    <div className="mt-1 text-lg font-bold font-mono text-blue-400">
                      {agentResult.ml_prediction.predicted_signal}
                    </div>
                  </div>
                  <div className="p-2.5 rounded-lg bg-[#060b16] border border-slate-800">
                    <div className="text-slate-400">Stop-Loss</div>
                    <div className="mt-1 font-mono font-semibold text-rose-400">
                      {formatCurrency(agentResult.risk_assessment.stop_loss_price, agentResult.currency)}
                    </div>
                  </div>
                  <div className="p-2.5 rounded-lg bg-[#060b16] border border-slate-800">
                    <div className="text-slate-400">Take-Profit</div>
                    <div className="mt-1 font-mono font-semibold text-emerald-400">
                      {formatCurrency(agentResult.risk_assessment.take_profit_price, agentResult.currency)}
                    </div>
                  </div>
                </div>

                <div className="p-3 rounded-lg bg-[#060b16] border border-slate-800 text-xs text-slate-300 leading-relaxed max-h-36 overflow-y-auto whitespace-pre-line">
                  {agentResult.explanation}
                </div>
              </div>
            ) : (
              <div className="mt-8 text-center py-8 text-slate-400 text-xs">
                Click <span className="text-blue-400 font-semibold">Run AI Agent</span> to analyze {selectedSymbol}.
              </div>
            )}
          </div>

          <button
            onClick={() => onNavigate('agent')}
            className="mt-4 w-full py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 transition-colors"
          >
            Open Full AI Decision Engine →
          </button>
        </div>
      </div>

      {/* Technical Indicators Snapshot & Watchlist */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-white">Technical Indicator Signals ({selectedSymbol})</h2>
            <span className="text-xs font-mono text-slate-400">
              Score: {indicatorsData?.technical_score?.toFixed(2) ?? '0.00'}
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {(indicatorsData?.signals || []).map((sig) => (
              <div
                key={sig.name}
                className="p-3 rounded-lg bg-[#060b16] border border-slate-800/80 flex items-center justify-between gap-2"
              >
                <div className="min-w-0">
                  <div className="text-xs font-medium text-slate-300 truncate">{sig.name}</div>
                  <div className="text-xs font-mono text-slate-400 truncate mt-0.5">{sig.value}</div>
                </div>
                <SignalBadge signal={sig.signal} size="sm" />
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Market Watchlist</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-slate-400 border-b border-slate-800">
                  <th className="text-left pb-2 font-medium">Symbol</th>
                  <th className="text-right pb-2 font-medium">Price</th>
                  <th className="text-right pb-2 font-medium">Change</th>
                  <th className="text-right pb-2 font-medium">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {(watchlist || []).slice(0, 6).map((q) => (
                  <tr key={q.symbol} className="hover:bg-slate-800/30">
                    <td className="py-2 font-mono font-semibold text-white">{q.symbol}</td>
                    <td className="py-2 text-right font-mono text-slate-200">
                      {formatCurrency(q.latest_price, q.currency)}
                    </td>
                    <td
                      className={`py-2 text-right font-mono ${
                        q.change_pct >= 0 ? 'text-emerald-400' : 'text-rose-400'
                      }`}
                    >
                      {q.change_pct >= 0 ? '+' : ''}
                      {q.change_pct.toFixed(2)}%
                    </td>
                    <td className="py-2 text-right">
                      <button
                        onClick={() => onSelectSymbol(q.symbol)}
                        className="px-2 py-0.5 rounded bg-blue-500/15 text-blue-400 hover:bg-blue-500/25"
                      >
                        Select
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Recent Trading Activity */}
      <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold text-white">Recent Paper Trading Activity</h2>
          <button
            onClick={() => onNavigate('paper-trading')}
            className="text-xs text-blue-400 hover:underline"
          >
            Open Paper Trading Terminal →
          </button>
        </div>
        {(portfolio?.recent_trades || []).length === 0 ? (
          <div className="text-xs text-slate-400 py-4 text-center">
            No simulated trades executed yet. Use the AI Agent or Paper Trading page to place your first virtual trade.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-slate-400 border-b border-slate-800">
                  <th className="text-left pb-2">Time</th>
                  <th className="text-left pb-2">Symbol</th>
                  <th className="text-left pb-2">Side</th>
                  <th className="text-right pb-2">Qty</th>
                  <th className="text-right pb-2">Price</th>
                  <th className="text-right pb-2">Realized PnL</th>
                  <th className="text-right pb-2">Source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {portfolio.recent_trades.slice(0, 8).map((t) => (
                  <tr key={t.id}>
                    <td className="py-2 font-mono text-slate-400">{t.timestamp.slice(0, 19).replace('T', ' ')}</td>
                    <td className="py-2 font-mono font-semibold text-white">{t.symbol}</td>
                    <td className="py-2">
                      <SignalBadge signal={t.side} size="sm" />
                    </td>
                    <td className="py-2 text-right font-mono">{t.quantity}</td>
                    <td className="py-2 text-right font-mono">{formatCurrency(t.price)}</td>
                    <td
                      className={`py-2 text-right font-mono ${
                        t.realized_pnl == null
                          ? 'text-slate-500'
                          : t.realized_pnl >= 0
                          ? 'text-emerald-400'
                          : 'text-rose-400'
                      }`}
                    >
                      {t.realized_pnl == null ? '—' : formatSignedCurrency(t.realized_pnl)}
                    </td>
                    <td className="py-2 text-right font-mono text-slate-400">{t.order_source}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
