import { cn } from "../../utils/risk";

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  icon?: React.ReactNode;
}

export function Input({ icon, className, ...props }: InputProps) {
  if (icon) {
    return (
      <div className="relative flex items-center">
        <span className="absolute left-3 text-slate-500">{icon}</span>
        <input
          {...props}
          className={cn(
            "w-full rounded-lg bg-white/[0.04] border border-white/[0.08]",
            "pl-9 pr-3 py-2 text-sm text-slate-200 placeholder-slate-500",
            "focus:outline-none focus:ring-1 focus:ring-indigo-500/50 focus:border-indigo-500/50",
            "transition-colors duration-150",
            className
          )}
        />
      </div>
    );
  }

  return (
    <input
      {...props}
      className={cn(
        "w-full rounded-lg bg-white/[0.04] border border-white/[0.08]",
        "px-3 py-2 text-sm text-slate-200 placeholder-slate-500",
        "focus:outline-none focus:ring-1 focus:ring-indigo-500/50 focus:border-indigo-500/50",
        "transition-colors duration-150",
        className
      )}
    />
  );
}
