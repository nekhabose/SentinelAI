import { motion, AnimatePresence } from "framer-motion";
import { ShieldAlert, ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";
import { Card, CardHeader, CardTitle, CardContent } from "../ui/Card";
import { Badge } from "../ui/Badge";
import { actionLabels, actionColors, formatDate } from "../../utils/risk";
import type { DashboardStats } from "../../types";

export function AlertFeed({ stats }: { stats: DashboardStats }) {
  const alerts = stats.recent_alerts.slice(0, 8);

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <ShieldAlert size={14} className="text-red-400" />
          <CardTitle>Recent Actions</CardTitle>
        </div>
        <span className="text-xs text-slate-500">{alerts.length} recent</span>
      </CardHeader>
      <CardContent className="pt-0">
        {alerts.length === 0 ? (
          <p className="text-sm text-slate-600 text-center py-6">No recent actions</p>
        ) : (
          <div className="space-y-1">
            <AnimatePresence initial={false}>
              {alerts.map((alert, i) => (
                <motion.div
                  key={alert.id}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.05 }}
                  className="flex items-center gap-3 py-2 px-2 rounded-lg hover:bg-white/[0.03] group transition-colors"
                >
                  <div className="w-1.5 h-1.5 rounded-full bg-indigo-500 flex-shrink-0" />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <Badge
                        className={actionColors[alert.action]}
                      >
                        {actionLabels[alert.action]}
                      </Badge>
                      {alert.risk_score_at && (
                        <span className="text-[10px] text-slate-600">
                          score: {Math.round(alert.risk_score_at)}
                        </span>
                      )}
                    </div>
                    <p className="text-[10px] text-slate-600 mt-0.5">
                      {formatDate(alert.triggered_at)}
                    </p>
                  </div>
                  <Link
                    to={`/identities/${alert.identity_id}`}
                    className="opacity-0 group-hover:opacity-100 transition-opacity"
                  >
                    <ArrowRight size={12} className="text-slate-500" />
                  </Link>
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
