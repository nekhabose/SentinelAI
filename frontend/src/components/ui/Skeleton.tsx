import { cn } from "../../utils/risk";

export function Skeleton({ className }: { className?: string }) {
  return (
    <div
      className={cn(
        "animate-pulse rounded-md bg-white/[0.05]",
        className
      )}
    />
  );
}
