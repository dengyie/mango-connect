import React, { useMemo, useRef, useState } from "react";
import { AppShell } from "../layout/AppShell";
import { PageHeader, type PageHeaderAction } from "../components/awesome-ui/PageHeader";
import { FilterToolbar, type FilterChip } from "../components/awesome-ui/FilterToolbar";
import EventLogTable, { type LogEntry } from "../components/awesome-ui/EventLogTable";
import { SideDrawer } from "../components/awesome-ui/SideDrawer";
import { CodeBlock } from "../components/awesome-ui/CodeBlock";
import { Pagination } from "../components/awesome-ui/Pagination";
import { EmptyState } from "../components/awesome-ui/EmptyState";
import { Tag } from "../components/awesome-ui/Tag";
import { fmtTs } from "../lib/format";
import type { AuditEntry, PageBootstrap } from "../types/bootstrap";

export interface AuditPageProps {
  data: Extract<PageBootstrap, { page: "audit" }>;
}

const PAGE_SIZE = 25;

const TYPE_LABEL: Record<string, string> = {
  user: "用户管理",
  token: "订阅令牌",
  password: "密码安全",
  auth: "认证事件",
};

function entryCategory(action: string): string {
  const prefix = String(action || "").split(".")[0] || "other";
  return TYPE_LABEL[prefix] || prefix;
}

function splitFormattedTs(ts: number): { date: string; time: string } {
  const full = fmtTs(ts);
  if (full === "—") return { date: "—", time: "" };
  const parts = full.split(" ");
  return { date: parts[0] || full, time: parts[1] || "" };
}

