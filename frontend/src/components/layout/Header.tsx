import { Bell, Search, RefreshCw } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { riskApi } from "../../services/api";
import { Button } from "../ui/Button";
import { Input } from "../ui/Input";

export function Header() {
  const [search, setSearch] = useState("");
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const refresh = useMutation({
    mutationFn: riskApi.refreshAll,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["identities"] });
    },
  });

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (search.trim()) {
      navigate(`/identities?search=${encodeURIComponent(search.trim())}`);
    }
  };

  return (
    <header className="fixed top-0 right-0 left-[220px] z-30 h-16 flex items-center gap-4 px-6 border-b border-white/[0.06] bg-navy-950/80 backdrop-blur-xl">
      <form onSubmit={handleSearch} className="flex-1 max-w-md">
        <Input
          icon={<Search size={14} />}
          placeholder="Search identities, services, agents…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </form>

      <div className="flex items-center gap-2 ml-auto">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => refresh.mutate()}
          loading={refresh.isPending}
          title="Refresh all risk scores"
        >
          <RefreshCw size={14} />
          <span className="hidden sm:inline">Refresh Scores</span>
        </Button>

        <button className="relative p-2 rounded-lg text-slate-500 hover:text-slate-300 hover:bg-white/[0.04] transition-colors">
          <Bell size={16} />
          <span className="absolute top-1.5 right-1.5 w-1.5 h-1.5 bg-red-500 rounded-full" />
        </button>

        <div className="flex items-center gap-2 pl-3 ml-1 border-l border-white/[0.06]">
          <div className="w-7 h-7 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-xs font-semibold text-white">
            A
          </div>
          <div className="hidden md:block">
            <p className="text-xs font-medium text-slate-300">Admin</p>
            <p className="text-[10px] text-slate-600">admin@acme.com</p>
          </div>
        </div>
      </div>
    </header>
  );
}
