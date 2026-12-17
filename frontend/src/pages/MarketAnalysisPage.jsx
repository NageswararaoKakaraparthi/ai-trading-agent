import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { formatCurrency, SignalBadge } from '../components/SignalBadge';

export default function MarketAnalysisPage({
  selectedSymbol,
  period,
  onPeriodChange,
  marketData,
  indicatorsData,
}) {
  const series = indicatorsData?.series || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white">Market & Technical Indicator Analysis</h1>
          <p className="text-xs text-slate-400 mt-0.5">
            SMA(20/50), EMA(12/26), RSI(14), MACD(12,26,9), Bollinger Bands(20,2), and Volume Analysis
          </p>
        </div>

        <div className="flex items-center gap-1.5">
          {['3mo', '6mo', '1y', '2y'].map((p) => (
            <button
              key={p}
              onClick={() => onPeriodChange(p)}
              className={`px-3 py-1.5 rounded-lg text-xs font-mono font-semibold transition-colors ${
                period === p
                  ? 'bg-blue-600 text-white'
                  : 'bg-[#0c1425] border border-slate-800 text-slate-400 hover:text-white'
              }`}
            >
              {p.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {/* Price + Moving Averages + Bollinger Bands */}
      <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
          <div>
            <h2 className="text-sm font-semibold text-white">
              {selectedSymbol} — Price, Moving Averages & Bollinger Bands
            </h2>
            <p className="text-xs text-slate-400">
              Latest: {formatCurrency(marketData?.latest_price ?? 0, marketData?.currency)} | Source:{' '}
              <span className="font-mono text-blue-400">{marketData?.data_source}</span>
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-400">Overall Bias:</span>
            <SignalBadge signal={indicatorsData?.technical_bias || 'HOLD'} />
          </div>
        </div>

        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={series}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 11 }} minTickGap={25} />
              <YAxis domain={['auto', 'auto']} tick={{ fill: '#94a3b8', fontSize: 11 }} width={65} />
              <Tooltip contentStyle={{ backgroundColor: '#0c1425', borderColor: '#334155', fontSize: '12px' }} />
              <Line type="monotone" dataKey="close" name="Close" stroke="#3b82f6" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="sma_20" name="SMA 20" stroke="#10b981" strokeWidth={1.5} dot={false} />
              <Line type="monotone" dataKey="sma_50" name="SMA 50" stroke="#f59e0b" strokeWidth={1.5} dot={false} />
              <Line type="monotone" dataKey="bb_upper" name="BB Upper" stroke="#64748b" strokeDasharray="4 4" dot={false} />
              <Line type="monotone" dataKey="bb_lower" name="BB Lower" stroke="#64748b" strokeDasharray="4 4" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* RSI & MACD Charts */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Relative Strength Index — RSI (14)</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 10 }} minTickGap={25} />
                <YAxis domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 11 }} width={40} />
                <Tooltip contentStyle={{ backgroundColor: '#0c1425', borderColor: '#334155', fontSize: '12px' }} />
                <ReferenceLine y={70} stroke="#ef4444" strokeDasharray="3 3" />
                <ReferenceLine y={30} stroke="#10b981" strokeDasharray="3 3" />
                <Line type="monotone" dataKey="rsi_14" name="RSI (14)" stroke="#a855f7" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
          <h2 className="text-sm font-semibold text-white mb-3">MACD (12, 26, 9)</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 10 }} minTickGap={25} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} width={45} />
                <Tooltip contentStyle={{ backgroundColor: '#0c1425', borderColor: '#334155', fontSize: '12px' }} />
                <ReferenceLine y={0} stroke="#475569" />
                <Bar dataKey="macd_hist" name="Histogram" fill="#3b82f6" opacity={0.5} />
                <Line type="monotone" dataKey="macd" name="MACD" stroke="#10b981" strokeWidth={1.8} dot={false} />
                <Line type="monotone" dataKey="macd_signal" name="Signal" stroke="#f59e0b" strokeWidth={1.5} dot={false} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Volume & Breakdown Table */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Volume Participation</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={series.slice(-60)}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 10 }} minTickGap={20} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} width={60} />
                <Tooltip contentStyle={{ backgroundColor: '#0c1425', borderColor: '#334155', fontSize: '12px' }} />
                <Bar dataKey="volume" name="Volume" fill="#0ea5e9" radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Indicator Diagnostics</h2>
          <div className="space-y-2.5">
            {(indicatorsData?.signals || []).map((s) => (
              <div key={s.name} className="p-3 rounded-lg bg-[#060b16] border border-slate-800 flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-white">{s.name}</span>
                    <span className="text-xs font-mono text-blue-400">{s.value}</span>
                  </div>
                  <p className="text-xs text-slate-400 mt-1">{s.detail}</p>
                </div>
                <SignalBadge signal={s.signal} size="sm" />
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
