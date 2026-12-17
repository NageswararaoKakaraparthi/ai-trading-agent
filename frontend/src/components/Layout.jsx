import React, { useState } from 'react';
import {
  Activity,
  Bot,
  Briefcase,
  CandlestickChart,
  Cpu,
  History,
  LayoutDashboard,
  Menu,
  RefreshCw,
  Search,
  Settings,
  ShieldCheck,
  Wallet,
  X,
} from 'lucide-react';
import { formatCurrency } from './SignalBadge';

export const PRESET_SYMBOLS = [
  { symbol: 'RELIANCE.NS', label: 'Reliance Ind (NSE)' },
  { symbol: 'TCS.NS', label: 'TCS (NSE)' },
  { symbol: 'INFY.NS', label: 'Infosys (NSE)' },
  { symbol: 'HDFCBANK.NS', label: 'HDFC Bank (NSE)' },
  { symbol: 'ICICIBANK.NS', label: 'ICICI Bank (NSE)' },
  { symbol: 'SBIN.NS', label: 'State Bank (NSE)' },
  { symbol: 'AAPL', label: 'Apple (NASDAQ)' },
  { symbol: 'MSFT', label: 'Microsoft (NASDAQ)' },
];

export const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'market', label: 'Market Analysis', icon: CandlestickChart },
  { id: 'agent', label: 'AI Trading Agent', icon: Bot },
  { id: 'portfolio', label: 'Portfolio Management', icon: Briefcase },
  { id: 'paper-trading', label: 'Paper Trading', icon: Wallet },
  { id: 'backtesting', label: 'Backtesting', icon: History },
  { id: 'model', label: 'Model Performance', icon: Cpu },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export default function Layout({
  activePage,
  onNavigate,
  selectedSymbol,
  onSymbolChange,
  portfolio,
  health,
  onRefresh,
  isRefreshing,
  children,
}) {
  const [customInput, setCustomInput] = useState(selectedSymbol);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleSymbolSubmit = (e) => {
    e.preventDefault();
    const cleaned = customInput.trim().toUpperCase();
    if (cleaned) {
      onSymbolChange(cleaned);
    }
  };

  return (
    <div className="min-h-screen bg-[#060b16] text-slate-100 flex">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-[#0a1120] border-r border-slate-800/80 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="h-16 px-5 flex items-center justify-between border-b border-slate-800/80">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-blue-500 to-emerald-500 flex items-center justify-center shadow-lg shadow-blue-500/20">
              <Activity className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight text-white">QuantAgent AI</div>
              <div className="text-[11px] text-emerald-400 font-mono">PAPER TERMINAL</div>
            </div>
          </div>
          <button
            onClick={() => setMobileMenuOpen(false)}
            className="lg:hidden text-slate-400 hover:text-white"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activePage === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  onNavigate(item.id);
                  setMobileMenuOpen(false);
                }}
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  active
                    ? 'bg-blue-600/15 text-blue-400 border border-blue-500/30 shadow-sm'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/50 border border-transparent'
                }`}
              >
                <Icon className={`w-4 h-4 ${active ? 'text-blue-400' : 'text-slate-400'}`} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800/80 space-y-2.5 text-xs">
          <div className="p-3 rounded-lg bg-[#0c1425] border border-slate-800">
            <div className="flex items-center justify-between text-slate-400">
              <span>Backend API</span>
              <span className="flex items-center gap-1.5 font-mono text-emerald-400">
                <span className={`w-2 h-2 rounded-full ${health?.status === 'ok' ? 'bg-emerald-400 animate-pulse' : 'bg-rose-400'}`} />
                {health?.status === 'ok' ? 'ONLINE' : 'OFFLINE'}
              </span>
            </div>
            <div className="mt-1.5 flex items-center justify-between text-slate-400">
              <span>ML Engine</span>
              <span className="font-mono text-blue-400">
                {health?.model_loaded ? 'RF READY' : 'PENDING'}
              </span>
            </div>
            <div className="mt-1.5 flex items-center justify-between text-slate-400">
              <span>Gemini AI</span>
              <span className={`font-mono ${health?.gemini_configured ? 'text-emerald-400' : 'text-amber-400'}`}>
                {health?.gemini_configured ? 'CONNECTED' : 'FALLBACK'}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2 text-[11px] text-slate-500 px-1">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
            <span>Simulated paper trading only. No real funds at risk.</span>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Topbar */}
        <header className="h-16 bg-[#0a1120]/90 backdrop-blur border-b border-slate-800/80 px-4 lg:px-6 flex items-center justify-between gap-4 sticky top-0 z-30">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 rounded-lg bg-slate-800/60 text-slate-300 hover:text-white"
            >
              <Menu className="w-5 h-5" />
            </button>

            <form onSubmit={handleSymbolSubmit} className="flex items-center gap-2">
              <div className="relative">
                <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={customInput}
                  onChange={(e) => setCustomInput(e.target.value)}
                  placeholder="Ticker e.g. RELIANCE.NS"
                  className="w-40 sm:w-48 pl-9 pr-3 py-1.5 rounded-lg bg-[#060b16] border border-slate-700 text-sm font-mono text-white focus:outline-none focus:border-blue-500"
                />
              </div>
              <button
                type="submit"
                className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-semibold text-white transition-colors"
              >
                Load
              </button>
            </form>

            <div className="hidden xl:flex items-center gap-1.5">
              {PRESET_SYMBOLS.slice(0, 5).map((item) => (
                <button
                  key={item.symbol}
                  onClick={() => {
                    setCustomInput(item.symbol);
                    onSymbolChange(item.symbol);
                  }}
                  className={`px-2.5 py-1 rounded-md text-xs font-mono transition-colors ${
                    selectedSymbol === item.symbol
                      ? 'bg-blue-500/20 text-blue-300 border border-blue-500/40'
                      : 'bg-slate-800/50 text-slate-400 hover:text-slate-200 border border-slate-800'
                  }`}
                >
                  {item.symbol}
                </button>
              ))}
            </div>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            {portfolio && (
              <div className="hidden sm:flex items-center gap-4 px-3.5 py-1.5 rounded-lg bg-[#0c1425] border border-slate-800 text-xs">
                <div>
                  <span className="text-slate-400 mr-1.5">Equity:</span>
                  <span className="font-mono font-semibold text-white">
                    {formatCurrency(portfolio.total_portfolio_value)}
                  </span>
                </div>
                <div className="h-3.5 w-px bg-slate-700" />
                <div>
                  <span className="text-slate-400 mr-1.5">Cash:</span>
                  <span className="font-mono font-semibold text-emerald-400">
                    {formatCurrency(portfolio.available_cash)}
                  </span>
                </div>
              </div>
            )}

            <button
              onClick={onRefresh}
              disabled={isRefreshing}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-200 transition-colors disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? 'animate-spin text-blue-400' : ''}`} />
              <span className="hidden sm:inline">Refresh</span>
            </button>
          </div>
        </header>

        {/* Page Body */}
        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
