const API_BASE = import.meta.env.VITE_API_BASE || '/api';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }

  if (!res.ok) {
    const message = data?.detail || data?.message || `HTTP ${res.status} error`;
    throw new Error(message);
  }
  return data;
}

export const api = {
  getHealth: () => request('/health'),
  getWatchlist: (symbols) =>
    request(`/watchlist${symbols ? `?symbols=${encodeURIComponent(symbols.join(','))}` : ''}`),
  getMarket: (symbol, period = '1y', interval = '1d') =>
    request(`/market/${encodeURIComponent(symbol)}?period=${period}&interval=${interval}`),
  getIndicators: (symbol, period = '1y', limit = 180) =>
    request(`/indicators/${encodeURIComponent(symbol)}?period=${period}&limit=${limit}`),
  analyzeAgent: (symbol, period = '1y') =>
    request('/agent/analyze', {
      method: 'POST',
      body: JSON.stringify({ symbol, period }),
    }),
  decideAgent: (payload) =>
    request('/agent/decision', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getPortfolio: () => request('/portfolio'),
  resetPortfolio: () => request('/portfolio/reset', { method: 'POST' }),
  placeTrade: (payload) =>
    request('/trade', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getTradeHistory: (limit = 100) => request(`/trade/history?limit=${limit}`),
  runBacktest: (payload) =>
    request('/backtest', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getModelPerformance: () => request('/model/performance'),
  trainModel: (payload = {}) =>
    request('/model/train', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getSettings: () => request('/settings'),
  updateSettings: (payload) =>
    request('/settings', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
};