export const AuditPage: React.FC<AuditPageProps> = ({ data }) => {
  const [query, setQuery] = useState<string>(data.q || "");
  const [categoryFilter, setCategoryFilter] = useState<string>("全部");
  const [page, setPage] = useState<number>(1);
  const [selectedEntry, setSelectedEntry] = useState<AuditEntry | null>(null);
  const searchFormRef = useRef<HTMLFormElement | null>(null);

  const exportUrl = useMemo(() => {
    const activeQ = query.trim() || data.q.trim();
    return `/admin/audit/export${activeQ ? `?q=${encodeURIComponent(activeQ)}` : ""}`;
  }, [query, data.q]);

  const filteredEntries = useMemo(() => {
    const term = query.trim().toLowerCase();
    return data.entries.filter((e) => {
      if (categoryFilter !== "全部") {
        const prefix = String(e.action || "").split(".")[0];
        if (prefix !== categoryFilter) return false;
      }
      if (!term) return true;
      const detailText = e.detail ? JSON.stringify(e.detail).toLowerCase() : "";
      return (
        e.actor.toLowerCase().includes(term) ||
        e.action.toLowerCase().includes(term) ||
        e.target.toLowerCase().includes(term) ||
        e.ip.toLowerCase().includes(term) ||
        detailText.includes(term)
      );
    });
  }, [data.entries, query, categoryFilter]);

  const pageCount = Math.max(1, Math.ceil(filteredEntries.length / PAGE_SIZE));
  const safePage = Math.min(page, pageCount);

  const pagedEntries = useMemo(() => {
    const start = (safePage - 1) * PAGE_SIZE;
    return filteredEntries.slice(start, start + PAGE_SIZE);
  }, [filteredEntries, safePage]);

  const rawById = useMemo(() => {
    const map = new Map<string, AuditEntry>();
    pagedEntries.forEach((e, idx) => {
      map.set(`${safePage}-${idx}-${e.at}-${e.action}`, e);
    });
    return map;
  }, [pagedEntries, safePage]);

  const logEntries = useMemo<LogEntry[]>(
    () =>
      pagedEntries.map((e, idx) => {
        const { date, time } = splitFormattedTs(e.at);
        const detailSummary =
          e.detail && Object.keys(e.detail).length > 0
            ? JSON.stringify(e.detail)
            : "—";
        return {
          id: `${safePage}-${idx}-${e.at}-${e.action}`,
          type: entryCategory(e.action),
          date,
          time,
          source: e.actor || "system",
          role: e.ip || "—",
          action: e.action,
          targets: e.target || "—",
          details: detailSummary,
          muted: safePage > 1 || idx >= 20,
        };
      }),
    [pagedEntries, safePage]
  );

  const chips = useMemo<FilterChip[]>(() => {
    const list: FilterChip[] = [];
    if (categoryFilter !== "全部") {
      list.push({
        label: "类别",
        value: TYPE_LABEL[categoryFilter] || categoryFilter,
        valueTone: "indigo",
        removable: true,
      });
    }
    return list;
  }, [categoryFilter]);

  const headerActions: PageHeaderAction[] = [
    { label: "用户管理", variant: "secondary", icon: "users" },
    { label: "导出 CSV", variant: "primary", icon: "download" },
  ];

  const handleHeaderAction = (action: PageHeaderAction) => {
    if (action.label === "用户管理") {
      window.location.assign("/admin");
      return;
    }
    window.location.assign(exportUrl);
  };

  return (
    <AppShell role={data.role} active="audit" logoutCsrf={data.logoutCsrf}>
      <div className="space-y-6">
        <PageHeader
          title="审计流水"
          description="管理员与账号安全操作记录（append-only），最近 500 条；不含任何口令或 token 明文。"
          actions={headerActions}
          onAction={handleHeaderAction}
        />

        <form
          ref={searchFormRef}
          method="get"
          action="/admin/audit"
          onSubmit={(e) => {
            if (!searchFormRef.current) e.preventDefault();
          }}
        >
          <input type="hidden" name="q" value={query} />
          <FilterToolbar
            chips={chips}
            searchValue={query}
            searchPlaceholder="按用户名 / 动作 / 对象 / IP 过滤"
            actionLabel="过滤"
            onChipRemove={() => {
              setCategoryFilter("全部");
              setPage(1);
            }}
            onSearch={(val) => {
              setQuery(val);
              setPage(1);
            }}
            onAction={() => searchFormRef.current?.submit()}
            className="!border-[var(--line)] !bg-[var(--paper-raised)]"
          />
        </form>

        {filteredEntries.length === 0 ? (
          <div className="rounded-2xl border border-[var(--line)] bg-[var(--paper-raised)]">
            <EmptyState
              icon="history"
              title="暂无记录"
              description={query || categoryFilter !== "全部" ? "没有匹配的审计条目" : "还没有任何管理操作"}
              actionLabel={query || categoryFilter !== "全部" ? "清除筛选" : undefined}
              onAction={() => {
                setQuery("");
                setCategoryFilter("全部");
                setPage(1);
              }}
            />
          </div>
        ) : (
          <div className="space-y-4">
            <EventLogTable
              title="安全与管理事件"
              description={`共 ${filteredEntries.length} 条记录，点击任意行查看结构化 JSON 明细。`}
              filters={["全部", "user", "token", "password"]}
              dateRangeLabel="最近 500 条"
              exportLabel="导出 CSV"
              columnLabels={["类别", "时间", "操作者 / IP", "动作", "对象", "明细"]}
              entries={logEntries}
              onFilterSelect={(f) => {
                setCategoryFilter(f);
                setPage(1);
              }}
              onExport={() => window.location.assign(exportUrl)}
              onEntryClick={(entry) => {
                const raw = rawById.get(entry.id);
                if (raw) setSelectedEntry(raw);
              }}
              className="!border-[var(--line)] !bg-[var(--paper-raised)]"
            />

            {pageCount > 1 && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--line)] bg-[var(--paper-raised)] px-4 py-3">
                <span className="text-xs text-[var(--ink-3)]">
                  第 {safePage} / {pageCount} 页（共 {filteredEntries.length} 条）
                </span>
                <Pagination
                  page={safePage}
                  pageCount={pageCount}
                  onChange={(next) => setPage(next)}
                />
              </div>
            )}
          </div>
        )}
      </div>

      <SideDrawer
        isOpen={Boolean(selectedEntry)}
        onClose={() => setSelectedEntry(null)}
        title="审计条目详情"
        description={
          selectedEntry
            ? `${fmtTs(selectedEntry.at)} · ${selectedEntry.actor || "system"}`
            : undefined
        }
        size="md"
      >
        {selectedEntry && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 rounded-xl border border-[var(--line)] bg-[var(--paper)] p-3 text-xs">
              <div>
                <span className="block text-[11px] text-[var(--ink-3)]">操作者</span>
                <span className="font-semibold text-[var(--ink)]">
                  {selectedEntry.actor || "—"}
                </span>
              </div>
              <div>
                <span className="block text-[11px] text-[var(--ink-3)]">来源 IP</span>
                <span className="font-mono text-[var(--ink)]">
                  {selectedEntry.ip || "—"}
                </span>
              </div>
              <div>
                <span className="block text-[11px] text-[var(--ink-3)]">动作</span>
                <Tag tone="indigo" size="sm" label={selectedEntry.action} />
              </div>
              <div>
                <span className="block text-[11px] text-[var(--ink-3)]">对象</span>
                <span className="font-semibold text-[var(--ink)]">
                  {selectedEntry.target || "—"}
                </span>
              </div>
            </div>

            <div>
              <p className="mb-2 text-xs font-semibold text-[var(--ink-2)]">
                完整事件载荷
              </p>
              <CodeBlock
                language="json"
                filename="audit-entry.json"
                code={JSON.stringify(selectedEntry, null, 2)}
                showCopy
              />
            </div>
          </div>
        )}
      </SideDrawer>
    </AppShell>
  );
};

export default AuditPage;
