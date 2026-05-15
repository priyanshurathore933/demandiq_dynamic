import React from "react";
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
} from "recharts";

const ChartTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;

  return (
    <div
      style={{
        background: "#ffffff",
        border: "1px solid #e2e8f0",
        borderRadius: 10,
        padding: "10px 14px",
        fontSize: 12,
        boxShadow: "0 4px 12px rgba(0,0,0,0.08)"
      }}
    >
      <div style={{ color: "#6366f1", fontWeight: 700, marginBottom: 6 }}>{label}</div>
      {payload.map((p) => (
        <div
          key={p.name}
          style={{ display: "flex", gap: 8, alignItems: "center", color: "#94a3b8", marginBottom: 3 }}
        >
          <span
            style={{
              width: 7,
              height: 7,
              borderRadius: "50%",
              background: p.color,
              flexShrink: 0,
              display: "inline-block",
            }}
          />
          {p.name}: <span style={{ color: "#1e293b", fontWeight: 700 }}>{p.value}</span>
        </div>
      ))}
    </div>
  );
};

export function SparklineChartCard({ data, color = "#34d399" }) {
  return (
    <ResponsiveContainer width="100%" height={34}>
      <LineChart data={data}>
        <Line type="monotone" dataKey="v" stroke={color} strokeWidth={2} dot={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function ForecastMiniChart({ data }) {
  return (
    <ResponsiveContainer width="100%" height={210}>
      <AreaChart data={data}>
        <defs>
          <linearGradient id="gA" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#34d399" stopOpacity={0.28} />
            <stop offset="95%" stopColor="#34d399" stopOpacity={0} />
          </linearGradient>
          <linearGradient id="gP" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#a78bfa" stopOpacity={0.28} />
            <stop offset="95%" stopColor="#a78bfa" stopOpacity={0} />
          </linearGradient>
        </defs>
        <XAxis dataKey="date" tick={{ fontSize: 10, fill: "#4b5563" }} />
        <YAxis tick={{ fontSize: 10, fill: "#4b5563" }} />
        <CartesianGrid stroke="#f1f5f9" />
        <Tooltip content={<ChartTooltip />} />
        <Area type="monotone" dataKey="actual" stroke="#34d399" fill="url(#gA)" strokeWidth={2} name="Actual" />
        <Area
          type="monotone"
          dataKey="predicted"
          stroke="#a78bfa"
          fill="url(#gP)"
          strokeWidth={2}
          strokeDasharray="5 5"
          name="Predicted"
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function ForecastLargeChart({ data }) {
  return (
    <ResponsiveContainer width="100%" height={320}>
      <AreaChart data={data}>
        <defs>
          <linearGradient id="fgA" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#34d399" stopOpacity={0.25} />
            <stop offset="95%" stopColor="#34d399" stopOpacity={0} />
          </linearGradient>
          <linearGradient id="fgP" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#a78bfa" stopOpacity={0.25} />
            <stop offset="95%" stopColor="#a78bfa" stopOpacity={0} />
          </linearGradient>
        </defs>
        <XAxis dataKey="date" tick={{ fontSize: 10, fill: "#4b5563" }} />
        <YAxis tick={{ fontSize: 10, fill: "#4b5563" }} />
        <CartesianGrid stroke="#f1f5f9" />
        <Tooltip content={<ChartTooltip />} />
        <Area type="monotone" dataKey="actual" stroke="#34d399" fill="url(#fgA)" strokeWidth={2} name="Actual" />
        <Area
          type="monotone"
          dataKey="predicted"
          stroke="#a78bfa"
          fill="url(#fgP)"
          strokeWidth={2}
          strokeDasharray="5 5"
          name="Predicted"
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function ScenarioComparisonChart({ data }) {
  return (
    <ResponsiveContainer width="100%" height={200}>
      <BarChart data={data} barSize={34}>
        <XAxis dataKey="name" tick={{ fontSize: 10, fill: "#4b5563" }} />
        <YAxis tick={{ fontSize: 10, fill: "#4b5563" }} />
        <CartesianGrid stroke="#f1f5f9" />
        <Tooltip content={<ChartTooltip />} />
        <Bar dataKey="demand" name="Projected Demand" radius={[6, 6, 0, 0]} fill="#a78bfa">
          {data.map((d, i) => (
            <Cell key={i} fill={d.c} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
