import React, { useCallback, useEffect, useState } from 'react';
import Layout from './components/Layout';
import DashboardPage from './pages/DashboardPage';
import MarketAnalysisPage from './pages/MarketAnalysisPage';
import AgentPage from './pages/AgentPage';
import PortfolioPage from './pages/PortfolioPage';
import PaperTradingPage from './pages/PaperTradingPage';
import BacktestingPage from './pages/BacktestingPage';
import ModelPerformancePage from './pages/ModelPerformancePage';
import SettingsPage from './pages/SettingsPage';
import { api } from './services/api';

export default function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [selectedSymbol, setSelectedSymbol] = useState('RELIANCE.NS');
  const [period, setPeriod] = useState('1y');

  const [health, setHealth] = useState(null);
  const [marketData, setMarketData] = useState(null);
  const [indicatorsData, setIndicatorsData] = useState(null);
  const [portfolio, setPortfolio] = useState(null);
  const [tradeHistory, setTradeHistory] = useState([]);
  const [watchlist, setWatchlist] = useState([]);
  const [agentResult, setAgentResult] = useState(null);
  const [modelMetrics, setModelMetrics] = useState(null);
  const [riskSettings, setRiskSettings] = useState(null);

  const [isRefreshing, setIsRefreshing] = useState(false);
  const [agentLoading, setAgentLoading] = useState(false);
  const [globalError, setGlobalError] = useState(null);

  const loadCoreData = useCallback(async (sym, per) => {
    setIsRefreshing(true);
    setGlobalError(null);
    try {
      const [h, mkt, ind, port, hist, sett] = await Promise.all([
        api.getHealth(),
        api.getMarket(sym, per),
        api.getIndicators(sym, per),
        api.getPortfolio(),
        api.getTradeHistory(100),
        api.getSettings(),
      ]);
      setHealth(h);
      setMarketData(mkt);
      setIndicatorsData(ind);
      setPortfolio(port);
      setTradeHistory(hist);
      setRiskSettings(sett.risk_settings);
    } catch (err) {
      setGlobalError(err.message);
    } finally {
      setIsRefreshing(false);
    }
  }, []);

  const loadSecondaryData = useCallback(async () => {
    try {
      const [wl, mdl] = await Promise.all([api.getWatchlist(), api.getModelPerformance()]);
      setWatchlist(wl.quotes || []);
      setModelMetrics(mdl);
    } catch {
      // Non-fatal
    }
  }, []);

  const runAnalysis = useCallback(async (sym, per) => {
    setAgentLoading(true);
    try {
      const res = await api.analyzeAgent(sym, per);
      setAgentResult(res);
    } catch (err) {
      setGlobalError(err.message);
    } finally {
      setAgentLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCoreData(selectedSymbol, period);
  }, [selectedSymbol, period, loadCoreData]);

  useEffect(() => {
    loadSecondaryData();
  }, [loadSecondaryData]);

  useEffect(() => {
    runAnalysis(selectedSymbol, period);
  }, [selectedSymbol, period, runAnalysis]);

  const handleExecuteDecision = async (quantity) => {
    setAgentLoading(true);
    try {
      const res = await api.decideAgent({
        symbol: selectedSymbol,
        period,
        execute_paper_trade: true,
        quantity: quantity || null,
      });
      setAgentResult(res);
      const [port, hist] = await Promise.all([api.getPortfolio(), api.getTradeHistory(100)]);
      setPortfolio(port);
      setTradeHistory(hist);
      return res;
    } finally {
      setAgentLoading(false);
    }
  };

  const handlePlaceTrade = async (payload) => {
    const res = await api.placeTrade(payload);
    setPortfolio(res.portfolio);
    const hist = await api.getTradeHistory(100);
    setTradeHistory(hist);
    return res;
  };

  const handleClosePosition = async (symbol, quantity) => {
    await handlePlaceTrade({
      symbol,
      side: 'SELL',
      quantity,
      order_source: 'PORTFOLIO_CLOSE',
      notes: 'Closed position from Portfolio page',
    });
  };

  const handleResetPortfolio = async () => {
    const port = await api.resetPortfolio();
    setPortfolio(port);
    setTradeHistory([]);
  };

  return (
    <Layout
      activePage={activePage}
      onNavigate={setActivePage}
      selectedSymbol={selectedSymbol}
      onSymbolChange={setSelectedSymbol}
      portfolio={portfolio}
      health={health}
      onRefresh={() => {
        loadCoreData(selectedSymbol, period);
        loadSecondaryData();
      }}
      isRefreshing={isRefreshing}
    >
      {globalError && (
        <div className="mb-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300 flex items-center justify-between">
          <span>API Notice: {globalError}</span>
          <button onClick={() => setGlobalError(null)} className="text-rose-200 underline ml-4">
            Dismiss
          </button>
        </div>
      )}

      {activePage === 'dashboard' && (
        <DashboardPage
          selectedSymbol={selectedSymbol}
          marketData={marketData}
          indicatorsData={indicatorsData}
          portfolio={portfolio}
          agentResult={agentResult}
          watchlist={watchlist}
          onSelectSymbol={setSelectedSymbol}
          onRunAgent={() => runAnalysis(selectedSymbol, period)}
          onNavigate={setActivePage}
          agentLoading={agentLoading}
        />
      )}

      {activePage === 'market' && (
        <MarketAnalysisPage
          selectedSymbol={selectedSymbol}
          period={period}
          onPeriodChange={setPeriod}
          marketData={marketData}
          indicatorsData={indicatorsData}
        />
      )}

      {activePage === 'agent' && (
        <AgentPage
          selectedSymbol={selectedSymbol}
          agentResult={agentResult}
          agentLoading={agentLoading}
          onAnalyze={() => runAnalysis(selectedSymbol, period)}
          onExecuteDecision={handleExecuteDecision}
        />
      )}

      {activePage === 'portfolio' && (
        <PortfolioPage
          portfolio={portfolio}
          onClosePosition={handleClosePosition}
          onResetPortfolio={handleResetPortfolio}
        />
      )}

      {activePage === 'paper-trading' && (
        <PaperTradingPage
          selectedSymbol={selectedSymbol}
          marketData={marketData}
          portfolio={portfolio}
          tradeHistory={tradeHistory}
          riskSettings={riskSettings}
          onPlaceTrade={handlePlaceTrade}
        />
      )}

      {activePage === 'backtesting' && <BacktestingPage selectedSymbol={selectedSymbol} />}

      {activePage === 'model' && (
        <ModelPerformancePage modelMetrics={modelMetrics} onModelUpdated={setModelMetrics} />
      )}

      {activePage === 'settings' && (
        <SettingsPage
          riskSettings={riskSettings}
          health={health}
          onSettingsUpdated={setRiskSettings}
        />
      )}
    </Layout>
  );
}
