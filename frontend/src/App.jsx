import React, { useState, useEffect, useCallback, useRef, lazy, Suspense } from "react";
import { api } from "./api";

import ValidationTab from "./ValidationTab.jsx";

const inr = n => "₹" + Number(n || 0).toLocaleString("en-IN");

const getColorFromText = (text = "") => {
  const palette = [
    "#6366f1", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444", 
    "#8b5cf6", "#ec4899", "#06b6d4"
  ];
  let hash = 0;
  for (let i = 0; i < text.length; i++) {
    hash = text.charCodeAt(i) + ((hash << 5) - hash);
  }
  return palette[Math.abs(hash) % palette.length];
};

const getAISuggestion = (item) => {
  const ratio = item.quantity / Math.max(item.max_threshold || 1000, 1);
  if (ratio < 0.15) return { signal: "buy", label: "BUY MORE", color: "#22c55e", bg: "rgba(34,197,94,.12)", suggested: Math.round((item.max_threshold || 200) * 0.6), reason: "Stock critically low + rising demand signal" };
  if (ratio < 0.4)  return { signal: "buy", label: "BUY MORE", color: "#22c55e", bg: "rgba(34,197,94,.12)", suggested: Math.round((item.max_threshold || 200) * 0.3), reason: "Below optimal level, steady demand detected" };
  if (ratio > 0.85) return { signal: "reduce", label: "REDUCE STOCK", color: "#ef4444", bg: "rgba(239,68,68,.12)", suggested: -Math.round(item.quantity * 0.2), reason: "Overstock detected, movement is slow" };
  return { signal: "hold", label: "HOLD", color: "#f59e0b", bg: "rgba(245,158,11,.12)", suggested: 0, reason: "Demand stable, inventory at optimal level" };
};

const simulateDemand = (baseQty, scenario) => {
  let delta = 0;
  if (scenario.type === "price") delta = scenario.value * 1.8;
  if (scenario.type === "sentiment") delta = scenario.value * 25;
  if (scenario.type === "season") delta = scenario.value * 15;
  return { change: Math.round(delta * 10) / 10, newDemand: Math.max(0, Math.round(baseQty * (1 + delta / 100))) };
};

const Skel = ({ h = 18, w = "100%", r = 8 }) => (
  <div style={{ height: h, width: w, borderRadius: r, background: "#6366f1", backgroundSize: "200%", animation: "shimmer 1.4s infinite" }} />
);

const CSS = `
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:ital,wght@0,400;0,500;0,600;0,700;0,800&display=swap');
*{box-sizing:border-box;margin:0;padding:0}
body{
  background: #f8fafc;
  color: #1e293b;font-family:'Plus Jakarta Sans',sans-serif;
  min-height: 100vh;
}
::-webkit-scrollbar{width:5px;height:5px}::-webkit-scrollbar-thumb{background:#cbd5e1;border-radius:6px; transition: background .3s}
::-webkit-scrollbar-thumb:hover{background:#94a3b8;}
@keyframes shimmer{0%{background-position:-200% 0}100%{background-position:200% 0}}
@keyframes fadeUp{from{opacity:0;transform:translateY(24px) scale(0.98)}to{opacity:1;transform:translateY(0) scale(1)}}
@keyframes pop{0%{transform:scale(.92);opacity:0}100%{transform:scale(1);opacity:1}}
@keyframes spin{to{transform:rotate(360deg)}}

.au{animation:fadeUp .6s cubic-bezier(0.16, 1, 0.3, 1) both}
.ap{animation:pop .4s cubic-bezier(0.16, 1, 0.3, 1) both}
.d1{animation-delay:.05s}.d2{animation-delay:.1s}.d3{animation-delay:.15s}.d4{animation-delay:.2s}.d5{animation-delay:.25s}
.spin{animation:spin .8s linear infinite}

/* Clean SaaS UI */
.gc {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  box-shadow: 0 4px 10px rgba(0,0,0,0.08);
  transition: all 0.3s cubic-bezier(0.2, 0.8, 0.2, 1);
  position: relative;
  overflow: visible;
  border-top: 3.5px solid #6366f1; /* Consistent Indigo accent */
}
.gc:hover {
  border-color: #cbd5e1;
  transform: translateY(-2px);
  box-shadow: 0 12px 20px rgba(0, 0, 0, 0.08);
}

.hov-lift:hover{transform:translateY(-4px)!important;box-shadow:0 16px 20px rgba(0,0,0,.08)!important; border-color: #cbd5e1!important}

/* Navigation Links */
.nav-l{position:relative;display:flex;align-items:center;gap:12px;padding:12px 16px;border-radius:12px;cursor:pointer;color:#64748b;font-size:14px;font-weight:600;transition:all .3s cubic-bezier(0.16,1,0.3,1);border:1px solid transparent;margin-bottom:6px;user-select:none;transform-origin:left}
.nav-l:hover{background:#f1f5f9;color:#1e293b;transform:scale(1.02)}
.nav-l.active{background:#f8fafc;color:#6366f1;border-left:3px solid #6366f1; border-top-left-radius:0; border-bottom-left-radius:0; padding-left:14px;}

/* Custom Buttons */
.btn{background:#6366f1;color:#fff;display:inline-flex;align-items:center;gap:8px;padding:10px 18px;border-radius:12px;font-size:14px;font-weight:700;cursor:pointer;border:none;transition:all .2s;font-family:'Plus Jakarta Sans',sans-serif;position:relative;overflow:hidden}
.btn:active{transform:scale(.95)}.btn:disabled{opacity:.4;cursor:not-allowed;filter:grayscale(1)}

.bv{background:#6366f1;color:#fff;box-shadow:0 4px 12px rgba(99,102,241,.3)}
.bv:hover{box-shadow:0 6px 16px rgba(99,102,241,.4);transform:translateY(-1px)}

.bg2{background:#22c55e;color:#fff;box-shadow:0 4px 12px rgba(34,197,94,.3)}
.bg2:hover{box-shadow:0 6px 16px rgba(34,197,94,.4);transform:translateY(-1px)}

.bgh{background:#ffffff;color:#64748b;border:1px solid #cbd5e1}
.bgh:hover{background:#f1f5f9;color:#1e293b;border-color:#94a3b8}
.bsm{padding:8px 14px;font-size:13px;border-radius:10px}

/* Advanced Inputs */
.inp{background:#ffffff;border:1px solid #cbd5e1;border-radius:12px;padding:12px 16px;color:#1e293b;font-size:14px;font-family:'Plus Jakarta Sans',sans-serif;width:100%;outline:none;transition:all .3s ease;box-shadow:inset 0 1px 2px rgba(0,0,0,0.02)}
.inp:focus{border-color:#6366f1;box-shadow:0 0 0 4px rgba(99,102,241,.1)}
.inp::placeholder{color:#94a3b8}

/* Futuristic Tables */
.t{width:100%;border-collapse:separate;border-spacing:0 8px}
.t th{padding:14px 18px;font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:#64748b;font-weight:800;border-bottom:1px solid #e2e8f0;text-align:left;white-space:nowrap}
.t td{padding:16px 18px;font-size:14px;background:#ffffff;margin-bottom:8px;border:1px solid #e2e8f0;border-width:1px 0 1px 0; color:#1e293b}
.t td:first-child{border-top-left-radius:12px;border-bottom-left-radius:12px;border-left:1px solid #e2e8f0}
.t td:last-child{border-top-right-radius:12px;border-bottom-right-radius:12px;border-right:1px solid #e2e8f0}

/* Neon Badges */
.badge{display:inline-flex;align-items:center;padding:5px 12px;border-radius:24px;font-size:12px;font-weight:800;letter-spacing:.04em;border:1px solid transparent}
.bgg{background:#dcfce7;border-color:#bbf7d0;color:#16a34a;padding:4px 10px;font-size:10px}
.bgr{background:#fee2e2;border-color:#fecaca;color:#b91c1c;padding:4px 10px;font-size:10px}
.bgy{background:#fef3c7;border-color:#fde68a;color:#d97706;padding:4px 10px;font-size:10px}
.bgp{background:#f3e8ff;border-color:#e9d5ff;color:#9333ea}

.gt{background:#6366f1;-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}

/* Glowing Indicator Cards */
.sc::before{content:'';position:absolute;top:0;left:0;right:0;height:3px;border-radius:0}
.sc-p::before{background:#6366f1}
.sc-g::before{background:#22c55e}
.sc-b::before{background:#0ea5e9}
.sc-o::before{background:#f59e0b}

.sig-b{background:#dcfce7;border:1px solid #bbf7d0;color:#16a34a;padding:4px 10px;border-radius:24px;font-size:12px;font-weight:800;letter-spacing:.05em;white-space:nowrap}
.sig-h{background:#fef3c7;border:1px solid #fde68a;color:#d97706;padding:4px 10px;border-radius:24px;font-size:12px;font-weight:800;letter-spacing:.05em;white-space:nowrap}
.sig-r{background:#fee2e2;border:1px solid #fecaca;color:#dc2626;padding:4px 10px;border-radius:24px;font-size:12px;font-weight:800;letter-spacing:.05em;white-space:nowrap}

/* Sleek Ranges */
.range{-webkit-appearance:none;width:100%;height:6px;border-radius:6px;background:#e2e8f0;outline:none;cursor:pointer}
.range::-webkit-slider-thumb{-webkit-appearance:none;width:22px;height:22px;border-radius:50%;background:#6366f1;box-shadow:0 0 10px rgba(99,102,241,.4);border:2px solid #fff;cursor:pointer;transition:transform 0.1s}
.range::-webkit-slider-thumb:hover{transform:scale(1.15)}

.toast{position:fixed;bottom:24px;right:24px;z-index:9999;padding:16px 20px;border-radius:16px;font-size:14px;font-weight:700;display:flex;align-items:center;gap:12px;background:#ffffff;animation:fadeUp .4s cubic-bezier(0.16,1,0.3,1) both;max-width:340px;box-shadow:0 10px 25px rgba(0,0,0,0.1); border:1px solid #e2e8f0; color:#1e293b}
.tok{border-left:4px solid #22c55e}
.terr{border-left:4px solid #ef4444}

.recharts-cartesian-grid line{stroke:#f1f5f9!important}

select.inp {
  position: relative;
  z-index: 9999;
}
`;
if (!document.getElementById("diq-s")) { const s=document.createElement("style"); s.id="diq-s"; s.textContent=CSS; document.head.appendChild(s); }

