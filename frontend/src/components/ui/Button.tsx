import { cn } from "../../utils/risk";
import { Loader2 } from "lucide-react";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger" | "warning";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
  children: React.ReactNode;
}

const variants = {
  primary:
    "bg-indigo-600 hover:bg-indigo-500 text-white border-indigo-500/50 shadow-indigo-500/20",
  secondary:
    "bg-white/5 hover:bg-white/10 text-slate-300 border-white/10",
  ghost:
    "bg-transparent hover:bg-white/5 text-slate-400 border-transparent",
  danger:
    "bg-red-600/80 hover:bg-red-500 text-white border-red-500/50 shadow-red-500/20",
  warning:
    "bg-amber-600/80 hover:bg-amber-500 text-white border-amber-500/50 shadow-amber-500/20",
};

const sizes = {
  sm: "px-2.5 py-1 text-xs gap-1.5",
  md: "px-3.5 py-1.5 text-sm gap-2",
  lg: "px-5 py-2.5 text-base gap-2.5",
};

export function Button({
  variant = "secondary",
  size = "md",
  loading,
  disabled,
  children,
  className,
  ...props
}: ButtonProps) {
  return (
    <button
      {...props}
      disabled={disabled || loading}
      className={cn(
        "inline-flex items-center justify-center rounded-lg border font-medium transition-all duration-150",
        "disabled:opacity-40 disabled:cursor-not-allowed",
        "shadow-sm",
        variants[variant],
        sizes[size],
        className
      )}
    >
      {loading && <Loader2 className="animate-spin" size={14} />}
      {children}
    </button>
  );
}
