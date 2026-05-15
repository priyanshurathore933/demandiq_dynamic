/**
 * ValidationTab.jsx — DemandIQ Prediction Validation Page
 *
 * Usage in App.jsx:
 *   import ValidationTab from "./ValidationTab.jsx";
 *   // Add to TABS array:
 *   { id: "validation", icon: "◎", label: "Validation", badge: "NEW" }
 *   // Add to render switch:
 *   {tab === "validation" && <ValidationTab api={api} />}
 */

import React, { useState, useEffect, useCallback } from "react";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend, ReferenceLine, BarChart, Bar,
} from "recharts";

// ─── API helper ───────────────────────────────────────────────────────────────
const BASE = import.meta.env?.VITE_API_URL || "http://localhost:5000/api";

async function apiFetch(endpoint, opts = {}) {
  const res = await fetch(`${BASE}${endpoint}`, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  const json = await res.json();
  if (!res.ok) throw new Error(json.error || `HTTP ${res.status}`);
  return json;
}

// ─── Skeleton ─────────────────────────────────────────────────────────────────
const Sk = ({ h = 16, w = "100%", r = 8 }) => (
  <div style={{
    height: h, width: w, borderRadius: r,
    background: "linear-gradient(90deg, #f1f5f9 25%, #e2e8f0 50%, #f1f5f9 75%)",
    backgroundSize: "200%", animation: "shimmer 1.4s infinite",
  }} />
);

const ChartTip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div style={{
      background: "#ffffff", border: "1px solid #e2e8f0",
      borderRadius: 10, padding: "10px 14px", fontSize: 12,
      boxShadow: "0 4px 6px -1px rgba(0,0,0,0.05)"
    }}>
      <div style={{ color: "#1e293b", fontWeight: 700, marginBottom: 6 }}>{label}</div>
      {payload.map(p => (
        <div key={p.name} style={{ display:"flex", gap:8, alignItems:"center", color:"#64748b", marginBottom:3 }}>
          <span style={{ width:8, height:8, borderRadius:"50%", background:p.color, display:"inline-block", flexShrink:0 }} />
          {p.name}:
          <span style={{ color:"#1e293b", fontWeight:700, marginLeft:4 }}>
            {typeof p.value === "number" ? p.value.toFixed(1) : p.value} units
          </span>
        </div>
      ))}
    </div>
  );
};

// ─── Metric card ──────────────────────────────────────────────────────────────
const MetricCard = ({ label, value, sub, color, icon, loading }) => (
  <div style={{
    background: "#ffffff", border: `1px solid #e2e8f0`, boxShadow: "0 2px 4px rgba(0,0,0,0.02)",
    borderRadius: 12, padding: "18px 20px", position: "relative", overflow: "visible",
  }}>
    <div style={{ position:"absolute", top:0, left:16, right:16, height:2, borderRadius:"0 0 3px 3px", background: color }} />
    <div style={{ display:"flex", alignItems:"center", justifyContent:"space-between", marginBottom:10 }}>
      <div style={{ fontSize:11, color:"#64748b", textTransform:"uppercase", letterSpacing:".07em" }}>{label}</div>
      <div style={{ fontSize:20, opacity:.7 }}>{icon}</div>
    </div>
    {loading ? (
      <><Sk h={28} w="55%" /><div style={{height:6}}/><Sk h={11} w="40%" /></>
    ) : (
      <>
        <div style={{ fontSize:28, fontWeight:900, color, lineHeight:1.1 }}>{value}</div>
        {sub && <div style={{ fontSize:12, color:"#94a3b8", marginTop:5 }}>{sub}</div>}
      </>
    )}
    <div style={{ position:"absolute", right:-16, bottom:-16, width:64, height:64, borderRadius:"50%", background:color, opacity:.06 }} />
  </div>
);

