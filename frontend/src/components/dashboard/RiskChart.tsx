import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";
import { motion } from "framer-motion";
import type { DashboardStats } from "../../types";
import { Card, CardHeader, CardTitle, CardContent } from "../ui/Card";
import { riskColors, identityTypeLabels } from "../../utils/risk";

const RISK_COLORS = [
  riskColors.critical,
  riskColors.high,
  riskColors.medium,
  riskColors.low,
];

const TYPE_COLORS = ["#6366f1", "#8b5cf6", "#a78bfa", "#c4b5fd", "#06b6d4"];

interface CustomTooltipProps {
  active?: boolean;
  payload?: Array<{ name: string; value: number; fill: string }>;
  label?: string;
}

function CustomTooltip({ active, payload, label }: CustomTooltipProps) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-white/10 bg-navy-800/95 backdrop-blur px-3 py-2 text-xs">
      {label && <p className="text-slate-400 mb-1">{label}</p>}
      {payload.map((p) => (
        <p key={p.name} className="font-medium" style={{ color: p.fill }}>
          {p.name}: {p.value}
        </p>
      ))}
    </div>
  );
}

export function RiskDistributionChart({ stats }: { stats: DashboardStats }) {
  const data = [
    { name: "Critical", value: stats.risk_distribution.critical, color: RISK_COLORS[0] },
    { name: "High", value: stats.risk_distribution.high, color: RISK_COLORS[1] },
    { name: "Medium", value: stats.risk_distribution.medium, color: RISK_COLORS[2] },
    { name: "Low", value: stats.risk_distribution.low, color: RISK_COLORS[3] },
  ].filter((d) => d.value > 0);

  const total = data.reduce((s, d) => s + d.value, 0);

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 }}>
      <Card>
        <CardHeader>
          <CardTitle>Risk Distribution</CardTitle>
          <span className="text-xs text-slate-500">{total} identities</span>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-6">
            <div className="relative">
              <ResponsiveContainer width={160} height={160}>
                <PieChart>
                  <Pie
                    data={data}
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={72}
                    paddingAngle={2}
                    dataKey="value"
                    strokeWidth={0}
                  >
                    {data.map((entry, i) => (
                      <Cell key={i} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    content={<CustomTooltip />}
                    cursor={false}
                  />
                </PieChart>
              </ResponsiveContainer>
              <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                <span className="text-2xl font-bold text-white">{stats.critical_count}</span>
                <span className="text-[10px] text-slate-500 uppercase tracking-wider">Critical</span>
              </div>
            </div>

            <div className="flex-1 space-y-2.5">
              {data.map((d) => (
                <div key={d.name} className="flex items-center justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full flex-shrink-0" style={{ backgroundColor: d.color }} />
                    <span className="text-xs text-slate-400">{d.name}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-16 h-1.5 rounded-full bg-white/[0.05] overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all duration-700"
                        style={{
                          width: `${(d.value / total) * 100}%`,
                          backgroundColor: d.color,
                        }}
                      />
                    </div>
                    <span className="text-xs font-medium text-slate-300 w-6 text-right">{d.value}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

export function TypeDistributionChart({ stats }: { stats: DashboardStats }) {
  const data = stats.type_distribution.map((t) => ({
    name: identityTypeLabels[t.type] ?? t.type,
    count: t.count,
    avg_risk: Math.round(t.avg_risk),
  }));

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.4 }}>
      <Card>
        <CardHeader>
          <CardTitle>Identity Types</CardTitle>
          <span className="text-xs text-slate-500">by count & avg risk</span>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={160}>
            <BarChart data={data} barGap={4}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" vertical={false} />
              <XAxis
                dataKey="name"
                tick={{ fill: "#64748b", fontSize: 10 }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                tick={{ fill: "#64748b", fontSize: 10 }}
                axisLine={false}
                tickLine={false}
                width={24}
              />
              <Tooltip content={<CustomTooltip />} cursor={{ fill: "rgba(255,255,255,0.03)" }} />
              <Bar dataKey="count" name="Count" radius={[3, 3, 0, 0]}>
                {data.map((_, i) => (
                  <Cell key={i} fill={TYPE_COLORS[i % TYPE_COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </motion.div>
  );
}
