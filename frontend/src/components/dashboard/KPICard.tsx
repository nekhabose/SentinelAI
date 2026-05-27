import { motion } from "framer-motion";
import { cn } from "../../utils/risk";

interface KPICardProps {
  title: string;
  value: number | string;
  subtitle?: string;
  icon: React.ReactNode;
  trend?: { value: number; label: string };
  color?: "indigo" | "red" | "amber" | "green" | "cyan";
  delay?: number;
}

const colorMap = {
  indigo: {
    icon: "text-indigo-400 bg-indigo-500/10 border-indigo-500/20",
    value: "text-white",
    glow: "from-indigo-600/10",
  },
  red: {
    icon: "text-red-400 bg-red-500/10 border-red-500/20",
    value: "text-red-300",
    glow: "from-red-600/10",
  },
  amber: {
    icon: "text-amber-400 bg-amber-500/10 border-amber-500/20",
    value: "text-amber-300",
    glow: "from-amber-600/10",
  },
  green: {
    icon: "text-green-400 bg-green-500/10 border-green-500/20",
    value: "text-green-300",
    glow: "from-green-600/10",
  },
  cyan: {
    icon: "text-cyan-400 bg-cyan-500/10 border-cyan-500/20",
    value: "text-cyan-300",
    glow: "from-cyan-600/10",
  },
};

export function KPICard({
  title,
  value,
  subtitle,
  icon,
  trend,
  color = "indigo",
  delay = 0,
}: KPICardProps) {
  const c = colorMap[color];

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay }}
      className="relative rounded-xl border border-white/[0.06] bg-white/[0.02] p-5 overflow-hidden hover:border-white/10 transition-all duration-200 group"
    >
      {/* Background gradient */}
      <div className={cn("absolute inset-0 opacity-0 group-hover:opacity-100 bg-gradient-to-br transition-opacity duration-300", c.glow, "to-transparent")} />

      <div className="relative flex items-start justify-between">
        <div>
          <p className="text-xs font-medium text-slate-500 uppercase tracking-widest mb-3">
            {title}
          </p>
          <p className={cn("text-3xl font-bold tabular-nums leading-none", c.value)}>
            {value}
          </p>
          {subtitle && (
            <p className="text-xs text-slate-500 mt-1.5">{subtitle}</p>
          )}
          {trend && (
            <div className="flex items-center gap-1 mt-2">
              <span className={cn("text-xs font-medium", trend.value > 0 ? "text-red-400" : "text-green-400")}>
                {trend.value > 0 ? "+" : ""}{trend.value}
              </span>
              <span className="text-xs text-slate-600">{trend.label}</span>
            </div>
          )}
        </div>
        <div className={cn("flex items-center justify-center w-10 h-10 rounded-xl border", c.icon)}>
          {icon}
        </div>
      </div>
    </motion.div>
  );
}