// ─── Accuracy gauge ───────────────────────────────────────────────────────────
const AccuracyGauge = ({ accuracy }) => {
  const clamp = Math.min(100, Math.max(0, accuracy));
  const color = clamp >= 80 ? "#34d399" : clamp >= 60 ? "#fbbf24" : "#f87171";
  const label = clamp >= 80 ? "Excellent" : clamp >= 60 ? "Good" : "Needs Improvement";

  // SVG arc parameters
  const r   = 54;
  const cx  = 70;
  const cy  = 70;
  const circ = Math.PI * r;          // half-circle circumference
  const dash = (clamp / 100) * circ;
  const gap  = circ - dash;

  return (
    <div style={{ display:"flex", flexDirection:"column", alignItems:"center", padding:"10px 0" }}>
      <svg width={140} height={90} style={{ overflow:"visible" }}>
        {/* Track */}
        <path
          d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
          fill="none" stroke="#f1f5f9" strokeWidth={10} strokeLinecap="round"
        />
        {/* Fill */}
        <path
          d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
          fill="none" stroke={color} strokeWidth={10} strokeLinecap="round"
          strokeDasharray={`${dash} ${gap}`}
          style={{ transition:"stroke-dasharray 1s ease, stroke .4s ease" }}
        />
        {/* Center text */}
        <text x={cx} y={cy - 4} textAnchor="middle" fill={color} fontSize={22} fontWeight={900} fontFamily="'Plus Jakarta Sans',sans-serif">
          {clamp.toFixed(1)}%
        </text>
        <text x={cx} y={cy + 14} textAnchor="middle" fill="#94a3b8" fontSize={11} fontFamily="'Plus Jakarta Sans',sans-serif">
          {label}
        </text>
      </svg>
    </div>
  );
};

// ─── Residuals mini chart ─────────────────────────────────────────────────────
const ResidualsChart = ({ actual, predicted, dates }) => {
  const data = dates.map((d, i) => ({
    date:     d.slice(5),  // MM-DD
    residual: actual[i] != null && predicted[i] != null ? +(actual[i] - predicted[i]).toFixed(2) : null,
  })).filter(d => d.residual != null);

  return (
    <ResponsiveContainer width="100%" height={130}>
      <BarChart data={data} barSize={Math.max(2, Math.min(12, Math.floor(600 / Math.max(data.length, 1))))}>
        <XAxis dataKey="date" tick={{ fontSize: 9, fill: "#4b5563" }} interval="preserveStartEnd" />
        <YAxis tick={{ fontSize: 9, fill: "#4b5563" }} />
        <CartesianGrid stroke="#ffffff" />
        <Tooltip
          formatter={(v) => [v.toFixed(2) + " units", "Residual (Actual − Predicted)"]}
          contentStyle={{ background: "#ffffff", border: "1px solid #e2e8f0", borderRadius: 8, fontSize: 12, boxShadow: "0 4px 12px rgba(0,0,0,0.08)" }}
        />
        <ReferenceLine y={0} stroke="#cbd5e1" strokeDasharray="4 4" />
        <Bar
          dataKey="residual"
          name="Residual"
          fill="#a78bfa"
          radius={[3, 3, 0, 0]}
          cells={data.map((d, i) => (
            <cell key={i} fill={d.residual >= 0 ? "#34d399" : "#f87171"} />
          ))}
        />
      </BarChart>
    </ResponsiveContainer>
  );
};

