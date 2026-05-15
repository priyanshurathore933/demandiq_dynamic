// SocialTab.jsx — DemandIQ v5 (Premium Upgrade)
import React, { useState, useEffect, useCallback } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell, Tooltip as RechartsTooltip,
} from 'recharts';
import { RefreshCw, TrendingUp, TrendingDown, Minus,
         ChevronDown, ExternalLink, Newspaper, Brain } from 'lucide-react';

const COLORS = {
  positive: '#22c55e',
  neutral:  '#f59e0b',
  negative: '#ef4444',
  primary:  '#6366f1',
};

const SignalIcon = ({ signal = '' }) => {
  if (signal.includes('Bullish'))  return <TrendingUp  className="text-green-600" size={16} />;
  if (signal.includes('Bearish'))  return <TrendingDown className="text-red-600" size={16} />;
  return <Minus className="text-yellow-600" size={16} />;
};

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div style={{ background: "#ffffff", border: "1px solid #e2e8f0", borderRadius: 10, padding: "10px 14px", fontSize: 12, boxShadow: "0 4px 6px -1px rgba(0,0,0,0.05)" }}>
      <p style={{ color: "#1e293b", fontWeight: 700, marginBottom: 6 }}>{label}</p>
      {payload.map((p) => (
        <div key={p.name} style={{ display:"flex", alignItems:"center", gap:8, color:"#64748b", marginBottom:3 }}>
          <span style={{ width:8, height:8, borderRadius:"50%", background:p.fill, display:"inline-block" }} />
          <span>{p.name}:</span>
          <span style={{ fontWeight: 700, color:"#1e293b" }}>{p.value}%</span>
        </div>
      ))}
    </div>
  );
};

const PostCard = ({ post }) => (
  <div className="gc" style={{ padding: "14px", marginBottom: "8px", transition: "all 0.2s" }}>
    <div style={{ display: "flex", justifyContent: "space-between", gap: 10, marginBottom: 8 }}>
      <p style={{ fontSize: 13, fontWeight: 500, color: "#1e293b", lineHeight: 1.4 }}>{post.content}</p>
      <span className={post.sentiment === 'positive' ? 'badge bgg' : post.sentiment === 'negative' ? 'badge bgr' : 'badge bgy'} style={{ flexShrink: 0 }}>
        {post.sentiment}
      </span>
    </div>
    <div style={{ display: "flex", flexWrap: "wrap", gap: 10, fontSize: 11, color: "#64748b" }}>
      <span>🗞 {post.source || 'Unknown'}</span>
      <span>👤 {post.author || '—'}</span>
      {post.date && <span>🕐 {post.date}</span>}
      {post.url && (
        <a href={post.url} target="_blank" rel="noopener noreferrer" style={{ color: "#2563eb", display: "flex", alignItems: "center", gap: 4, textDecoration: "none" }}>
          Read <ExternalLink size={10} />
        </a>
      )}
    </div>
  </div>
);

const MetricCard = ({ label, value, color }) => (
  <div className="gc" style={{ padding: "16px", textAlign: "center", border: `1px solid ${color}33`, background: `${color}08` }}>
    <p style={{ fontSize: 11, color: "#64748b", textTransform: "uppercase", letterSpacing: ".05em", marginBottom: 6 }}>{label}</p>
    <p style={{ fontSize: 24, fontWeight: 900, color }}>{value}</p>
  </div>
);

