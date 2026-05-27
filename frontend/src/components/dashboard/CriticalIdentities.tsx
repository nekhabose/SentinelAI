import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, AlertTriangle } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "../ui/Card";
import { Badge } from "../ui/Badge";
import { RiskRing } from "../identities/RiskRing";
import {
  riskBgClasses,
  identityTypeIcons,
  identityTypeBgClasses,
  statusBgClasses,
} from "../../utils/risk";
import type { DashboardStats } from "../../types";

export function CriticalIdentities({ stats }: { stats: DashboardStats }) {
  const items = stats.top_critical;

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <AlertTriangle size={14} className="text-red-400" />
          <CardTitle>Critical Identities</CardTitle>
        </div>
        <Badge className="bg-red-500/10 text-red-400 border-red-500/20">
          {stats.critical_count} total
        </Badge>
      </CardHeader>
      <CardContent className="pt-0">
        {items.length === 0 ? (
          <p className="text-sm text-slate-600 text-center py-6">No critical identities 🎉</p>
        ) : (
          <div className="space-y-2">
            {items.map((item, i) => (
              <motion.div
                key={item.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.08 }}
              >
                <Link
                  to={`/identities/${item.id}`}
                  className="flex items-center gap-3 p-2.5 rounded-lg border border-transparent hover:border-white/[0.06] hover:bg-white/[0.03] transition-all group"
                >
                  <RiskRing
                    score={item.risk_score}
                    level={item.risk_level}
                    size={44}
                    strokeWidth={4}
                    showLabel={true}
                    animate={false}
                  />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-1.5 mb-0.5">
                      <span className="text-xs font-medium text-white truncate">{item.name}</span>
                    </div>
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <Badge className={identityTypeBgClasses[item.type]}>
                        {identityTypeIcons[item.type]} {item.type.replace("_", " ")}
                      </Badge>
                      <Badge className={statusBgClasses[item.status]}>
                        {item.status}
                      </Badge>
                      <Badge className={riskBgClasses[item.risk_level]}>
                        {item.risk_level}
                      </Badge>
                    </div>
                  </div>
                  <ArrowRight
                    size={14}
                    className="text-slate-600 opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0"
                  />
                </Link>
              </motion.div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