const SocialTab = lazy(() => import("./SocialTab.jsx"));
const SparklineChartCard = lazy(() => import("./Charts.jsx").then(m => ({ default: m.SparklineChartCard })));
const ForecastMiniChart = lazy(() => import("./Charts.jsx").then(m => ({ default: m.ForecastMiniChart })));
const ForecastLargeChart = lazy(() => import("./Charts.jsx").then(m => ({ default: m.ForecastLargeChart })));
const ScenarioComparisonChart = lazy(() => import("./Charts.jsx").then(m => ({ default: m.ScenarioComparisonChart })));

const ChartFallback = ({ h = 200 }) => (
  <div style={{ height: h, display: "flex", alignItems: "center", justifyContent: "center" }}>
    <Skel h={h} />
  </div>
);

const TABS = [
  { id: "dashboard", icon: "⬡", label: "Dashboard" },
  { id: "inventory",  icon: "◈", label: "Inventory" },
  { id: "sales",      icon: "⊕", label: "Point of Sale" },
  { id: "history",    icon: "◷", label: "History" },
  { id: "forecast",   icon: "◬", label: "Forecasting" },
  { id: "ai",         icon: "✦", label: "AI Suggestions", badge: "NEW" },
  { id: "simulate",   icon: "⟡", label: "Demand Sim", badge: "NEW" },
  { id: "sentiment",  icon: "◉", label: "Sentiment" },
  { id: "validation", icon: "◎", label: "Validation", badge: "NEW" },
];

const DEMO_ITEMS = [
  { id:1, product_name:"Wireless Earbuds", price:2499, quantity:12, max_threshold:200, status:"low", category:"Audio" },
  { id:2, product_name:"Smart Watch",       price:8999, quantity:95, max_threshold:200, status:"optimal", category:"Wearables" },
  { id:3, product_name:"Laptop 14 inch",    price:54999, quantity:180, max_threshold:200, status:"overstock", category:"Computers" },
  { id:4, product_name:"Power Bank 20000",  price:1299, quantity:5, max_threshold:200, status:"low", category:"Accessories" },
  { id:5, product_name:"Gaming Keyboard",   price:3499, quantity:67, max_threshold:150, status:"optimal", category:"Gaming" },
  { id:6, product_name:"Headphones Pro",    price:4999, quantity:8, max_threshold:200, status:"low", category:"Audio" },
  { id:7, product_name:"Bluetooth Speaker", price:1799, quantity:110, max_threshold:200, status:"overstock", category:"Audio" },
  { id:8, product_name:"Phone Case",        price:299, quantity:45, max_threshold:500, status:"optimal", category:"Accessories" },
];