// ─── Error distribution bar ───────────────────────────────────────────────────
const ErrorDist = ({ actual, predicted }) => {
  if (!actual.length) return null;
  const errors = actual.map((a, i) => Math.abs(a - (predicted[i] || 0)));
  const buckets = [
    { label: "< 5",  count: errors.filter(e => e < 5).length,              color: "#34d399" },
    { label: "5–15", count: errors.filter(e => e >= 5  && e < 15).length,  color: "#fbbf24" },
    { label: "15–30",count: errors.filter(e => e >= 15 && e < 30).length,  color: "#fb923c" },
    { label: "> 30", count: errors.filter(e => e >= 30).length,             color: "#f87171" },
  ];
  const max = Math.max(...buckets.map(b => b.count), 1);
  return (
    <div style={{ display:"flex", flexDirection:"column", gap:8 }}>
      {buckets.map(b => (
        <div key={b.label} style={{ display:"flex", alignItems:"center", gap:10 }}>
          <div style={{ fontSize:11, color:"#94a3b8", width:36, textAlign:"right", flexShrink:0 }}>{b.label}</div>
          <div style={{ flex:1, height:14, background:"#f1f5f9", borderRadius:7, overflow:"hidden" }}>
            <div style={{ height:"100%", width:`${(b.count / max) * 100}%`, background:b.color, borderRadius:7, transition:"width .8s ease" }} />
          </div>
          <div style={{ fontSize:11, color:b.color, fontWeight:700, width:20, flexShrink:0 }}>{b.count}</div>
        </div>
      ))}
    </div>
  );
};

