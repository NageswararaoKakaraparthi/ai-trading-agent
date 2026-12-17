import React from 'react';
import { ArrowDownRight, ArrowUpRight, Minus } from 'lucide-react';

export function formatCurrency(value, currency = 'INR') {
  const num = Number(value ?? 0);
  const symbol = currency === 'USD' ? '$' : '₹';
  const locale = currency === 'USD' ? 'en-US' : 'en-IN';
  return `${symbol}${num.toLocaleString(locale, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

export function formatSignedCurrency(value, currency = 'INR') {
  const num = Number(value ?? 0);
  const sign = num > 0 ? '+' : num < 0 ? '-' : '';
  return `${sign}${formatCurrency(Math.abs(num), currency)}`;
}

export function SignalBadge({ signal, size = 'md' }) {
  const norm = (signal || 'HOLD').toUpperCase();
  const styles = {
    BUY: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/40',
    SELL: 'bg-rose-500/15 text-rose-400 border-rose-500/40',
    HOLD: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
  };
  const sizes = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-1 text-xs font-semibold',
    lg: 'px-4 py-1.5 text-sm font-bold tracking-wide',
  };
  const Icon = norm === 'BUY' ? ArrowUpRight : norm === 'SELL' ? ArrowDownRight : Minus;

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border font-mono ${styles[norm] || styles.HOLD} ${sizes[size]}`}
    >
      <Icon className="w-3.5 h-3.5" />
      {norm}
    </span>
  );
}

export function StatCard({ title, value, subtitle, trend, icon: Icon, accent = 'blue' }) {
  const accentMap = {
    blue: 'from-blue-500/15 to-transparent border-blue-500/20 text-blue-400',
    green: 'from-emerald-500/15 to-transparent border-emerald-500/20 text-emerald-400',
    red: 'from-rose-500/15 to-transparent border-rose-500/20 text-rose-400',
    amber: 'from-amber-500/15 to-transparent border-amber-500/20 text-amber-400',
  };

  return (
    <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-4 shadow-lg shadow-black/20 hover:border-slate-700/80 transition-colors">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{title}</p>
          <p className="mt-2 text-2xl font-bold font-mono text-slate-100">{value}</p>
        </div>
        {Icon && (
          <div className={`p-2.5 rounded-lg bg-gradient-to-br border ${accentMap[accent] || accentMap.blue}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
      {(subtitle || trend !== undefined) && (
        <div className="mt-2 flex items-center gap-2 text-xs">
          {trend !== undefined && (
            <span className={`font-mono font-semibold ${trend >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
              {trend >= 0 ? '+' : ''}
              {Number(trend).toFixed(2)}%
            </span>
          )}
          {subtitle && <span className="text-slate-400 truncate">{subtitle}</span>}
        </div>
      )}
    </div>
  );
}
