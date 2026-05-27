import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Search, ChevronLeft, ChevronRight } from "lucide-react";
import { identitiesApi, remediationApi } from "../services/api";
import { IdentityTable } from "../components/identities/IdentityTable";
import { FilterBar } from "../components/identities/FilterBar";
import { Input } from "../components/ui/Input";
import { Button } from "../components/ui/Button";
import { Card, CardContent } from "../components/ui/Card";
import type { IdentityFilters } from "../types";

const DEFAULT_FILTERS: IdentityFilters = {
  type: [],
  source: [],
  status: [],
  risk_level: [],
  search: "",
};

export function Identities() {
  const [searchParams, setSearchParams] = useSearchParams();
  const queryClient = useQueryClient();

  const [page, setPage] = useState(1);
  const [sort, setSort] = useState<{ by: string; dir: "asc" | "desc" }>({ by: "risk_score", dir: "desc" });
  const [filters, setFilters] = useState<IdentityFilters>({
    ...DEFAULT_FILTERS,
    search: searchParams.get("search") ?? "",
  });

  // Sync URL search param into filter state
  useEffect(() => {
    const s = searchParams.get("search");
    if (s) setFilters((f) => ({ ...f, search: s }));
  }, [searchParams]);

  const { data, isLoading } = useQuery({
    queryKey: ["identities", page, sort, filters],
    queryFn: () =>
      identitiesApi.list({
        page,
        page_size: 20,
        sort_by: sort.by,
        sort_dir: sort.dir,
        type: filters.type.length ? filters.type : undefined,
        status: filters.status.length ? filters.status : undefined,
        risk_level: filters.risk_level.length ? filters.risk_level : undefined,
        search: filters.search || undefined,
      }),
    placeholderData: (prev) => prev,
  });

  const suspend = useMutation({
    mutationFn: (id: string) => remediationApi.apply(id, "suspend"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["identities"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  const handleSort = (col: string) => {
    setSort((s) => {
      const dir: "asc" | "desc" = s.by === col && s.dir === "desc" ? "asc" : "desc";
      return { by: col, dir };
    });
    setPage(1);
  };

  const handleFilterChange = (f: IdentityFilters) => {
    setFilters(f);
    setPage(1);
    if (f.search) {
      setSearchParams({ search: f.search });
    } else {
      setSearchParams({});
    }
  };

  const total = data?.total ?? 0;
  const totalPages = data?.total_pages ?? 1;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold text-white tracking-tight">Identities</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          {total > 0 ? `${total} identities` : "Loading…"} · sorted by risk score
        </p>
      </div>

      <div className="flex gap-5">
        {/* Filter sidebar */}
        <div className="w-56 flex-shrink-0 space-y-4">
          <Card>
            <CardContent className="pt-4 pb-4">
              <Input
                icon={<Search size={13} />}
                placeholder="Search…"
                value={filters.search}
                onChange={(e) => handleFilterChange({ ...filters, search: e.target.value })}
              />
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4 pb-4">
              <FilterBar filters={filters} onChange={handleFilterChange} />
            </CardContent>
          </Card>
        </div>

        {/* Table area */}
        <div className="flex-1 min-w-0 space-y-3">
          <IdentityTable
            identities={data?.items ?? []}
            loading={isLoading}
            sort={sort}
            onSort={handleSort}
            onSuspend={(id) => suspend.mutate(id)}
          />

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between px-1">
              <p className="text-xs text-slate-500">
                Page {page} of {totalPages} · {total} total
              </p>
              <div className="flex items-center gap-2">
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                >
                  <ChevronLeft size={14} />
                  Prev
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                  <ChevronRight size={14} />
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