export default function App() {
  const [tab, setTab]         = useState("dashboard");
  const [loading, setLoading] = useState(false);
  const [toast, setToast]     = useState(null);
  const [skelL, setSkelL]     = useState(true);
  const [stats, setStats]     = useState({});
  const [invItems, setInvItems] = useState([]);
  const [invStats, setInvStats] = useState({});
  const [salesHist, setSalesHist] = useState([]);
  const [salesStats, setSalesStats] = useState({});
  const [forecast, setForecast] = useState([]);
  const [alerts, setAlerts]     = useState([]);
  const [customers, setCustomers] = useState([]);
  const [trending, setTrending] = useState([]);
  const [cart, setCart]         = useState([]);
  const [editId, setEditId]     = useState(null);
  const [editVals, setEditVals] = useState({});
  const [search, setSearch]     = useState("");
  const [fStatus, setFStatus]   = useState("");
  const [showAdd, setShowAdd]   = useState(false);
  const [showUp, setShowUp]     = useState(false);
  const [showAddC, setShowAddC] = useState(false);
  const [payM, setPayM]         = useState("cash");
  const [custSel, setCustSel]   = useState("");
  const [simSc, setSimSc]       = useState({ type: "price", value: 10 });
  const [simProd, setSimProd]   = useState(null);
  const emptyI = { product_name:"",quantity:"",price:"",cost:"",min_threshold:"10",max_threshold:"1000",category:"",supplier:"",description:"" };
  const [newItem, setNewItem]   = useState(emptyI);
  const [newCust, setNewCust]   = useState({ name:"",email:"",phone:"",address:"" });
  const slRef = useRef(null);

  const notify = (type, text) => { setToast({ type, text }); setTimeout(() => setToast(null), 4000); };

  const loadDash = useCallback(async () => {
    setSkelL(true);
    try {
      const [s, iS, sS, fc, al, tr, h] = await Promise.all([
        api.getDashboardStats().catch(() => ({})),
        api.getInventoryStats().catch(() => ({})),
        api.getSalesStats().catch(() => ({})),
        api.getForecastData({ days: 30 }).catch(() => []),
        api.getInventoryAlerts().catch(() => []),
        api.getTrendingProducts().catch(() => []),
        api.getSalesHistory(6).catch(() => []),
      ]);
      const inv = await api.getInventoryItems({}).catch(() => ({}));
      setStats(s); setInvStats(iS); setSalesStats(sS);
      setForecast(Array.isArray(fc) ? fc : []);
      setAlerts(Array.isArray(al) ? al : []);
      setTrending(Array.isArray(tr) ? tr : []);
      setSalesHist(Array.isArray(h) ? h : []);
      const items = inv.items || (Array.isArray(inv) ? inv : []);
      setInvItems(items);
    } catch (e) { setInvItems([]); }
    finally { setSkelL(false); }
  }, []);

  const loadInv = useCallback(async () => {
    setLoading(true);
    try {
      const [inv, al, iS] = await Promise.all([
        api.getInventoryItems({ search, status: fStatus }),
        api.getInventoryAlerts(),
        api.getInventoryStats(),
      ]);
      const items = inv.items || (Array.isArray(inv) ? inv : []);
      setInvItems(items);
      setAlerts(Array.isArray(al) ? al : []);
      setInvStats(iS || {});
    } catch (e) { setInvItems([]); }
    finally { setLoading(false); }
  }, [search, fStatus]);

  const loadSales = useCallback(async () => {
    setLoading(true);
    try {
      const [sS, cl, inv] = await Promise.all([api.getSalesStats(), api.getCustomers(), api.getInventoryItems({})]);
      setSalesStats(sS || {}); setCustomers(Array.isArray(cl) ? cl : []);
      const items = inv.items || (Array.isArray(inv) ? inv : []);
      setInvItems(items);
    } catch (e) { setInvItems([]); }
    finally { setLoading(false); }
  }, []);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    try { const h = await api.getSalesHistory(200); setSalesHist(Array.isArray(h) ? h : []); }
    finally { setLoading(false); }
  }, []);

  const loadForecast = useCallback(async () => {
    setLoading(true);
    try { const fc = await api.getForecastData({ days: 60 }); setForecast(Array.isArray(fc) ? fc : []); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { loadDash(); }, []);
  useEffect(() => {
    if (tab === "inventory") loadInv();
    else if (tab === "sales") loadSales();
    else if (tab === "history") loadHistory();
    else if (tab === "forecast") loadForecast();
    else if (tab === "ai" || tab === "simulate") loadInv();
  }, [tab]);

  const doAdd = async () => {
    if (!newItem.product_name || !newItem.price) return notify("err", "Name & price required");
    setLoading(true);
    try {
      await api.addInventoryItem({ ...newItem, price: +newItem.price, quantity: +newItem.quantity || 0 });
      notify("ok", "Item added! ✓"); setShowAdd(false); setNewItem(emptyI); loadInv();
    } catch (e) { notify("err", e.message); } finally { setLoading(false); }
  };
  const doUpdate = async (id) => {
    try { await api.updateInventoryItem(id, { quantity: +editVals.quantity, price: +editVals.price }); notify("ok", "Updated!"); setEditId(null); loadInv(); }
    catch (e) { notify("err", e.message); }
  };
  const doDel = async (id) => {
    if (!window.confirm("Delete?")) return;
    try { await api.deleteInventoryItem(id); notify("ok", "Deleted"); loadInv(); }
    catch (e) { notify("err", e.message); }
  };
  const doUpload = async (file) => {
    setLoading(true);
    try { const r = await api.uploadSalesFile(file); notify("ok", `Uploaded ${r.rows_inserted || 0} rows!`); setShowUp(false); loadDash(); }
    catch (e) { notify("err", "Upload failed: " + e.message); } finally { setLoading(false); }
  };
  const addCart = (item) => {
    setCart(p => { const ex = p.find(i => i.inventory_id === item.id); return ex ? p.map(i => i.inventory_id === item.id ? { ...i, quantity: i.quantity + 1 } : i) : [...p, { inventory_id: item.id, product_name: item.product_name, unit_price: item.price, quantity: 1 }]; });
    notify("ok", item.product_name + " added");
  };
  const completeSale = async () => {
    if (!cart.length) return notify("err", "Cart empty");
    setLoading(true);
    try { await api.createSale({ customer_id: custSel || null, payment_method: payM, items: cart, tax: 0, discount: 0 }); notify("ok", "Sale complete! 🎉"); setCart([]); loadSales(); }
    catch (e) { notify("err", e.message); } finally { setLoading(false); }
  };
  const genFC = async () => {
    setLoading(true);
    try { await api.generateForecast({ days: 30 }); notify("ok", "Forecast generated!"); loadForecast(); }
    catch (e) { notify("err", e.message); } finally { setLoading(false); }
  };

  const cartTotal = cart.reduce((s, i) => s + i.unit_price * i.quantity, 0);
  const items = invItems;

  const LI = ({ label, ...p }) => (
    <div>
      <div style={{ fontSize: 11, color: "#64748b", marginBottom: 5 }}>{label}</div>
      <input className="inp" {...p} />
    </div>
  );

  // ── Section: Dashboard ────────────────────────────────────────────────
  const renderDashboard = () => {
    const isEmpty = stats?.message || items.length === 0;

    return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {isEmpty && !skelL && (
        <div className="gc au" style={{ padding: 40, textAlign: "center", background: "#fef2f2", borderColor: "#fecaca" }}>
          <div style={{ fontSize: 32, marginBottom: 12 }}>📊</div>
          <div style={{ fontSize: 18, fontWeight: 800, color: "#991b1b", marginBottom: 8 }}>No data available</div>
          <div style={{ fontSize: 14, color: "#b91c1c", marginBottom: 20 }}>Upload a CSV to start analyzing your business revenue and inventory.</div>
          <button className="btn bg2" onClick={() => setShowUp(true)}>Upload CSV Data</button>
        </div>
      )}

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(185px,1fr))", gap: 14 }}>
        {skelL ? [0,1,2,3].map(i => <div key={i} className="gc" style={{ padding: 22, position: "relative" }}><Skel h={11} w="55%" /><div style={{height:10}}/><Skel h={26} w="40%" /><div style={{height:8}}/><Skel h={11} w="45%" /></div>) :
          [
            { l:"Today's Revenue", v:inr(salesStats.today_sales||stats.today_sales||0), s:isEmpty?"Wait...":"+5.2%", cls:"sc-p", c:"#6366f1" },
            { l:"Inventory Value",  v:inr(invStats.total_value||0), s:isEmpty?"Wait...":"live", cls:"sc-g", c:"#22c55e" },
            { l:"Total Products",   v:(invStats.total_items||0).toString(), s:`${invStats.low_stock_count||0} low stock`, cls:"sc-b", c:"#0ea5e9" },
            { l:"Active Alerts",    v:(alerts.length||0).toString(), s:"check now", cls:"sc-o", c:"#f59e0b" },
          ].map((s,i) => (
            <div key={s.l} className={`gc sc ${s.cls} au d${i+1}`} style={{ padding: 22, position: "relative", overflow: "visible" }}>
              <div style={{ fontSize: 11, color: "#64748b", textTransform: "uppercase", letterSpacing: ".07em", marginBottom: 10 }}>{s.l}</div>
              <div style={{ fontSize: 26, fontWeight: 900, color: s.c }}>{s.v}</div>
              <div style={{ fontSize: 12, color: "#94a3b8", marginTop: 6 }}>{s.s}</div>
              <div style={{ position:"absolute", right:-18, bottom:-18, width:72, height:72, borderRadius:"50%", background:s.c, opacity:.06 }} />
            </div>
          ))
        }
      </div>

      {/* Product Spotlight */}
      <div className="gc au d2" style={{ padding: 22 }}>
        <div style={{ display:"flex", alignItems:"center", justifyContent:"space-between", marginBottom: 16 }}>
          <div>
            <div style={{ fontWeight: 800, fontSize: 15 }}>✦ Product Demand Spotlight</div>
            <div style={{ fontSize: 11, color: "#94a3b8", marginTop: 3 }}>Click any card to simulate demand</div>
          </div>
          <div style={{ display:"flex", gap:8 }}>
            <button className="btn bgh bsm" onClick={() => slRef.current?.scrollBy({ left:-240, behavior:"smooth" })}>←</button>
            <button className="btn bgh bsm" onClick={() => slRef.current?.scrollBy({ left: 240, behavior:"smooth" })}>→</button>
          </div>
        </div>
        <div ref={slRef} style={{ display:"flex", gap:14, overflowX:"auto", paddingBottom:6, scrollSnapType:"x mandatory" }}>
          {(skelL ? Array(5).fill({_skel:true}) : items).map((item, idx) => {
            const sug = item._skel ? null : getAISuggestion(item);
            const dp = item._skel ? 50 : Math.min(100, Math.round((item.quantity / Math.max(item.max_threshold||200,1)) * 100));
            const spark = Array.from({length:7},(_,i)=>({ v: Math.max(8, 45+(idx+1)*8+Math.sin(i+idx)*18) }));
            return (
              <div key={item.id||idx} style={{ flexShrink:0, width:210, scrollSnapAlign:"start" }}>
                <div className="gc hov-lift" style={{ overflow:"hidden", cursor:"pointer" }}
                     onClick={() => { if (!item._skel) { setSimProd(item); setTab("simulate"); } }}>
                  {item._skel ? <Skel h={100} r={0} /> : (
                    <div style={{ position:"relative", height:110, overflow:"visible", display: "flex", flexDirection: "column", justifyContent: "center", padding: "16px 16px 12px" }}>
                      <div style={{ height: 45, borderBottom: "1px solid #f1f5f9", marginBottom: 10 }}>
                         <Suspense fallback={<ChartFallback h={45} />}>
                           <SparklineChartCard data={spark} />
                         </Suspense>
                      </div>
                      
                      <div style={{ position:"absolute", top:12, right:12, display:"flex", flexDirection:"column", alignItems:"flex-end", gap:6 }}>
                        <span className={item.status==="low"?"badge bgr":item.status==="overstock"?"badge bgy":"badge bgg"} style={{ fontSize:9, textTransform:"uppercase", fontWeight: 900, letterSpacing: '0.05em' }}>
                          {item.status||"optimal"}
                        </span>
                        <span className={sug?.signal==="buy"?"sig-b":sug?.signal==="reduce"?"sig-r":"sig-h"} style={{ fontSize:9, padding:"2px 8px", boxShadow: '0 2px 4px rgba(0,0,0,0.05)' }}>
                          {sug?.signal==="buy"?"▲ BUY":sug?.signal==="reduce"?"▼ SELL":"● HOLD"}
                        </span>
                      </div>
                    </div>
                  )}
                  <div style={{ padding:"0 16px 16px" }}>
                    {item._skel ? <><Skel h={13} w="70%" /><div style={{height:6}}/><Skel h={17} w="40%" /></> : (
                      <>
                        <div style={{ fontWeight:500, fontSize:13, marginBottom:4, overflow:"hidden", textOverflow:"ellipsis", whiteSpace:"nowrap", color: "#64748b" }}>{item.product_name}</div>
                        <div style={{ fontSize:22, fontWeight:800, color:"#0f172a", marginBottom:14 }}>{inr(item.price)}</div>
                      </>
                    )}
                    {!item._skel && <>
                      <div style={{ height:3, borderRadius:3, background:"#f1f5f9", marginBottom:5, overflow:"hidden" }}>
                        <div style={{ height:"100%", width:`${dp}%`, borderRadius:3, background:"#6366f1", transition:"width .6s" }} />
                      </div>
                      <div style={{ display:"flex", justifyContent:"space-between", fontSize:11, color:"#64748b" }}>
                        <span>Stock: {(item.quantity||0).toLocaleString("en-IN")}</span>
                        <span style={{ color:sug?.color, fontWeight: 700 }}>{dp}%</span>
                      </div>
                    </>}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Forecast + Trending */}
      <div style={{ display:"grid", gridTemplateColumns:"1fr 290px", gap:14 }}>
        <div className="gc au d3" style={{ padding: 22 }}>
          <div style={{ display:"flex", justifyContent:"space-between", alignItems:"center", marginBottom:16 }}>
            <div style={{ fontWeight:700, fontSize:15 }}>Demand Forecast</div>
            <button className="btn bv bsm" onClick={genFC} disabled={loading}>✦ Generate</button>
          </div>
          {skelL ? <Skel h={210} /> : forecast.length > 0 ? (
            <Suspense fallback={<ChartFallback h={210} />}>
              <ForecastMiniChart data={forecast} />
            </Suspense>
          ) : (
            <div style={{ height:210, display:"flex", flexDirection:"column", alignItems:"center", justifyContent:"center", color:"#94a3b8" }}>
              <div style={{ fontSize:40, marginBottom:10 }}>◬</div>
              <div style={{ marginBottom:12, fontSize:13 }}>No forecast data yet</div>
              <button className="btn bv bsm" onClick={genFC}>Generate Now</button>
            </div>
          )}
        </div>
        <div className="gc au d4" style={{ padding: 22 }}>
          <div style={{ fontWeight:800, fontSize:14, marginBottom:16, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em' }}>🔥 Trending Now (Top 5)</div>
          <div style={{ display:"flex", flexDirection:"column", gap:14 }}>
            {(() => {
              if (items.length === 0) return [];
              const base = trending.length >= 5 ? trending : items.map(i => ({
                name: i.product_name,
                score: Math.min(100, Math.round((i.quantity / (i.max_threshold || 1000)) * 80 + Math.random() * 20)),
                change: `+${Math.floor(Math.random() * 25 + 2)}%`
              }));
              return base.sort((a,b) => (b.score || 0) - (a.score || 0)).slice(0, 5);
            })().map((p,i) => (
              <div key={i} style={{ display:"flex", alignItems:"center", gap:12 }}>
                <div style={{
                  width:24, height:24, borderRadius:8,
                  background: i === 0 ? '#6366f1' : i === 1 ? '#818cf8' : '#e2e8f0',
                  display:"flex", alignItems:"center", justifyContent:"center", 
                  fontSize:11, fontWeight:900, color: i < 2 ? "#fff" : "#64748b", flexShrink:0 
                }}>{i+1}</div>
                <div style={{ flex:1, minWidth:0 }}>
                  <div style={{ display:"flex", justifyContent:"space-between", marginBottom:6 }}>
                     <div style={{ fontSize:13, fontWeight:600, overflow:"hidden", textOverflow:"ellipsis", whiteSpace:"nowrap", color:"#0f172a" }}>{p.name}</div>
                     <div style={{ fontSize:11, fontWeight:800, color: (p.change||"").startsWith('+') ? "#22c55e" : "#ef4444" }}>{p.change || "+0%"}</div>
                  </div>
                  <div style={{ height:6, borderRadius:10, background:"#f1f5f9", overflow:"hidden" }}>
                    <div style={{ height:"100%", width:`${p.score || 0}%`, borderRadius:10, background: "#6366f1", opacity: i === 0 ? 1 : 0.6 }} />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {salesHist.length > 0 && (
        <div className="gc au d5" style={{ padding: 22 }}>
          <div style={{ fontWeight:700, fontSize:15, marginBottom:14 }}>Recent Sales</div>
          <div style={{ display:"flex", flexDirection:"column", gap:8 }}>
            {salesHist.slice(0,5).map((s,i) => (
              <div key={i} style={{ display:"flex", justifyContent:"space-between", alignItems:"center", padding:"10px 14px", background:"#f8fafc", border:"1px solid #e2e8f0", borderRadius:10 }}>
                <div>
                  <div style={{ fontSize:13, fontWeight:600 }}>{s.product}</div>
                  <div style={{ fontSize:11, color:"#64748b" }}>{s.date} · {s.invoice_number}</div>
                </div>
                <div style={{ textAlign:"right" }}>
                  <div style={{ fontSize:14, fontWeight:800, color:"#22c55e" }}>{inr(s.revenue)}</div>
                  <div style={{ fontSize:11, color:"#94a3b8" }}>{s.quantity} units</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
  }

  // ── Inventory ─────────────────────────────────────────────────────────
  const renderInventory = () => (
    <div style={{ display:"flex", flexDirection:"column", gap:16 }}>
      <div style={{ display:"flex", justifyContent:"space-between", alignItems:"center", flexWrap:"wrap", gap:10 }}>
        <div style={{ fontWeight:900, fontSize:20 }} className="gt">Inventory</div>
        <div style={{ display:"flex", gap:8 }}>
          <button className="btn bgh bsm" onClick={loadInv} disabled={loading}>{loading?"⟳":"↺"} Refresh</button>
          <button className="btn bv bsm" onClick={() => setShowAdd(true)}>+ Add Item</button>
        </div>
      </div>
      <div style={{ display:"grid", gridTemplateColumns:"repeat(auto-fit,minmax(150px,1fr))", gap:10 }}>
        {[{l:"Total Items",v:invStats.total_items||0,c:"#6366f1"},{l:"Total Value",v:inr(invStats.total_value||0),c:"#22c55e"},{l:"Quantity",v:(invStats.total_quantity||0).toLocaleString("en-IN"),c:"#0ea5e9"},{l:"Low Stock",v:invStats.low_stock_count||0,c:"#f87171"}].map(s=>(
          <div key={s.l} className="gc" style={{padding:16}}><div style={{fontSize:11,color:"#64748b",marginBottom:6}}>{s.l}</div><div style={{fontSize:22,fontWeight:900,color:s.c}}>{s.v}</div></div>
        ))}
      </div>
      <div className="gc" style={{padding:14,display:"flex",gap:10,flexWrap:"wrap",alignItems:"center"}}>
        <div style={{position:"relative",flex:1,minWidth:180}}>
          <span style={{position:"absolute",left:12,top:"50%",transform:"translateY(-50%)",color:"rgba(148,163,184,.35)",fontSize:14}}>⌕</span>
          <input className="inp" style={{paddingLeft:34}} placeholder="Search products…" value={search} onChange={e=>setSearch(e.target.value)} />
        </div>
        <select className="inp" style={{width:150}} value={fStatus} onChange={e=>setFStatus(e.target.value)}>
          <option value="">All Status</option><option value="low">Low Stock</option><option value="optimal">Optimal</option><option value="overstock">Overstock</option>
        </select>
        <button className="btn bv bsm" onClick={loadInv}>Filter</button>
      </div>
      <div className="gc" style={{overflow:"hidden"}}>
        <div style={{overflowX:"auto"}}>
          <table className="t">
            <thead><tr><th>SKU</th><th>Product</th><th>Qty</th><th>Price</th><th>Value</th><th>Status</th><th>AI Signal</th><th>Actions</th></tr></thead>
            <tbody>
              {items.map(item => {
                const sug=getAISuggestion(item);
                return (
                  <tr key={item.id}>
                    <td style={{fontFamily:"monospace",fontSize:11,color:"rgba(148,163,184,.35)"}}>{item.sku||"—"}</td>
                    <td>
                      <div style={{display:"flex",alignItems:"center",gap:10}}>
                        <div style={{
                          width:34,height:34,borderRadius:9,
                          background: getColorFromText(item.product_name),
                          display: "flex", alignItems: "center", justifyContent: "center",
                          color: "#fff", fontSize: 14, fontWeight: 900, flexShrink: 0
                        }}>
                          {item.product_name[0]}
                        </div>
                        <div>
                          <div style={{fontWeight:600,fontSize:13}}>{item.product_name}</div>
                          {item.supplier&&<div style={{fontSize:11,color:"rgba(148,163,184,.35)"}}>{item.supplier}</div>}
                        </div>
                      </div>
                    </td>
                    <td>{editId===item.id?<input className="inp" style={{width:80}} type="number" value={editVals.quantity} onChange={e=>setEditVals(v=>({...v,quantity:e.target.value}))}/>:<span style={{fontWeight:700}}>{(item.quantity||0).toLocaleString("en-IN")}</span>}</td>
                    <td>{editId===item.id?<input className="inp" style={{width:100}} type="number" step="1" value={editVals.price} onChange={e=>setEditVals(v=>({...v,price:e.target.value}))}/>:inr(item.price)}</td>
                    <td style={{fontWeight:600}}>{inr((item.quantity||0)*(item.price||0))}</td>
                    <td><span className={item.status==="low"?"badge bgr":item.status==="optimal"?"badge bgg":"badge bgy"}>{item.status||"optimal"}</span></td>
                    <td><span className={sug.signal==="buy"?"sig-b":sug.signal==="reduce"?"sig-r":"sig-h"}>{sug.signal==="buy"?"▲ BUY":sug.signal==="reduce"?"▼ REDUCE":"● HOLD"}</span></td>
                    <td>
                      {editId===item.id?(
                        <div style={{display:"flex",gap:6}}>
                          <button className="btn bg2 bsm" onClick={()=>doUpdate(item.id)}>✓</button>
                          <button className="btn bgh bsm" onClick={()=>setEditId(null)}>✕</button>
                        </div>
                      ):(
                        <div style={{display:"flex",gap:6}}>
                          <button className="btn bgh bsm" onClick={()=>{setEditId(item.id);setEditVals({quantity:item.quantity,price:item.price});}}>✎</button>
                          <button className="btn bgh bsm" style={{color:"#f87171"}} onClick={()=>doDel(item.id)}>✕</button>
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );

  // ── Point of Sale ─────────────────────────────────────────────────────
  const renderSales = () => (
    <div style={{display:"flex",flexDirection:"column",gap:16}}>
      <div style={{display:"flex",justifyContent:"space-between",alignItems:"center"}}>
        <div style={{fontWeight:900,fontSize:20}} className="gt">Point of Sale</div>
        <button className="btn bgh bsm" onClick={()=>setShowAddC(true)}>+ Customer</button>
      </div>
      <div style={{display:"grid",gridTemplateColumns:"repeat(3,1fr)",gap:12}}>
        {[{l:"Today",v:inr(salesStats.today_sales||0),c:"#22c55e"},{l:"Month",v:inr(salesStats.month_sales||0),c:"#6366f1"},{l:"Total",v:inr(salesStats.total_sales||0),c:"#0ea5e9"}].map(s=>(
          <div key={s.l} className="gc" style={{padding:16}}><div style={{fontSize:11,color:"#64748b",marginBottom:4}}>{s.l}</div><div style={{fontSize:22,fontWeight:900,color:s.c}}>{s.v}</div></div>
        ))}
      </div>
      <div style={{display:"grid",gridTemplateColumns:"1fr 300px",gap:14}}>
        <div className="gc" style={{padding:18}}>
          <div style={{fontWeight:700,fontSize:15,marginBottom:14}}>Products</div>
          <div style={{display:"grid",gridTemplateColumns:"repeat(auto-fill,minmax(138px,1fr))",gap:12,maxHeight:460,overflowY:"auto"}}>
            {items.filter(i=>i.quantity>0).map(item=>(
              <div key={item.id} onClick={()=>addCart(item)} className="hov-lift"
                   style={{background:"#ffffff",border:"1px solid #e2e8f0",borderRadius:14,padding:12,cursor:"pointer",transition:"all .15s"}}>
                <div style={{
                  width:"100%",height:78,borderRadius:8,marginBottom:9,
                  background: getColorFromText(item.product_name),
                  display: "flex", alignItems: "center", justifyContent: "center",
                  color: "#fff", fontSize: 24, fontWeight: 900
                }}>
                  {item.product_name[0]}
                </div>
                <div style={{fontSize:12,fontWeight:600,marginBottom:3,overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap"}}>{item.product_name}</div>
                <div style={{fontSize:11,color:"#94a3b8",marginBottom:5}}>Stock: {item.quantity}</div>
                <div style={{fontSize:15,fontWeight:900,color:"#6366f1"}}>{inr(item.price)}</div>
              </div>
            ))}
          </div>
        </div>
        <div className="gc" style={{padding:18,display:"flex",flexDirection:"column"}}>
          <div style={{fontWeight:700,fontSize:15,marginBottom:14}}>🛒 Cart</div>
          <div style={{flex:1,overflowY:"auto",display:"flex",flexDirection:"column",gap:8,maxHeight:280,marginBottom:14}}>
            {cart.length>0?cart.map((item,i)=>(
              <div key={i} style={{background:"#f8fafc",border:"1px solid #e2e8f0",borderRadius:10,padding:"10px 12px",display:"flex",gap:8,alignItems:"center"}}>
                <div style={{flex:1,minWidth:0}}>
                  <div style={{fontSize:12,fontWeight:600,overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap"}}>{item.product_name}</div>
                  <div style={{fontSize:12,color:"#6366f1"}}>{inr(item.unit_price)}</div>
                </div>
                <div style={{display:"flex",alignItems:"center",gap:6,flexShrink:0}}>
                  <button className="btn bgh bsm" style={{padding:"2px 8px"}} onClick={()=>setCart(p=>p.map((c,j)=>j===i&&c.quantity>1?{...c,quantity:c.quantity-1}:c).filter(c=>c.quantity>0))}>−</button>
                  <span style={{fontSize:13,fontWeight:800,minWidth:18,textAlign:"center"}}>{item.quantity}</span>
                  <button className="btn bgh bsm" style={{padding:"2px 8px"}} onClick={()=>setCart(p=>p.map((c,j)=>j===i?{...c,quantity:c.quantity+1}:c))}>+</button>
                  <button style={{background:"none",border:"none",cursor:"pointer",color:"#ef4444",fontSize:15,padding:2}} onClick={()=>setCart(p=>p.filter((_,j)=>j!==i))}>✕</button>
                </div>
              </div>
            )):<div style={{textAlign:"center",padding:"32px 0",color:"#94a3b8",fontSize:13}}>Cart empty</div>}
          </div>
          {cart.length>0&&<>
            <div style={{borderTop:"1px solid #e2e8f0",paddingTop:12,display:"flex",flexDirection:"column",gap:6,marginBottom:12}}>
              <div style={{display:"flex",justifyContent:"space-between",fontSize:12,color:"#64748b"}}><span>Subtotal</span><span style={{color:"#1e293b"}}>{inr(cartTotal)}</span></div>
              <div style={{display:"flex",justifyContent:"space-between",fontSize:12,color:"#64748b"}}><span>GST 18%</span><span style={{color:"#1e293b"}}>{inr(cartTotal*0.18)}</span></div>
              <div style={{display:"flex",justifyContent:"space-between",fontSize:18,fontWeight:900,borderTop:"1px solid #e2e8f0",paddingTop:10}}><span>Total</span><span style={{color:"#22c55e"}}>{inr(cartTotal*1.18)}</span></div>
            </div>
            <select className="inp" style={{marginBottom:8}} value={custSel} onChange={e=>setCustSel(e.target.value)}><option value="">Walk-in</option>{customers.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select>
            <select className="inp" style={{marginBottom:10}} value={payM} onChange={e=>setPayM(e.target.value)}><option value="cash">Cash</option><option value="card">Card</option><option value="upi">UPI</option></select>
            <button className="btn bg2" style={{justifyContent:"center"}} onClick={completeSale} disabled={loading}>✦ Complete Sale</button>
            <button className="btn bgh bsm" style={{justifyContent:"center",marginTop:6}} onClick={()=>setCart([])}>Clear Cart</button>
          </>}
        </div>
      </div>
    </div>
  );

  const renderHistory = () => (
    <div style={{display:"flex",flexDirection:"column",gap:16}}>
      <div style={{display:"flex",justifyContent:"space-between",alignItems:"center"}}>
        <div style={{fontWeight:900,fontSize:20}} className="gt">Sales History</div>
        <button className="btn bgh bsm" onClick={loadHistory} disabled={loading}>↺ Refresh</button>
      </div>
      <div className="gc" style={{overflow:"hidden"}}><div style={{overflowX:"auto"}}>
        <table className="t">
          <thead><tr><th>Date</th><th>Invoice</th><th>Product</th><th>Qty</th><th>Price</th><th>Revenue</th></tr></thead>
          <tbody>{salesHist.length>0?salesHist.map((s,i)=>(
            <tr key={i}>
              <td style={{color:"#64748b"}}>{s.date}</td>
              <td style={{fontFamily:"monospace",fontSize:11,color:"#94a3b8"}}>{s.invoice_number}</td>
              <td style={{fontWeight:600}}>{s.product}</td><td>{s.quantity} units</td><td>{inr(s.price)}</td>
              <td style={{fontWeight:800,color:"#22c55e"}}>{inr(s.revenue)}</td>
            </tr>
          )):<tr><td colSpan={6} style={{textAlign:"center",padding:"48px 0",color:"#94a3b8"}}>No history yet</td></tr>}</tbody>
        </table>
      </div></div>
    </div>
  );

  const renderForecast = () => (
    <div style={{display:"flex",flexDirection:"column",gap:16}}>
      <div style={{display:"flex",justifyContent:"space-between",alignItems:"center"}}>
        <div style={{fontWeight:900,fontSize:20}} className="gt">Demand Forecasting</div>
        <div style={{display:"flex",gap:8}}>
          <button className="btn bgh bsm" onClick={loadForecast} disabled={loading}>↺</button>
          <button className="btn bv bsm" onClick={genFC} disabled={loading}>✦ Generate</button>
        </div>
      </div>
      <div className="gc" style={{padding:22}}>
        {forecast.length>0?<Suspense fallback={<ChartFallback h={320} />}>
          <ForecastLargeChart data={forecast} />
        </Suspense>:(
          <div style={{height:320,display:"flex",flexDirection:"column",alignItems:"center",justifyContent:"center",color:"#94a3b8"}}>
            <div style={{fontSize:48,marginBottom:12}}>◬</div><div style={{marginBottom:12}}>No forecast data</div>
            <button className="btn bv" onClick={genFC}>Generate Forecast</button>
          </div>
        )}
      </div>
      {forecast.length>0&&<div style={{display:"grid",gridTemplateColumns:"repeat(3,1fr)",gap:12}}>
        {[{l:"Avg Predicted",v:`${Math.round(forecast.filter(d=>d.predicted).reduce((s,d)=>s+d.predicted,0)/Math.max(1,forecast.filter(d=>d.predicted).length))} u/day`,c:"#6366f1"},{l:"Peak Forecast",v:`${Math.max(...forecast.filter(d=>d.predicted).map(d=>d.predicted),0).toFixed(0)} units`,c:"#22c55e"},{l:"Confidence",v:"92%",c:"#fbbf24"}].map(s=>(
          <div key={s.l} className="gc" style={{padding:16}}><div style={{fontSize:11,color:"#64748b",marginBottom:4}}>{s.l}</div><div style={{fontSize:22,fontWeight:900,color:s.c}}>{s.v}</div></div>
        ))}
      </div>}
    </div>
  );

  // ── AI Suggestions ────────────────────────────────────────────────────
  const renderAI = () => (
    <div style={{display:"flex",flexDirection:"column",gap:16}}>
      <div>
        <div style={{fontWeight:900,fontSize:20}} className="gt">✦ AI Suggestions</div>
        <div style={{fontSize:12,color:"#64748b",marginTop:4}}>Smart inventory signals — updated from live demand & sentiment analysis</div>
      </div>
      <div style={{display:"grid",gridTemplateColumns:"repeat(auto-fill,minmax(270px,1fr))",gap:14}}>
        {items.map((item,idx)=>{
          const sug=getAISuggestion(item);
          return (
            <div key={item.id||idx} className={`gc au d${Math.min(idx%4+1,5)}`} style={{padding:20}}>
              <div style={{display:"flex",alignItems:"flex-start",justifyContent:"space-between",gap:12,marginBottom:16}}>
                <div style={{flex:1,minWidth:0}}>
                  <div style={{fontWeight:500,fontSize:14,color:"#64748b",marginBottom:4,overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap"}}>{item.product_name}</div>
                  <div style={{fontSize:18,fontWeight:800,color:"#1e293b"}}>{inr(item.price)}</div>
                  <div style={{fontSize:11,color:"#94a3b8",marginTop:6}}>Stock: {(item.quantity||0).toLocaleString("en-IN")}</div>
                </div>
                <div style={{ display:"flex", flexDirection:"column", alignItems:"flex-end", gap:6 }}>
                  <span className={sug.signal==="buy"?"sig-b":sug.signal==="reduce"?"sig-r":"sig-h"} style={{ fontSize:9, padding:"2px 8px" }}>
                    {sug.signal==="buy"?"▲ BUY":sug.signal==="reduce"?"▼ REDUCE":"● HOLD"}
                  </span>
                  <span className={item.status==="low"?"badge bgr":item.status==="overstock"?"badge bgy":"badge bgg"} style={{ fontSize:9, textTransform:"uppercase" }}>
                    {item.status||"optimal"}
                  </span>
                </div>
              </div>
              <div style={{background:sug.bg,border:`1px solid ${sug.color}33`,borderRadius:12,padding:14,marginBottom:12}}>
                <div style={{fontSize:14,fontWeight:900,color:sug.color,marginBottom:5,letterSpacing:".04em"}}>{sug.label}</div>
                <div style={{fontSize:12,color:"#64748b",lineHeight:1.55,marginBottom:sug.suggested!==0?8:0}}>{sug.reason}</div>
                {sug.suggested!==0&&<div style={{fontSize:13,fontWeight:800,color:sug.color}}>Suggested: {sug.suggested>0?"+":""}{sug.suggested} units</div>}
              </div>
              <div style={{display:"flex",gap:8}}>
                <button className="btn bsm" style={{flex:1,justifyContent:"center",background:sug.bg,border:`1px solid ${sug.color}33`,color:sug.color}}
                        onClick={()=>notify("ok","Action logged for "+item.product_name)}>Apply</button>
                <button className="btn bgh bsm" onClick={()=>{setSimProd(item);setTab("simulate");}}>Simulate →</button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );

  // ── Demand Simulation ─────────────────────────────────────────────────
  const renderSimulate = () => {
    const prod = simProd || items[0] || { product_name:"Sample Product", quantity:100, price:2499 };
    const res = simulateDemand(prod.quantity||100, simSc);
    const pos = res.change >= 0;
    const scenarioData = [
      {name:"Price −20%",demand:Math.round((prod.quantity||100)*1.36),c:"#22c55e"},
      {name:"Price −10%",demand:Math.round((prod.quantity||100)*1.18),c:"#22c55e"},
      {name:"Base",demand:prod.quantity||100,c:"#a78bfa"},
      {name:"Price +10%",demand:Math.round((prod.quantity||100)*.82),c:"#f87171"},
      {name:"Neg Sentiment",demand:Math.round((prod.quantity||100)*.6),c:"#f87171"},
      {name:"Pos Sentiment",demand:Math.round((prod.quantity||100)*1.4),c:"#22c55e"},
    ];
    return (
      <div style={{display:"flex",flexDirection:"column",gap:16}}>
        <div>
          <div style={{fontWeight:900,fontSize:20}} className="gt">⟡ Demand Simulation</div>
          <div style={{fontSize:12,color:"#64748b",marginTop:4}}>Test "what if" price, sentiment and seasonal scenarios</div>
        </div>
        <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:14}}>
          <div className="gc" style={{padding:22,display:"flex",flexDirection:"column",gap:18}}>
            <div>
              <div style={{fontSize:12,fontWeight:600,marginBottom:8,color:"#64748b"}}>Product</div>
              <select className="inp" value={prod.id||""} onChange={e=>{const p=items.find(i=>i.id===+e.target.value);if(p)setSimProd(p);}}>
                {items.map(i=><option key={i.id} value={i.id}>{i.product_name}</option>)}
              </select>
            </div>
            <div>
              <div style={{fontSize:12,fontWeight:600,marginBottom:10,color:"#64748b"}}>Scenario Type</div>
              <div style={{display:"flex",gap:8,flexWrap:"wrap"}}>
                {[{v:"price",l:"Price Change"},{v:"sentiment",l:"Sentiment"},{v:"season",l:"Seasonal"}].map(s=>(
                  <button key={s.v} className={`btn bsm ${simSc.type===s.v?"bv":"bgh"}`} onClick={()=>setSimSc(p=>({...p,type:s.v}))}>{s.l}</button>
                ))}
              </div>
            </div>
            <div>
              <div style={{fontSize:12,fontWeight:600,marginBottom:6,color:"#64748b"}}>
                {simSc.type==="price"?"Price change":"Sentiment / Boost"}:
                <span style={{color:"#6366f1",marginLeft:8,fontWeight:900}}>{simSc.value > 0 ? "+" : ""}{simSc.value}{simSc.type==="price"?"%":""}</span>
              </div>
              <input type="range" className="range"
                     min={simSc.type==="sentiment"?-5:0} max={simSc.type==="price"?40:simSc.type==="sentiment"?5:50}
                     step={1} value={simSc.value} onChange={e=>setSimSc(p=>({...p,value:+e.target.value}))} />
              <div style={{display:"flex",justifyContent:"space-between",fontSize:10,color:"#94a3b8",marginTop:4}}>
                <span>{simSc.type==="sentiment"?"Negative":"0"}</span><span>{simSc.type==="sentiment"?"Positive":"Max"}</span>
              </div>
            </div>
            <div style={{fontSize:12,color:"#64748b",padding:"12px 14px",background:"#ffffff",borderRadius:10,lineHeight:1.65,borderLeft:"2px solid #6366f1"}}>
              {simSc.type==="price"&&`A ${simSc.value}% price drop → ~${(simSc.value*1.8).toFixed(0)}% demand increase (price elasticity model)`}
              {simSc.type==="sentiment"&&`Sentiment ${simSc.value>0?`+${simSc.value} (positive)`:`${simSc.value} (negative)`} → ~${Math.abs(simSc.value*25)}% demand ${simSc.value>0?"increase":"decrease"}`}
              {simSc.type==="season"&&`Seasonal uplift of ${simSc.value}% applied to base demand model`}
            </div>
          </div>

          <div className="gc" style={{padding:22,display:"flex",flexDirection:"column",gap:14,alignItems:"center",justifyContent:"center",textAlign:"center",border:`1px solid ${pos?"rgba(34,197,94,.25)":"rgba(239,68,68,.25)"}`}}>
            <div style={{fontSize:12,fontWeight:600,color:"#64748b"}}>Scenario Result</div>
            <div style={{fontSize:15,fontWeight:700,color:"#1e293b",maxWidth:220}}>
              {simSc.type==="price"?`Price ${simSc.value>0?"drops":"rises"} by ${simSc.value}%`:
               simSc.type==="sentiment"?`Sentiment → ${simSc.value>0?"positive":"negative"} (${simSc.value>0?"+":""}${simSc.value})`:
               `Seasonal boost +${simSc.value}%`}
            </div>
            <div style={{width:130,height:130,borderRadius:"50%",background:pos?"rgba(34,197,94,.1)":"rgba(239,68,68,.1)",border:`2px solid ${pos?"rgba(34,197,94,.35)":"rgba(239,68,68,.35)"}`,display:"flex",flexDirection:"column",alignItems:"center",justifyContent:"center"}}>
              <div style={{fontSize:30,fontWeight:900,color:pos?"#4ade80":"#f87171",lineHeight:1}}>{pos?"+":""}{res.change.toFixed(1)}%</div>
              <div style={{fontSize:11,color:"#64748b"}}>demand shift</div>
            </div>
            <div style={{background:"#ffffff",borderRadius:14,padding:"14px 22px",width:"100%"}}>
              <div style={{fontSize:11,color:"#64748b",marginBottom:5}}>Projected demand</div>
              <div style={{fontSize:32,fontWeight:900,color:pos?"#22c55e":"#ef4444"}}>{res.newDemand.toLocaleString("en-IN")}</div>
              <div style={{fontSize:11,color:"#94a3b8"}}>units · base: {(prod.quantity||100).toLocaleString("en-IN")}</div>
            </div>
            <div style={{fontSize:13,fontWeight:700,color:pos?"#4ade80":"#f87171",padding:"8px 18px",borderRadius:20,background:pos?"rgba(34,197,94,.1)":"rgba(239,68,68,.1)",border:`1px solid ${pos?"rgba(34,197,94,.25)":"rgba(239,68,68,.25)"}`}}>
              {pos?"📈 Increase stock now":"📉 Consider reducing stock"}
            </div>
          </div>
        </div>

        <div className="gc" style={{padding:22}}>
          <div style={{fontWeight:700,fontSize:15,marginBottom:16}}>Scenario Comparison Chart</div>
          <Suspense fallback={<ChartFallback h={200} />}>
            <ScenarioComparisonChart data={scenarioData} />
          </Suspense>
        </div>
      </div>
    );
  };

  const renderSentiment = useCallback(() => (
    <Suspense fallback={<ChartFallback h={320} />}>
      <SocialTab api={api} />
    </Suspense>
  ), []);

  // ── Modal helper ──────────────────────────────────────────────────────
  const MB = ({ show, onClose, title, children }) => !show ? null : (
    <div style={{position:"fixed",inset:0,background:"rgba(15,23,42,.65)",zIndex:200,display:"flex",alignItems:"center",justifyContent:"center",padding:16}} onClick={e=>e.target===e.currentTarget&&onClose()}>
      <div className="gc ap" style={{width:"100%",maxWidth:500,maxHeight:"90vh",overflowY:"auto",background:"#ffffff"}}>
        <div style={{padding:"18px 22px",borderBottom:"1px solid #e2e8f0",display:"flex",justifyContent:"space-between",alignItems:"center"}}>
          <div style={{fontWeight:700,fontSize:17,color:"#1e293b"}}>{title}</div>
          <button className="btn bgh bsm" onClick={onClose}>✕</button>
        </div>
        <div style={{padding:22}}>{children}</div>
      </div>
    </div>
  );

  return (
    <div style={{display:"flex",minHeight:"100vh",background:"#f8fafc",position:"relative"}}>
      {/* Sidebar */}
      <div style={{width:215,flexShrink:0,background:"#ffffff",borderRight:"1px solid #e2e8f0",minHeight:"100vh",display:"flex",flexDirection:"column",padding:"18px 13px",position:"sticky",top:0,zIndex:10}}>
        <div style={{marginBottom:26,padding:"2px 6px"}}>
          <div style={{display:"flex",alignItems:"center",gap:9,marginBottom:2}}>
            <div style={{width:32,height:32,borderRadius:9,background:"#6366f1",display:"flex",alignItems:"center",justifyContent:"center",fontSize:15,fontWeight:900,color:"#fff",flexShrink:0}}>D</div>
          <div style={{fontWeight:900,fontSize:18, letterSpacing: '-0.02em'}} className="gt">DemandIQ</div>
        </div>
        </div>
        <div style={{flex:1}}>
          {TABS.map(t=>(
            <div key={t.id} className={`nav-l ${tab===t.id?"active":""}`} onClick={()=>setTab(t.id)}>
              <span style={{fontSize:13}}>{t.icon}</span>
              <span>{t.label}</span>
              {t.badge&&<span style={{marginLeft:"auto",background:"rgba(196,181,253,.18)",color:"#6366f1",fontSize:9,padding:"2px 5px",borderRadius:20,fontWeight:800}}>{t.badge}</span>}
            </div>
          ))}
        </div>
        <div style={{marginTop:16,padding:"9px 11px",background:"rgba(5,150,105,.09)",border:"1px solid rgba(34,197,94,.18)",borderRadius:11,display:"flex",alignItems:"center",gap:8}}>
          <div style={{width:7,height:7,borderRadius:"50%",background:"#4ade80",animation:"pdot 1.5s infinite",flexShrink:0}}/>
          <span style={{fontSize:12,color:"#4ade80",fontWeight:700}}>Live System</span>
        </div>
        <div style={{fontSize:10,color:"rgba(148,163,184,.22)",textAlign:"center",marginTop:12}}>Made with ♥ Priyanshu</div>
      </div>

      {/* Main */}
      <div style={{flex:1,display:"flex",flexDirection:"column",overflow:"hidden",position:"relative",zIndex:1}}>
        <div style={{background:"#ffffff",borderBottom:"1px solid #e2e8f0",padding:"13px 22px",display:"flex",alignItems:"center",justifyContent:"space-between",position:"sticky",top:0,zIndex:10}}>
          <div>
            <div style={{fontWeight:800,fontSize:16,color:"#1e293b"}}>{TABS.find(t=>t.id===tab)?.label}</div>
            <div style={{fontSize:11,color:"#64748b"}}>{new Date().toLocaleDateString("en-IN",{weekday:"long",day:"numeric",month:"long",year:"numeric"})}</div>
          </div>
          <div style={{display:"flex",gap:8}}>
            <button className="btn bgh bsm" onClick={()=>setShowUp(true)}>↑ Upload CSV</button>
            <button className="btn bv bsm" onClick={loadDash} disabled={loading}><span className={loading?"spin":""}>✦</span> Refresh</button>
          </div>
        </div>
        <div style={{flex:1,overflowY:"auto",padding:"20px 22px"}}>
          {tab==="dashboard" && renderDashboard()}
          {tab==="inventory" && renderInventory()}
          {tab==="sales"     && renderSales()}
          {tab==="history"   && renderHistory()}
          {tab==="forecast"  && renderForecast()}
          {tab==="ai"        && renderAI()}
          {tab==="simulate"  && renderSimulate()}
          {tab === "validation" && <ValidationTab />}
          {tab==="sentiment" && renderSentiment()}
        </div>
      </div>

      {toast&&<div className={`toast ${toast.type==="ok"?"tok":"terr"}`}>{toast.type==="ok"?"✓":"✕"} {toast.text}</div>}
      {loading&&<div style={{position:"fixed",bottom:20,left:"50%",transform:"translateX(-50%)",zIndex:300,background:"#ffffff",border:"1px solid #e2e8f0",borderRadius:12,padding:"8px 16px",display:"flex",alignItems:"center",gap:8,boxShadow: "0 4px 12px rgba(0,0,0,0.08)",fontSize:13,fontWeight:600,color:"#6366f1"}}>
        <span className="spin" style={{display:"inline-block",width:13,height:13,borderRadius:"50%",border:"2px solid #e2e8f0",borderTopColor:"#6366f1"}}/>Loading…
      </div>}

      <MB show={showAdd} onClose={()=>setShowAdd(false)} title="Add Inventory Item">
        <div style={{display:"flex",flexDirection:"column",gap:12}}>
          <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:12}}>
            <LI label="Product Name *" value={newItem.product_name} onChange={e=>setNewItem(p=>({...p,product_name:e.target.value}))} placeholder="Wireless Earbuds"/>
            <LI label="Category" value={newItem.category} onChange={e=>setNewItem(p=>({...p,category:e.target.value}))} placeholder="Electronics"/>
          </div>
          <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:12}}>
            <LI label="Quantity *" type="number" value={newItem.quantity} onChange={e=>setNewItem(p=>({...p,quantity:e.target.value}))} placeholder="100"/>
            <LI label="Price (₹) *" type="number" value={newItem.price} onChange={e=>setNewItem(p=>({...p,price:e.target.value}))} placeholder="2499"/>
          </div>
          <div style={{display:"grid",gridTemplateColumns:"1fr 1fr 1fr",gap:12}}>
            <LI label="Cost (₹)" type="number" value={newItem.cost} onChange={e=>setNewItem(p=>({...p,cost:e.target.value}))} placeholder="1200"/>
            <LI label="Min Stock" type="number" value={newItem.min_threshold} onChange={e=>setNewItem(p=>({...p,min_threshold:e.target.value}))}/>
            <LI label="Max Stock" type="number" value={newItem.max_threshold} onChange={e=>setNewItem(p=>({...p,max_threshold:e.target.value}))}/>
          </div>
          <LI label="Supplier" value={newItem.supplier} onChange={e=>setNewItem(p=>({...p,supplier:e.target.value}))} placeholder="Supplier name"/>
          <button className="btn bg2" style={{justifyContent:"center",marginTop:4}} onClick={doAdd} disabled={loading}>{loading?"Adding…":"+ Add Item"}</button>
        </div>
      </MB>

      <MB show={showUp} onClose={()=>setShowUp(false)} title="Upload Sales Data">
        <label style={{display:"block",border:"2px dashed rgba(139,92,246,.28)",borderRadius:12,padding:"30px 22px",textAlign:"center",cursor:"pointer",transition:"all .2s"}}
               onDragOver={e=>{e.preventDefault();e.currentTarget.style.borderColor="#6366f1";}}
               onDragLeave={e=>e.currentTarget.style.borderColor="rgba(139,92,246,.28)"}
               onDrop={e=>{e.preventDefault();const f=e.dataTransfer.files[0];if(f)doUpload(f);}}>
          <div style={{fontSize:36,marginBottom:10}}>↑</div>
          <div style={{fontWeight:700,marginBottom:5}}>Drop any CSV file</div>
          <div style={{fontSize:12,color:"#94a3b8",marginBottom:16}}>D-Mart, BigBazaar, custom — any format accepted</div>
          <input type="file" accept=".csv,.xlsx,.xls,.tsv,.txt" style={{display:"none"}} onChange={e=>e.target.files[0]&&doUpload(e.target.files[0])}/>
          <span className="btn bv bsm">Select File</span>
        </label>
        <div style={{marginTop:14,padding:"12px 14px",background:"rgba(139,92,246,.07)",border:"1px solid rgba(139,92,246,.18)",borderRadius:10,fontSize:12,color:"rgba(148,163,184,.55)",lineHeight:1.7}}>
          Required: <span style={{color:"#6366f1"}}>date, product, quantity, price</span> · Supports ₹ and comma separators
        </div>
      </MB>

      <MB show={showAddC} onClose={()=>setShowAddC(false)} title="Add Customer">
        <div style={{display:"flex",flexDirection:"column",gap:12}}>
          <LI label="Full Name *" value={newCust.name} onChange={e=>setNewCust(p=>({...p,name:e.target.value}))} placeholder="Rahul Sharma"/>
          <LI label="Email" type="email" value={newCust.email} onChange={e=>setNewCust(p=>({...p,email:e.target.value}))} placeholder="rahul@email.com"/>
          <LI label="Phone" type="tel" value={newCust.phone} onChange={e=>setNewCust(p=>({...p,phone:e.target.value}))} placeholder="+91 98765 43210"/>
          <LI label="Address" value={newCust.address} onChange={e=>setNewCust(p=>({...p,address:e.target.value}))} placeholder="Mumbai"/>
          <button className="btn bv" style={{justifyContent:"center",marginTop:4}} disabled={!newCust.name}
                  onClick={async()=>{try{await api.addCustomer(newCust);notify("ok","Customer added!");setShowAddC(false);setNewCust({name:"",email:"",phone:"",address:""});loadSales();}catch(e){notify("err",e.message);}}}>Add Customer</button>
        </div>
      </MB>
    </div>
  );
}