const SocialTab = ({ api }) => {
  const [allProducts, setAllProducts]       = useState([]);
  const [selectedProduct, setSelectedProduct] = useState(null);
  const [selectedData, setSelectedData]     = useState(null);
  const [loading, setLoading]               = useState(false);
  const [aiLoading, setAiLoading]           = useState(false);
  const [aiResult, setAiResult]             = useState('');
  const [error, setError]                   = useState('');
  const [showPosts, setShowPosts]           = useState(true);
  const [collectLoading, setCollectLoading] = useState(false);
  const [dropdownOpen, setDropdownOpen]     = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const data = await api.getProductSentiment();
      setAllProducts(Array.isArray(data) ? data : []);
    } catch (e) { setError('Failed to load sentiment data: ' + e.message); } 
    finally { setLoading(false); }
  }, [api]);

  const loadProduct = useCallback(async (product) => {
    setLoading(true); setError(''); setAiResult('');
    try {
      const data = await api.getProductSentiment(product);
      const found = Array.isArray(data) ? data.find(d => d.product === product) : null;
      setSelectedData(found || null);
    } catch (e) { setError('Failed to load product data: ' + e.message); } 
    finally { setLoading(false); }
  }, [api]);

  useEffect(() => { loadAll(); }, [loadAll]);

  useEffect(() => {
    if (selectedProduct) loadProduct(selectedProduct);
    else setSelectedData(null);
  }, [selectedProduct, loadProduct]);

  const handleCollect = async () => {
    setCollectLoading(true);
    try { await api.triggerNewsCollection(); await loadAll(); } 
    catch (e) { setError('Collection failed: ' + e.message); } 
    finally { setCollectLoading(false); }
  };

  const handleAiAnalyze = async () => {
    const topic = selectedProduct || 'tech gadgets';
    setAiLoading(true); setAiResult('');
    try {
      const result = await api.aiAnalyzeTopic(topic, 7);
      setAiResult(result.ai_analysis || 'No response');
    } catch (e) { setAiResult('AI error: ' + e.message); } 
    finally { setAiLoading(false); }
  };

  const chartData = allProducts.slice(0, 8).map(p => ({
    name: p.product.length > 14 ? p.product.slice(0, 13) + '…' : p.product,
    fullName: p.product,
    Positive: p.positive,
    Neutral:  p.neutral,
    Negative: p.negative,
  }));

  const active = selectedData || (selectedProduct ? allProducts.find(p => p.product === selectedProduct) : null);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <div style={{ fontWeight: 900, fontSize: 22, color: "#1e293b" }}>◉ Sentiment Analysis</div>
          <p style={{ fontSize: 12, color: "#64748b", marginTop: 4 }}>Powered by NewsAPI + OpenRouter AI</p>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <button className="btn bgh" onClick={loadAll} disabled={loading}>
            <RefreshCw size={14} className={loading && "spin"} /> Refresh
          </button>
          <button className="btn bg2" onClick={handleCollect} disabled={collectLoading}>
            <Newspaper size={14} className={collectLoading && "spin"} /> Collect News
          </button>
          <button className="btn bv" onClick={handleAiAnalyze} disabled={aiLoading}>
            <Brain size={14} className={aiLoading && "spin"} /> AI Analysis
          </button>
        </div>
      </div>

      {error && (
        <div style={{ background: "#fef2f2", border: "1px solid #fee2e2", borderRadius: 12, padding: "12px 16px", color: "#ef4444", fontSize: 13, display:"flex", alignItems:"center", gap: 8 }}>
          ⚠ {error}
        </div>
      )}

      {/* Custom Styled Dropdown */}
      <div className="gc" style={{ padding: "20px", overflow: "visible", position: 'relative', zIndex: 100 }}>
        <p style={{ fontSize: 13, fontWeight: 700, color: "#64748b", textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 12 }}>Filter by Product</p>
        <div style={{ position: "relative", width: "100%", maxWidth: 350 }}>
          <button 
            onClick={() => setDropdownOpen(!dropdownOpen)} 
            className="inp" 
            style={{ display: "flex", justifyContent: "space-between", alignItems: "center", cursor: "pointer", background: "#ffffff", border: "1px solid #e2e8f0", borderRadius: 10, padding: '10px 16px' }}
          >
            <span style={{ fontWeight: 600, color: '#0f172a' }}>{selectedProduct || "All Products"}</span>
            <ChevronDown size={16} color="#64748b" style={{ transform: dropdownOpen ? 'rotate(180deg)' : 'rotate(0)', transition: 'transform 0.2s' }} />
          </button>
          
          {dropdownOpen && (
            <div className="gc au" style={{ 
              position: "absolute", top: "100%", left: 0, right: 0, marginTop: 8, zIndex: 9999, 
              maxHeight: 250, overflowY: "auto", padding: 8, background: "#fff", 
              boxShadow: '0 10px 25px -5px rgba(0,0,0,0.1), 0 8px 10px -6px rgba(0,0,0,0.1)',
              border: '1px solid #e2e8f0'
            }}>
              <div 
                className="nav-l" 
                style={{ marginBottom: 4, borderRadius: 8 }} 
                onClick={() => { setSelectedProduct(null); setDropdownOpen(false); }}
              >
                All Products
              </div>
              {allProducts.map(p => (
                <div 
                  key={p.product} 
                  className={`nav-l ${selectedProduct === p.product ? "active" : ""}`}
                  style={{ marginBottom: 4, borderRadius: 8 }}
                  onClick={() => { setSelectedProduct(p.product); setDropdownOpen(false); }}
                >
                  <span style={{ fontWeight: 500 }}>{p.product}</span> 
                  <span style={{ color: "#94a3b8", marginLeft: "auto", fontSize: 11 }}>({p.total})</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Results & Analysis — Interaction disabled when dropdown open */}
      <div style={{ 
        pointerEvents: dropdownOpen ? 'none' : 'auto', 
        opacity: dropdownOpen ? 0.6 : 1, 
        transition: 'all 0.2s ease',
        display: 'contents'
      }}>
        {/* Summary Cards */}
        {active && (
          <div className="gc au" style={{ padding: 22, position: "relative", zIndex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 20 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <h3 style={{ fontSize: 20, fontWeight: 800, color: "#1e293b" }}>{active.product}</h3>
              <SignalIcon signal={active.signal || ''} />
              <span className="badge bgh">{active.signal}</span>
            </div>
            <span style={{ fontSize: 12, padding: "4px 10px", background: "#f1f5f9", borderRadius: 20, color: "#1e293b", border: "1px solid #cbd5e1" }}>{active.total} articles</span>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 14, marginBottom: 20 }}>
            <MetricCard label="Positive" value={`${active.positive}%`} color={COLORS.positive} />
            <MetricCard label="Neutral"  value={`${active.neutral}%`}  color={COLORS.neutral}  />
            <MetricCard label="Negative" value={`${active.negative}%`} color={COLORS.negative} />
          </div>

          <div style={{ display: "flex", height: 8, borderRadius: 4, overflow: "visible", marginBottom: 24, background: "#f1f5f9" }}>
            <div style={{ width: `${active.positive}%`, background: COLORS.positive, transition: "width 1s" }} />
            <div style={{ width: `${active.neutral}%`,  background: COLORS.neutral, transition: "width 1s" }}  />
            <div style={{ width: `${active.negative}%`, background: COLORS.negative, transition: "width 1s" }} />
          </div>

          {active.posts?.length > 0 && (
            <div>
              <button 
                onClick={() => setShowPosts(v => !v)}
                style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13, fontWeight: 700, color: "#1e293b", marginBottom: 12, background: "none", border: "none", cursor: "pointer" }}
              >
                <ChevronDown size={16} style={{ transition: "transform .2s", transform: showPosts ? "rotate(0)" : "rotate(-90deg)" }} />
                Related Articles ({active.posts.length})
              </button>
              {showPosts && (
                <div style={{ maxHeight: 320, overflowY: "auto", zIndex: 9999, paddingRight: 4 }}>
                  {active.posts.map((post, i) => <PostCard key={i} post={post} />)}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* AI Result */}
      {(aiResult || aiLoading) && (
        <div className="gc au" style={{ padding: 22, border: "1px solid #e2e8f0", zIndex: 1, position: "relative" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 16 }}>
            <Brain size={18} color="#6366f1" className={aiLoading ? "spin" : ""} />
            <h3 style={{ fontSize: 16, fontWeight: 800, color: "#1e293b" }}>AI Analysis ({selectedProduct || "Market"})</h3>
          </div>
          <div style={{ background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: 12, padding: 16, fontSize: 13, color: "#475569", lineHeight: 1.6, whiteSpace: "pre-wrap", maxHeight: 300, overflowY: "auto", zIndex: 1 }}>
            {aiLoading ? <span style={{ fontStyle: "italic", color: "#94a3b8" }}>Generating deep analysis...</span> : aiResult}
          </div>
        </div>
      )}

      {/* Stacked Bar Chart */}
      <div className="gc au" style={{ padding: 22, position: "relative", zIndex: 1 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
          <h3 style={{ fontSize: 16, fontWeight: 800, color: "#1e293b" }}>Sentiment by Product</h3>
          <div style={{ display: "flex", gap: 14 }}>
            {['Positive', 'Neutral', 'Negative'].map(k => (
              <div key={k} style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 11, color: "#64748b" }}>
                <div style={{ width: 10, height: 10, borderRadius: 3, background: COLORS[k.toLowerCase()] }} /> {k}
              </div>
            ))}
          </div>
        </div>
        
        {loading ? (
          <div style={{ height: 280, display: "flex", alignItems: "center", justifyContent: "center" }}><RefreshCw className="spin" size={24} color="#cbd5e1" /></div>
        ) : chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
              <CartesianGrid strokeDasharray="4 4" stroke="#f1f5f9" vertical={false} />
              <XAxis dataKey="name" tick={{ fontSize: 10, fill: "#64748b" }} angle={-25} textAnchor="end" interval={0} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 10, fill: "#64748b" }} tickFormatter={v => `${v}%`} axisLine={false} tickLine={false} />
              <RechartsTooltip content={<CustomTooltip />} cursor={{ fill: "#f8fafc" }} />
              <Bar dataKey="Positive" stackId="a" fill={COLORS.positive} radius={[0,0,0,0]} barSize={34} animationDuration={1200} />
              <Bar dataKey="Neutral"  stackId="a" fill={COLORS.neutral}  radius={[0,0,0,0]} barSize={34} animationDuration={1200} />
              <Bar dataKey="Negative" stackId="a" fill={COLORS.negative} radius={[6,6,0,0]} barSize={34} animationDuration={1200} />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div style={{ height: 280, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 12 }}>
            <Newspaper size={32} color="#cbd5e1" />
            <p style={{ fontSize: 13, color: "#94a3b8" }}>No sentiment data available</p>
          </div>
        )}
      </div>
      </div>
    </div>
  );
};

export default SocialTab;
