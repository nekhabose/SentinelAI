import { Filter, X } from "lucide-react";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import {
  riskBgClasses,
  identityTypeBgClasses,
  cn,
} from "../../utils/risk";
import type { IdentityFilters, RiskLevel, IdentityType } from "../../types";

interface FilterBarProps {
  filters: IdentityFilters;
  onChange: (filters: IdentityFilters) => void;
}

const RISK_LEVELS: RiskLevel[] = ["critical", "high", "medium", "low"];
const IDENTITY_TYPES: IdentityType[] = [
  "human", "service_account", "api_key", "ai_agent", "oauth_client",
];
const STATUSES = ["active", "suspended", "pending_review", "revoked"];

function FilterChip({
  label,
  active,
  className,
  onClick,
}: {
  label: string;
  active: boolean;
  className?: string;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs border transition-all duration-150 font-medium",
        active ? className : "bg-white/[0.03] border-white/[0.06] text-slate-500 hover:border-white/10 hover:text-slate-400"
      )}
    >
      {label}
      {active && <X size={10} />}
    </button>
  );
}

export function FilterBar({ filters, onChange }: FilterBarProps) {
  const toggle = <T extends string>(key: keyof IdentityFilters, value: T) => {
    const current = (filters[key] as T[]) ?? [];
    const next = current.includes(value)
      ? current.filter((v) => v !== value)
      : [...current, value];
    onChange({ ...filters, [key]: next });
  };

  const hasActiveFilters =
    filters.risk_level.length > 0 ||
    filters.type.length > 0 ||
    filters.status.length > 0;

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-xs text-slate-500">
          <Filter size={12} />
          <span>Filters</span>
        </div>
        {hasActiveFilters && (
          <Button
            size="sm"
            variant="ghost"
            onClick={() => onChange({ ...filters, risk_level: [], type: [], status: [] })}
          >
            <X size={10} />
            Clear all
          </Button>
        )}
      </div>

      {/* Risk levels */}
      <div className="space-y-1.5">
        <p className="text-[10px] text-slate-600 uppercase tracking-widest font-medium">Risk Level</p>
        <div className="flex flex-wrap gap-1.5">
          {RISK_LEVELS.map((level) => (
            <FilterChip
              key={level}
              label={level.charAt(0).toUpperCase() + level.slice(1)}
              active={filters.risk_level.includes(level)}
              className={riskBgClasses[level]}
              onClick={() => toggle("risk_level", level)}
            />
          ))}
        </div>
      </div>

      {/* Identity types */}
      <div className="space-y-1.5">
        <p className="text-[10px] text-slate-600 uppercase tracking-widest font-medium">Type</p>
        <div className="flex flex-wrap gap-1.5">
          {IDENTITY_TYPES.map((type) => (
            <FilterChip
              key={type}
              label={type.replace("_", " ")}
              active={filters.type.includes(type)}
              className={identityTypeBgClasses[type]}
              onClick={() => toggle("type", type)}
            />
          ))}
        </div>
      </div>

      {/* Status */}
      <div className="space-y-1.5">
        <p className="text-[10px] text-slate-600 uppercase tracking-widest font-medium">Status</p>
        <div className="flex flex-wrap gap-1.5">
          {STATUSES.map((status) => (
            <FilterChip
              key={status}
              label={status.replace("_", " ")}
              active={filters.status.includes(status as never)}
              className="bg-slate-500/10 text-slate-400 border-slate-500/20"
              onClick={() => toggle("status", status as never)}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
