import React, { useState } from 'react';
import { AlertTriangle, Bot, CheckCircle2, Play, ShieldAlert, Sparkles } from 'lucide-react';
import { formatCurrency, SignalBadge } from '../components/SignalBadge';

export default function AgentPage({
  selectedSymbol,
  agentResult,
  agentLoading,
  onAnalyze,
  onExecuteDecision,
}) {
  const [customQty, setCustomQty] = useState('');
  const [actionMsg, setActionMsg] = useState(null);
  const [actionErr, setActionErr] = useState(null);

  const handleExecute = async () => {
    setActionMsg(null);
    setActionErr(null);
    try {
      const qty = customQty ? parseInt(customQty, 10) : null;
      const res = await onExecuteDecision(qty);
      if (res?.executed_trade) {
        setActionMsg(
          `Executed simulated ${res.executed_trade.side} ${res.executed_trade.quantity} ${res.executed_trade.symbol} @ ${formatCurrency(
            res.executed_trade.price,
            res.currency
          )}`
        );
      } else {
        setActionMsg(
          `Decision completed (${res.signal}). No paper trade executed because signal is ${res.signal} or blocked by risk rules.`
        );
      }
    } catch (err) {
      setActionErr(err.message);
    }
  };

  const probs = agentResult?.ml_prediction?.probabilities || {};

  return (
    <div className="space-y-6">
      {/* Header & Controls */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <Bot className="w-5 h-5 text-blue-400" />
            AI Trading Agent Decision Engine
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            10-step autonomous pipeline combining Random Forest ML, technical indicators, deterministic risk controls, and Gemini reasoning
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <input
            type="number"
            min="1"
            value={customQty}
            onChange={(e) => setCustomQty(e.target.value)}
            placeholder="Auto Qty"
            className="w-28 px-3 py-2 rounded-lg bg-[#0c1425] border border-slate-700 text-xs font-mono text-white focus:outline-none focus:border-blue-500"
          />
          <button
            onClick={onAnalyze}
            disabled={agentLoading}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-semibold text-white transition-colors disabled:opacity-50"
          >
            <Sparkles className="w-4 h-4" />
            {agentLoading ? 'Running Pipeline...' : `Analyze ${selectedSymbol}`}
          </button>
          <button
            onClick={handleExecute}
            disabled={agentLoading}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white transition-colors disabled:opacity-50"
          >
            <Play className="w-4 h-4" />
            Analyze & Paper Trade
          </button>
        </div>
      </div>

      {actionMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{actionMsg}</span>
        </div>
      )}
      {actionErr && (
        <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{actionErr}</span>
        </div>
      )}

      {!agentResult ? (
        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-12 text-center text-sm text-slate-400">
          Click <span className="text-blue-400 font-semibold">Analyze {selectedSymbol}</span> to run the 10-step AI trading agent workflow.
        </div>
      ) : (
        <>
          {/* Decision Overview */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-xs text-slate-400 uppercase tracking-wider">Final Decision</div>
                  <div className="text-lg font-bold font-mono text-white mt-0.5">{agentResult.symbol}</div>
                </div>
                <SignalBadge signal={agentResult.signal} size="lg" />
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-3 rounded-lg bg-[#060b16] border border-slate-800">
                  <div className="text-slate-400">Current Price</div>
                  <div className="mt-1 font-mono font-bold text-white">
                    {formatCurrency(agentResult.latest_price, agentResult.currency)}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-[#060b16] border border-slate-800">
                  <div className="text-slate-400">Confidence Score</div>
                  <div className="mt-1 font-mono font-bold text-blue-400">
                    {(agentResult.confidence * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-[#060b16] border border-slate-800">
                  <div className="text-slate-400">Market Regime</div>
                  <div className="mt-1 font-semibold text-slate-200">{agentResult.trend_regime}</div>
                </div>
                <div className="p-3 rounded-lg bg-[#060b16] border border-slate-800">
                  <div className="text-slate-400">Raw Model Signal</div>
                  <div className="mt-1 font-mono font-semibold text-slate-200">{agentResult.raw_model_signal}</div>
                </div>
              </div>

              {/* ML Probability Bars */}
              <div className="space-y-2 pt-1">
                <div className="text-xs font-semibold text-slate-300">Random Forest Class Probabilities</div>
                {['BUY', 'HOLD', 'SELL'].map((cls) => {
                  const pct = (probs[cls] ?? 0) * 100;
                  const barColor =
                    cls === 'BUY' ? 'bg-emerald-500' : cls === 'SELL' ? 'bg-rose-500' : 'bg-amber-500';
                  return (
                    <div key={cls} className="space-y-1">
                      <div className="flex justify-between text-xs font-mono">
                        <span className="text-slate-300">{cls}</span>
                        <span className="text-slate-400">{pct.toFixed(1)}%</span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                        <div className={`h-full ${barColor}`} style={{ width: `${pct}%` }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Risk Management Gatekeeper */}
            <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-amber-400" />
                  Risk Assessment Gatekeeper
                </h2>
                <span
                  className={`px-2.5 py-0.5 rounded-full text-xs font-mono font-semibold ${
                    agentResult.risk_assessment.approved
                      ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30'
                      : 'bg-rose-500/15 text-rose-400 border border-rose-500/30'
                  }`}
                >
                  {agentResult.risk_assessment.risk_level}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-3 rounded-lg bg-[#060b16] border border-slate-800">
                  <div className="text-slate-400">Recommended Qty</div>
                  <div className="mt-1 font-mono font-bold text-white">
                    {agentResult.risk_assessment.recommended_quantity} shares
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-[#060b16] border border-slate-800">
                  <div className="text-slate-400">Order Value</div>
                  <div className="mt-1 font-mono font-bold text-white">
                    {formatCurrency(agentResult.risk_assessment.estimated_order_value, agentResult.currency)}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-[#060b16] border border-slate-800">
                  <div className="text-slate-400">Stop-Loss</div>
                  <div className="mt-1 font-mono font-semibold text-rose-400">
                    {formatCurrency(agentResult.risk_assessment.stop_loss_price, agentResult.currency)}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-[#060b16] border border-slate-800">
                  <div className="text-slate-400">Take-Profit</div>
                  <div className="mt-1 font-mono font-semibold text-emerald-400">
                    {formatCurrency(agentResult.risk_assessment.take_profit_price, agentResult.currency)}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-[#060b16] border border-slate-800">
                  <div className="text-slate-400">Risk / Reward</div>
                  <div className="mt-1 font-mono font-semibold text-blue-400">
                    {agentResult.risk_assessment.risk_reward_ratio}:1
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-[#060b16] border border-slate-800">
                  <div className="text-slate-400">Exposure (Curr → Proj)</div>
                  <div className="mt-1 font-mono text-slate-200">
                    {agentResult.risk_assessment.portfolio_exposure_pct}% →{' '}
                    {agentResult.risk_assessment.projected_exposure_pct}%
                  </div>
                </div>
              </div>

              {(agentResult.risk_assessment.blocks.length > 0 ||
                agentResult.risk_assessment.warnings.length > 0) && (
                <div className="space-y-1.5 text-xs">
                  {agentResult.risk_assessment.blocks.map((b, idx) => (
                    <div key={idx} className="p-2 rounded bg-rose-500/10 border border-rose-500/30 text-rose-300">
                      BLOCK: {b}
                    </div>
                  ))}
                  {agentResult.risk_assessment.warnings.map((w, idx) => (
                    <div key={idx} className="p-2 rounded bg-amber-500/10 border border-amber-500/30 text-amber-300">
                      WARN: {w}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Natural Language Explanation */}
            <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5 flex flex-col">
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-sm font-semibold text-white">AI Natural Language Reasoning</h2>
                <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-blue-500/15 text-blue-300">
                  {agentResult.reasoning_source}
                </span>
              </div>
              <div className="flex-1 p-3.5 rounded-lg bg-[#060b16] border border-slate-800 text-xs text-slate-200 leading-relaxed whitespace-pre-line overflow-y-auto max-h-72">
                {agentResult.explanation}
              </div>
            </div>
          </div>

          {/* 10-Step Workflow Trace */}
          <div className="rounded-xl bg-[#0c1425] border border-slate-800/80 p-5">
            <h2 className="text-sm font-semibold text-white mb-4">10-Step Agent Execution Workflow</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-3">
              {agentResult.workflow_steps.map((ws) => (
                <div key={ws.step} className="p-3 rounded-lg bg-[#060b16] border border-slate-800">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-mono text-blue-400 font-bold">STEP {ws.step}</span>
                    <span
                      className={`text-[10px] font-mono uppercase px-1.5 py-0.5 rounded ${
                        ws.status === 'completed'
                          ? 'bg-emerald-500/15 text-emerald-400'
                          : ws.status === 'guarded'
                          ? 'bg-amber-500/15 text-amber-300'
                          : 'bg-slate-800 text-slate-400'
                      }`}
                    >
                      {ws.status}
                    </span>
                  </div>
                  <div className="mt-1.5 text-xs font-semibold text-white">{ws.name}</div>
                  <p className="mt-1 text-[11px] text-slate-400 leading-snug">{ws.summary}</p>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