// ─── Main component ───────────────────────────────────────────────────────────
export default function ValidationTab() {

  const [products,    setProducts]    = useState([]);
  const [selProd,     setSelProd]     = useState("");
  const [result,      setResult]      = useState(null);
  const [summary,     setSummary]     = useState([]);
  const [loadProd,    setLoadProd]    = useState(false);
  const [loadVal,     setLoadVal]     = useState(false);
  const [loadSum,     setLoadSum]     = useState(false);
  const [err,         setErr]         = useState("");
  const [activeView,  setActiveView]  = useState("chart");
  const [showAll,     setShowAll]     = useState(false);
  const [modelChoice, setModelChoice] = useState("prophet");

  // Load product list on mount
  useEffect(() => {
    setLoadProd(true);
    apiFetch("/validate-prediction/products")
      .then(data => { setProducts(Array.isArray(data) ? data : []); })
      .catch(e  => { setErr(e.message); })
      .finally(() => setLoadProd(false));
  }, []);

  // Run validation
  const runValidation = useCallback(async () => {
    setErr(""); setResult(null); setLoadVal(true);
    try {
      const body = { 
        product_id: selProd ? Number(selProd) : null,
        model_choice: modelChoice
      };
      
      const data = await apiFetch("/validate-prediction", { 
        method: "POST", 
        body: JSON.stringify(body) 
      });

      // Basic stability check
      if (!data) throw new Error("No response from server");
      if (data.success === false || data.error) {
        throw new Error(data.error || "Validation failed on server");
      }

      setResult(data);
    } catch (e) {
      console.error("Validation Error:", e);
      setErr(e.message || "An unexpected error occurred during validation.");
    } finally {
      setLoadVal(false);
    }
  }, [selProd, modelChoice]);

  // Load summary leaderboard
  const loadSummary = useCallback(async () => {
    setLoadSum(true);
    setErr("");
    try {
      const data = await apiFetch("/validate-prediction/summary");
      if (Array.isArray(data)) {
        setSummary(data);
      } else if (data && data.success === false) {
        throw new Error(data.error || "Failed to load summary");
      } else {
        setSummary([]);
      }
    } catch (e) {
      console.error("Summary Error:", e);
      setErr("Leaderboard: " + e.message);
    } finally {
      setLoadSum(false);
    }
  }, []);

  // Build chart data
  const chartData = (result && result.dates && result.actuals)
    ? result.dates.map((d, i) => ({
        date:      d?.slice(5) || "??",
        actual:    result.actuals[i]    ?? null,
        predicted: result.predictions[i] ?? null,
      }))
    : [];

  const acc = result?.metrics?.accuracy || 0;
  const accColor = acc >= 80 ? "#34d399" : acc >= 60 ? "#fbbf24" : "#f87171";

  const prodName = result?.product_name || (products.find(p => String(p.id) === String(selProd))?.name || "All Products");

  return (
    <div style={{ display:"flex", flexDirection:"column", gap:20, fontFamily:"'Plus Jakarta Sans',sans-serif" }}>

      {/* Header */}
      <div style={{ display:"flex", justifyContent:"space-between", alignItems:"flex-start", flexWrap:"wrap", gap:12 }}>
        <div>
          <div style={{
            fontWeight: 900, fontSize: 22, color: "#1e293b"
          }}>◎ Prediction Validation</div>
          <div style={{ fontSize:12, color:"#64748b", marginTop:4 }}>
            80/20 train-test split · XGBoost-Prophet Hybrid · Production Metrics
          </div>
        </div>
        <button
          onClick={loadSummary}
          disabled={loadSum}
          className="btn"
          style={{ background: "#f1f5f9", color: "#1e293b", border: "1px solid #cbd5e1" }}
        >
          {loadSum ? "Loading…" : "↺ Load Leaderboard"}
        </button>
      </div>

      {/* Controls */}
      <div style={{
        background: "#ffffff", border: "1px solid #e2e8f0", boxShadow: "0 2px 4px rgba(0,0,0,0.02)",
        borderRadius: 12, padding:"18px 20px", display:"flex", gap:14, flexWrap:"wrap", alignItems:"flex-end",
      }}>
        <div style={{ flex:1, minWidth:200 }}>
          <div style={{ fontSize:11, color:"#64748b", textTransform:"uppercase", letterSpacing:".06em", marginBottom:6 }}>Select Product</div>
          {loadProd ? <Sk h={40} /> : (
            <select
              value={selProd}
              onChange={e => setSelProd(e.target.value)}
              style={{
                background:"#f8fafc", border:"1px solid #cbd5e1", borderRadius:10, padding:"10px 14px", 
                color:"#1e293b", fontSize:13, fontFamily:"'Plus Jakarta Sans',sans-serif", width:"100%", outline:"none",
                position: "relative", zIndex: 9999
              }}
            >
              <option value="">Select a Product</option>
              {products.map(p => (
                <option key={p.id} value={p.id}>
                  {p.name}{p.sale_days > 0 ? ` — ${p.sale_days} sale days` : ""}
                </option>
              ))}
            </select>
          )}
        </div>
        <div style={{ flexShrink:0 }}>
          <div style={{ fontSize:11, color:"#64748b", textTransform:"uppercase", letterSpacing:".06em", marginBottom:6 }}>ML Engine</div>
          <div style={{ display:"flex", background:"#f1f5f9", borderRadius:10, padding:4, border:"1px solid #cbd5e1" }}>
            <button onClick={() => setModelChoice("prophet")} style={{ padding:"6px 14px", borderRadius:7, border:"none", background: modelChoice === "prophet" ? "#ffffff" : "transparent", color: modelChoice === "prophet" ? "#6366f1" : "#64748b", boxShadow: modelChoice === "prophet" ? "0 2px 4px rgba(0,0,0,0.05)" : "none", fontSize:13, fontWeight:600, cursor:"pointer", transition:"all .2s" }}>Prophet</button>
            <button onClick={() => setModelChoice("xgboost")} style={{ padding:"6px 14px", borderRadius:7, border:"none", background: modelChoice === "xgboost" ? "#ffffff" : "transparent", color: modelChoice === "xgboost" ? "#6366f1" : "#64748b", boxShadow: modelChoice === "xgboost" ? "0 2px 4px rgba(0,0,0,0.05)" : "none", fontSize:13, fontWeight:600, cursor:"pointer", transition:"all .2s" }}>XGBoost</button>
          </div>
        </div>
        <div style={{ flexShrink:0 }}>
          <div style={{ fontSize:11, color:"#64748b", textTransform:"uppercase", letterSpacing:".06em", marginBottom:6 }}>Action</div>
          <button
            onClick={runValidation}
            disabled={loadVal || !selProd}
            className="btn"
            style={{
              background:"#6366f1",
              boxShadow:"0 4px 12px rgba(124,58,237,.3)",
              opacity: (loadVal || !selProd) ? 0.5 : 1,
              cursor: (loadVal || !selProd) ? "not-allowed" : "pointer",
            }}
          >
            {loadVal ? (
              <>
                <span style={{ display:"inline-block", width:14, height:14, borderRadius:"50%", border:"2px solid rgba(255,255,255,.3)", borderTopColor:"#ffffff", animation:"spin .75s linear infinite" }} />
                Training...
              </>
            ) : "▶ Run Validation"}
          </button>
        </div>

        {result && !loadVal && (
          <div style={{
            display:"flex", alignItems:"center", gap:10, padding:"10px 16px",
            background:`${accColor}11`, border:`1px solid ${accColor}33`,
            borderRadius:10, fontSize:13,
          }}>
            <span style={{ fontSize:18 }}>{acc >= 80 ? "🟢" : acc >= 60 ? "🟡" : "🔴"}</span>
            <div>
              <div style={{ fontWeight:700, color:accColor }}>Model Success ({acc.toFixed(1)}% Accuracy)</div>
              <div style={{ fontSize:11, color:"#64748b" }}>{result.model_used} active</div>
            </div>
          </div>
        )}
      </div>

      {/* Error */}
      {err && (
        <div style={{
          background:"#fef2f2", border:"1px solid #fee2e2",
          borderRadius:12, padding:"12px 16px", color:"#ef4444", fontSize:13,
          display:"flex", alignItems:"center", gap:10,
        }}>
          ⚠ <strong>Stability Guard:</strong> {err}
          <button onClick={() => setErr("")} style={{ marginLeft:"auto", background:"none", border:"none", cursor:"pointer", color:"#ef4444", fontSize:16 }}>✕</button>
        </div>
      )}

      {/* Results */}
      {(result || loadVal) && (
        <>
          {/* Metric cards */}
          <div style={{ display:"grid", gridTemplateColumns:"repeat(auto-fit,minmax(170px,1fr))", gap:14 }}>
            <div style={{
              background:"#ffffff", border:`1px solid ${accColor}33`,
              borderRadius:12, padding:"18px 20px", position:"relative", overflow:"hidden",
              gridColumn: "span 1",
            }}>
              <div style={{ position:"absolute", top:0, left:16, right:16, height:2, borderRadius:"0 0 3px 3px", background:accColor }} />
              <div style={{ fontSize:11, color:"rgba(148,163,184,.5)", textTransform:"uppercase", letterSpacing:".07em", marginBottom:8 }}>Model Accuracy</div>
              {loadVal ? <><Sk h={60} /><div style={{height:8}}/><Sk h={11} w="60%" /></> : (
                <>
                  <AccuracyGauge accuracy={acc} />
                  <div style={{ textAlign:"center", fontSize:11, color:"rgba(148,163,184,.4)", marginTop:4 }}>
                    Test period: {result?.test_size || 0} days
                  </div>
                </>
              )}
            </div>

            <MetricCard label="MAE" value={loadVal ? "" : result?.metrics?.mae} sub="Mean Absolute Error (units)"
              color="#60a5fa" icon="◈" loading={loadVal} />
            <MetricCard label="RMSE" value={loadVal ? "" : result?.metrics?.rmse} sub="Root Mean Squared Error"
              color="#c4b5fd" icon="◬" loading={loadVal} />
            <MetricCard label="MAPE" value={loadVal ? "" : `${result?.metrics?.mape}%`} sub="Mean Absolute Percentage Error"
              color="#fbbf24" icon="◎" loading={loadVal} />
          </div>

          {/* Info strip */}
          {!loadVal && result && (
            <div style={{
              display:"flex", gap:20, flexWrap:"wrap",
              background:"#ffffff", border:"1px solid #e2e8f0",
              borderRadius:12, padding:"12px 18px", fontSize:12, color:"#64748b",
            }}>
              {[
                { l:"Product",        v: result.product_name },
                { l:"Data Points",    v: `${result.data_points} days` },
                { l:"Training Set",   v: `${result.train_size} days` },
                { l:"Test Set",       v: `${result.test_size} days` },
                { l:"Split Date",     v: result.split_date || "N/A" },
                { l:"Model",          v: result.model_used },
              ].map(s => (
                <div key={s.l}>
                  <div style={{ fontSize:10, textTransform:"uppercase", letterSpacing:".06em", marginBottom:3 }}>{s.l}</div>
                  <div style={{ color:"#1e293b", fontWeight:600 }}>{s.v}</div>
                </div>
              ))}
            </div>
          )}

          {/* Chart section */}
          <div style={{
            background:"#ffffff", border:"1px solid #e2e8f0",
            borderRadius:18, padding:"22px 22px 18px", overflow:"hidden",
          }}>
            {/* Chart tabs */}
            <div style={{ display:"flex", justifyContent:"space-between", alignItems:"center", marginBottom:20, flexWrap:"wrap", gap:10 }}>
              <div>
                <div style={{ fontWeight:700, fontSize:15 }}>
                  {prodName} — Predicted vs Actual
                </div>
                <div style={{ fontSize:11, color:"rgba(148,163,184,.4)", marginTop:3 }}>
                  Test period results · {result?.test_size || "—"} days
                </div>
              </div>
              <div style={{ display:"flex", gap:6 }}>
                {[
                  { v:"chart",        l:"Line Chart" },
                  { v:"residuals",    l:"Residuals" },
                  { v:"distribution", l:"Error Dist" },
                ].map(btn => (
                  <button key={btn.v} onClick={() => setActiveView(btn.v)} style={{
                    padding:"6px 12px", borderRadius:8, fontSize:12, fontWeight:600,
                    cursor:"pointer", border:"1px solid",
                    background: activeView === btn.v ? "rgba(99,102,241,.1)" : "transparent",
                    borderColor: activeView === btn.v ? "#6366f1" : "#e2e8f0",
                    color: activeView === btn.v ? "#6366f1" : "#64748b",
                    transition:"all .15s",
                  }}>{btn.l}</button>
                ))}
              </div>
            </div>

            {loadVal ? (
              <Sk h={280} r={12} />
            ) : chartData.length > 0 ? (
              <>
                {/* Main line chart — test period */}
                {activeView === "chart" && (
                  <ResponsiveContainer width="100%" height={280}>
                    <LineChart data={chartData} margin={{ top:4, right:16, left:0, bottom:4 }}>
                      <CartesianGrid stroke="#f8fafc" />
                      <XAxis dataKey="date" tick={{ fontSize:10, fill:"#4b5563" }} interval="preserveStartEnd" />
                      <YAxis tick={{ fontSize:10, fill:"#4b5563" }} />
                      <Tooltip content={<ChartTip />} />
                      <Legend
                        iconType="circle"
                        formatter={v => <span style={{ color:"rgba(148,163,184,.7)", fontSize:12 }}>{v}</span>}
                      />
                      <Line type="monotone" dataKey="actual"    name="Actual"    stroke="#34d399" strokeWidth={2.5} dot={{ r:3, fill:"#34d399" }} activeDot={{ r:5 }} connectNulls />
                      <Line type="monotone" dataKey="predicted" name="Predicted" stroke="#a78bfa" strokeWidth={2.5} strokeDasharray="6 4" dot={{ r:3, fill:"#a78bfa" }} activeDot={{ r:5 }} connectNulls />
                    </LineChart>
                  </ResponsiveContainer>
                )}

                {/* Residuals bar chart */}
                {activeView === "residuals" && (
                  <>
                    <div style={{ fontSize:12, color:"rgba(148,163,184,.45)", marginBottom:10 }}>
                      Residual = Actual − Predicted · Green = overestimate, Red = underestimate
                    </div>
                    <ResidualsChart actual={result.actuals} predicted={result.predictions} dates={result.dates} />
                  </>
                )}

                {/* Error distribution */}
                {activeView === "distribution" && (
                  <>
                    <div style={{ fontSize:12, color:"rgba(148,163,184,.45)", marginBottom:14 }}>
                      Distribution of absolute prediction errors across test period
                    </div>
                    <ErrorDist actual={result.actuals} predicted={result.predictions} />
                  </>
                )}
              </>
            ) : (
              <div style={{ height:280, display:"flex", flexDirection:"column", alignItems:"center", justifyContent:"center", color:"rgba(148,163,184,.3)" }}>
                <div style={{ fontSize:48, marginBottom:12 }}>◎</div>
                <div style={{ fontSize:14 }}>
                  {result?.error || "Run validation to see data"}
                </div>
              </div>
            )}
          </div>

          {/* Interpretation */}
          {!loadVal && result && acc > 0 && (
            <div style={{
              background:"#f8fafc", border:"1px solid #e2e8f0",
              borderRadius:14, padding:"16px 20px",
            }}>
              <div style={{ fontWeight:700, fontSize:14, marginBottom:12 }}>📊 Interpretation Guide</div>
              <div style={{ display:"grid", gridTemplateColumns:"repeat(auto-fit,minmax(220px,1fr))", gap:12 }}>
                {[
                  { metric:"Accuracy", val:`${acc.toFixed(1)}%`, good:"≥ 85%", status: acc >= 85 ? "good" : acc >= 70 ? "ok" : "poor", interp: acc >= 85 ? "Excellent predictive power" : acc >= 70 ? "Acceptable for planning" : "Needs more training data" },
                  { metric:"MAE",      val:result.metrics.mae,      good:"< 10 units", status: result.metrics.mae < 10 ? "good" : result.metrics.mae < 25 ? "ok" : "poor", interp:`On average, predictions deviate by ${result.metrics.mae} units` },
                  { metric:"MAPE",     val:`${result.metrics.mape}%`, good:"< 15%", status: result.metrics.mape < 15 ? "good" : result.metrics.mape < 30 ? "ok" : "poor", interp: result.metrics.mape < 15 ? "Highly accurate percentage-wise" : "Model error slightly high" },
                ].map(s => {
                  const c = s.status === "good" ? "#34d399" : s.status === "ok" ? "#fbbf24" : "#f87171";
                  return (
                    <div key={s.metric} style={{ background:`${c}08`, border:`1px solid ${c}22`, borderRadius:10, padding:"12px 14px" }}>
                      <div style={{ display:"flex", justifyContent:"space-between", alignItems:"center", marginBottom:4 }}>
                        <span style={{ fontSize:12, fontWeight:700, color:"#64748b" }}>{s.metric}</span>
                        <span style={{ fontSize:14, fontWeight:900, color:c }}>{s.val}</span>
                      </div>
                      <div style={{ fontSize:11, color:"#94a3b8", marginBottom:4 }}>Target: {s.good}</div>
                      <div style={{ fontSize:12, color:c }}>{s.interp}</div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </>
      )}

      {/* Leaderboard */}
      {summary.length > 0 && (
        <div style={{
          background:"#ffffff", border:"1px solid #e2e8f0",
          borderRadius:18, overflow:"hidden",
        }}>
          <div style={{ padding:"18px 22px 14px", borderBottom:"1px solid #f1f5f9", display:"flex", justifyContent:"space-between", alignItems:"center" }}>
            <div>
              <div style={{ fontWeight:700, fontSize:15 }}>Product Accuracy Leaderboard</div>
              <div style={{ fontSize:11, color:"#64748b", marginTop:3 }}>Ranking by prediction confidence</div>
            </div>
            <button onClick={() => setShowAll(v => !v)} style={{ background:"none", border:"none", cursor:"pointer", color:"#6366f1", fontSize:12, fontWeight:600 }}>
              {showAll ? "Show less ↑" : "Show all ↓"}
            </button>
          </div>
          <div style={{ overflowX:"auto" }}>
            <table style={{ width:"100%", borderCollapse:"collapse" }}>
              <thead>
                <tr>
                  {["Rank", "Product", "Accuracy", "MAE", "MAPE", "Action"].map(h => (
                    <th key={h} style={{ padding:"10px 14px", fontSize:11, textTransform:"uppercase", letterSpacing:".06em", color:"#94a3b8", fontWeight:700, borderBottom:"1px solid #f1f5f9", textAlign:"left", whiteSpace:"nowrap" }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {(showAll ? summary : summary.slice(0, 6)).map((row, i) => {
                  const c = row.accuracy >= 80 ? "#34d399" : row.accuracy >= 60 ? "#fbbf24" : "#f87171";
                  const medal = i === 0 ? "🥇" : i === 1 ? "🥈" : i === 2 ? "🥉" : `#${i + 1}`;
                  return (
                    <tr key={row.product_id} style={{ transition:"background .12s" }}
                        onMouseEnter={e => e.currentTarget.style.background="#f8fafc"}
                        onMouseLeave={e => e.currentTarget.style.background="transparent"}>
                      <td style={{ padding:"12px 14px", fontSize:14 }}>{medal}</td>
                      <td style={{ padding:"12px 14px", fontWeight:600, fontSize:13 }}>{row.product_name}</td>
                      <td style={{ padding:"12px 14px" }}>
                        <div style={{ display:"flex", alignItems:"center", gap:8 }}>
                          <span style={{ fontWeight:800, color:c, fontSize:13 }}>{row.accuracy.toFixed(1)}%</span>
                        </div>
                      </td>
                      <td style={{ padding:"12px 14px", fontSize:13, color:"#64748b" }}>{row.mae}</td>
                      <td style={{ padding:"12px 14px", fontSize:13, color:"#64748b" }}>{row.mape}%</td>
                      <td style={{ padding:"12px 14px" }}>
                        <button
                          onClick={() => { setSelProd(String(row.product_id)); setTimeout(runValidation, 100); }}
                          style={{ padding:"5px 12px", borderRadius:7, fontSize:11, fontWeight:700, cursor:"pointer", border:"1px solid #e2e8f0", background:"#ffffff", color:"#6366f1" }}
                        >
                          Validate →
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Empty state */}
      {!result && !loadVal && !err && (
        <div style={{
          background:"#ffffff", border:"1px dashed #cbd5e1",
          borderRadius:18, padding:"48px 24px", textAlign:"center", color:"#94a3b8",
        }}>
          <div style={{ fontSize:52, marginBottom:16 }}>◎</div>
          <div style={{ fontWeight:700, fontSize:17, color:"#1e293b", marginBottom:8 }}>Ready to validate</div>
          <div style={{ fontSize:13, maxWidth:380, margin:"0 auto", lineHeight:1.6 }}>
            Run validation to compare predicted demand against historical sales using our hybrid XGBoost-Prophet engine.
          </div>
          <div style={{ display:"flex", gap:12, justifyContent:"center", marginTop:24, flexWrap:"wrap" }}>
            {["XGBoost-Hybrid", "80/20 Train-Test", "MAE / RMSE / Accuracy", "Stability Guard"].map(t => (
              <span key={t} style={{ padding:"5px 14px", borderRadius:20, background:"#f1f5f9", color:"#64748b", fontSize:12, fontWeight:600 }}>{t}</span>
            ))}
          </div>
        </div>
      )}

    </div>
  );
}

