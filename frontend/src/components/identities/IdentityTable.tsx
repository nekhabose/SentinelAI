import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ChevronUp,
  ChevronDown,
  ChevronsUpDown,
  Eye,
  PauseCircle,
  ShieldOff,
} from "lucide-react";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { Skeleton } from "../ui/Skeleton";
import { RiskRing } from "./RiskRing";
import {
  riskBgClasses,
  identityTypeIcons,
  identityTypeBgClasses,
  sourceBgClasses,
  sourceLabels,
  statusBgClasses,
  formatDate,
  cn,
} from "../../utils/risk";
import type { Identity } from "../../types";

interface SortState {
  by: string;
  dir: "asc" | "desc";
}

interface IdentityTableProps {
  identities: Identity[];
  loading?: boolean;
  sort: SortState;
  onSort: (col: string) => void;
  onSuspend?: (id: string) => void;
}

function SortIcon({ col, sort }: { col: string; sort: SortState }) {
  if (sort.by !== col) return <ChevronsUpDown size={12} className="text-slate-600" />;
  return sort.dir === "desc"
    ? <ChevronDown size={12} className="text-indigo-400" />
    : <ChevronUp size={12} className="text-indigo-400" />;
}

const COL_HEADERS: Array<{ key: string; label: string; sortable?: boolean; className?: string }> = [
  { key: "display_name", label: "Identity", sortable: true },
  { key: "type", label: "Type", sortable: true },
  { key: "source", label: "Source" },
  { key: "risk_score", label: "Risk Score", sortable: true, className: "text-center" },
  { key: "status", label: "Status" },
  { key: "last_active_at", label: "Last Active", sortable: true },
  { key: "actions", label: "" },
];

function SkeletonRow() {
  return (
    <tr>
      {[...Array(7)].map((_, i) => (
        <td key={i} className="px-4 py-3">
          <Skeleton className="h-4 w-full" />
        </td>
      ))}
    </tr>
  );
}

export function IdentityTable({
  identities,
  loading,
  sort,
  onSort,
  onSuspend,
}: IdentityTableProps) {
  return (
    <div className="overflow-x-auto rounded-xl border border-white/[0.06]">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-white/[0.06] bg-white/[0.02]">
            {COL_HEADERS.map(({ key, label, sortable, className }) => (
              <th
                key={key}
                className={cn(
                  "px-4 py-3 text-left text-[11px] font-semibold text-slate-500 uppercase tracking-widest whitespace-nowrap select-none",
                  sortable && "cursor-pointer hover:text-slate-300 transition-colors",
                  className
                )}
                onClick={() => sortable && onSort(key)}
              >
                <div className="flex items-center gap-1">
                  {label}
                  {sortable && <SortIcon col={key} sort={sort} />}
                </div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {loading
            ? [...Array(8)].map((_, i) => <SkeletonRow key={i} />)
            : identities.map((identity, i) => (
                <motion.tr
                  key={identity.id}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: i * 0.02 }}
                  className="border-b border-white/[0.04] hover:bg-white/[0.02] transition-colors group"
                >
                  {/* Identity name */}
                  <td className="px-4 py-3">
                    <Link
                      to={`/identities/${identity.id}`}
                      className="flex items-center gap-2.5 hover:text-indigo-400 transition-colors"
                    >
                      <div className="flex items-center justify-center w-7 h-7 rounded-md bg-white/[0.04] text-base flex-shrink-0">
                        {identityTypeIcons[identity.type]}
                      </div>
                      <div className="min-w-0">
                        <p className="font-medium text-slate-200 truncate max-w-[180px]">
                          {identity.display_name}
                        </p>
                        <p className="text-[10px] text-slate-600 font-mono truncate max-w-[180px]">
                          {identity.name}
                        </p>
                      </div>
                    </Link>
                  </td>

                  {/* Type */}
                  <td className="px-4 py-3">
                    <Badge className={identityTypeBgClasses[identity.type]}>
                      {identity.type.replace("_", " ")}
                    </Badge>
                  </td>

                  {/* Source */}
                  <td className="px-4 py-3">
                    <Badge className={cn("text-[10px]", sourceBgClasses[identity.source])}>
                      {sourceLabels[identity.source] ?? identity.source}
                    </Badge>
                  </td>

                  {/* Risk Score */}
                  <td className="px-4 py-3">
                    <div className="flex items-center justify-center gap-3">
                      <RiskRing
                        score={identity.risk_score}
                        level={identity.risk_level}
                        size={38}
                        strokeWidth={3}
                        showLabel={true}
                        animate={false}
                      />
                      <div className="hidden xl:block w-16">
                        <div className="h-1 rounded-full bg-white/[0.05] overflow-hidden">
                          <div
                            className="h-full rounded-full"
                            style={{
                              width: `${identity.risk_score}%`,
                              backgroundColor:
                                identity.risk_score >= 80
                                  ? "#ef4444"
                                  : identity.risk_score >= 60
                                  ? "#f97316"
                                  : identity.risk_score >= 40
                                  ? "#eab308"
                                  : "#22c55e",
                            }}
                          />
                        </div>
                        <Badge className={cn("mt-1 text-[9px]", riskBgClasses[identity.risk_level])}>
                          {identity.risk_level}
                        </Badge>
                      </div>
                    </div>
                  </td>

                  {/* Status */}
                  <td className="px-4 py-3">
                    <Badge className={cn("capitalize", statusBgClasses[identity.status])}>
                      {identity.status.replace("_", " ")}
                    </Badge>
                  </td>

                  {/* Last active */}
                  <td className="px-4 py-3 text-xs text-slate-500 font-mono">
                    {formatDate(identity.last_active_at)}
                  </td>

                  {/* Actions */}
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                      <Link to={`/identities/${identity.id}`} className="inline-flex items-center justify-center rounded-lg px-2.5 py-1 text-xs gap-1.5 bg-transparent hover:bg-white/5 text-slate-400 border border-transparent transition-all duration-150">
                        <Eye size={12} />
                      </Link>
                      {identity.status === "active" && (
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => onSuspend?.(identity.id)}
                          title="Suspend"
                        >
                          <PauseCircle size={12} className="text-orange-400" />
                        </Button>
                      )}
                    </div>
                  </td>
                </motion.tr>
              ))}

          {!loading && identities.length === 0 && (
            <tr>
              <td colSpan={7} className="px-4 py-16 text-center">
                <ShieldOff size={32} className="mx-auto text-slate-700 mb-3" />
                <p className="text-slate-500 text-sm">No identities found</p>
                <p className="text-slate-600 text-xs mt-1">Try adjusting your filters</p>
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
