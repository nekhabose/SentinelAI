import { cn } from "../../utils/risk";

interface BadgeProps {
  children: React.ReactNode;
  className?: string;
  variant?: "default" | "outline";
}

export function Badge({ children, className, variant = "default" }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium border",
        variant === "outline" && "bg-transparent border-current",
        className
      )}
    >
      {children}
    </span>
  );
}
