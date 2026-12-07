import React, { useMemo, useRef, useState } from "react";
import { AppShell } from "../layout/AppShell";
import { PageHeader, type PageHeaderAction } from "../components/awesome-ui/PageHeader";
import { AlertBanner } from "../components/awesome-ui/AlertBanner";
import { StatCard } from "../components/awesome-ui/StatCard";
import StatusCountTabs, { type StatusCountTab } from "../components/awesome-ui/StatusCountTabs";
import { FilterToolbar, type FilterChip } from "../components/awesome-ui/FilterToolbar";
import { Tag, type TagTone } from "../components/awesome-ui/Tag";
import { Pagination } from "../components/awesome-ui/Pagination";
import { Accordion } from "../components/awesome-ui/Accordion";
import { SideDrawer } from "../components/awesome-ui/SideDrawer";
import { FormField } from "../components/awesome-ui/FormField";
import { ConfirmDialog } from "../components/awesome-ui/ConfirmDialog";
import { EmptyState } from "../components/awesome-ui/EmptyState";
import { UiIcon } from "../components/awesome-ui/UiIcon";
import { fmtBytes, fmtDate, fmtTs } from "../lib/format";
import type { AdminUserRow, PageBootstrap } from "../types/bootstrap";

export interface AdminPageProps {
  data: Extract<PageBootstrap, { page: "admin" }>;
}

type StatusBucket = "all" | "active" | "warning" | "disabled";

type AdminActionType =
  | "set-quota"
  | "set-expire"
  | "set-email"
  | "reset-password"
  | "regen-token"
  | "disable"
  | "enable";

interface PendingAction {
  user: AdminUserRow;
  action: AdminActionType;
  value: string;
}

const PAGE_SIZE = 20;

const ACTION_OPTIONS: {
  value: AdminActionType;
  label: string;
  placeholder: string;
  noValue?: boolean;
  danger?: boolean;
}[] = [
  { value: "set-quota", label: "设配额 (GB)", placeholder: "输入 GB 数值（0 为不限）" },
  { value: "set-expire", label: "设到期 (天数)", placeholder: "输入有效天数（0 为不限）" },
  { value: "set-email", label: "设提醒邮箱", placeholder: "输入邮箱地址（留空则清除）" },
  { value: "reset-password", label: "重置密码", placeholder: "输入新密码（至少 8 位）", danger: true },
  { value: "regen-token", label: "重发订阅", placeholder: "无需填写参数", noValue: true, danger: true },
  { value: "disable", label: "停用账号", placeholder: "无需填写参数", noValue: true, danger: true },
  { value: "enable", label: "启用账号", placeholder: "无需填写参数", noValue: true },
];

const ACTION_LABEL: Record<AdminActionType, string> = {
  "set-quota": "设配额 (GB)",
  "set-expire": "设到期 (天数)",
  "set-email": "设提醒邮箱",
  "reset-password": "重置密码",
  "regen-token": "重发订阅",
  disable: "停用账号",
  enable: "启用账号",
};

const DANGER_ACTIONS = new Set<AdminActionType>(["disable", "regen-token", "reset-password"]);

function classifyUserStatus(
  u: AdminUserRow,
  nowSec: number
): { bucket: Exclude<StatusBucket, "all">; label: string; tone: TagTone } {
  if (u.status === "disabled") {
    return { bucket: "disabled", label: "停用", tone: "rose" };
  }
  if (u.expireTs > 0 && nowSec >= u.expireTs) {
    return { bucket: "warning", label: "已到期", tone: "amber" };
  }
  if (u.quotaBytes > 0 && u.usedBytes >= u.quotaBytes) {
    return { bucket: "warning", label: "超限", tone: "amber" };
  }
  return { bucket: "active", label: "正常", tone: "emerald" };
}

function getQuotaMetrics(u: AdminUserRow) {
  const pct =
    u.quotaBytes > 0 ? Math.min(100, Math.max(0, (u.usedBytes / u.quotaBytes) * 100)) : 0;
  const meterColor =
    pct >= 100
      ? "bg-[var(--bad)]"
      : pct >= 85
        ? "bg-[var(--warn)]"
        : "bg-[var(--accent)]";
  return { pct, meterColor };
}

export const AdminPage: React.FC<AdminPageProps> = ({ data }) => {
  const [query, setQuery] = useState<string>(data.q || "");
  const [statusFilter, setStatusFilter] = useState<StatusBucket>("all");
  const [page, setPage] = useState<number>(1);
  const [createOpen, setCreateOpen] = useState<boolean>(false);

  const [managedUser, setManagedUser] = useState<AdminUserRow | null>(null);
  const [manageAction, setManageAction] = useState<AdminActionType>("set-quota");
  const [manageValue, setManageValue] = useState<string>("");
  const [pendingAction, setPendingAction] = useState<PendingAction | null>(null);

  const searchFormRef = useRef<HTMLFormElement | null>(null);
  const actionFormRef = useRef<HTMLFormElement | null>(null);
  const [nowSec] = useState<number>(() => Math.floor(Date.now() / 1000));

  const statusCounts = useMemo(() => {
    const counts = { all: data.users.length, active: 0, warning: 0, disabled: 0 };
    for (const u of data.users) {
      const { bucket } = classifyUserStatus(u, nowSec);
      counts[bucket] += 1;
    }
    return counts;
  }, [data.users, nowSec]);

  const queryFiltered = useMemo(() => {
    const term = query.trim().toLowerCase();
    if (!term) return data.users;
    return data.users.filter(
      (u) =>
        u.username.toLowerCase().includes(term) ||
        u.email.toLowerCase().includes(term) ||
        u.notes.toLowerCase().includes(term) ||
        u.id.toLowerCase().includes(term)
    );
  }, [data.users, query]);

  const filteredUsers = useMemo(() => {
    if (statusFilter === "all") return queryFiltered;
    return queryFiltered.filter((u) => classifyUserStatus(u, nowSec).bucket === statusFilter);
  }, [queryFiltered, statusFilter, nowSec]);

  const pageCount = Math.max(1, Math.ceil(filteredUsers.length / PAGE_SIZE));
  const safePage = Math.min(page, pageCount);
  const pagedUsers = useMemo(() => {
    const start = (safePage - 1) * PAGE_SIZE;
    return filteredUsers.slice(start, start + PAGE_SIZE);
  }, [filteredUsers, safePage]);

  const statusTabs: StatusCountTab[] = useMemo(
    () => [
      { id: "all", label: "全部", count: statusCounts.all },
      { id: "active", label: "正常", count: statusCounts.active },
      { id: "warning", label: "到期/超限", count: statusCounts.warning },
      { id: "disabled", label: "停用", count: statusCounts.disabled },
    ],
    [statusCounts]
  );

  const toolbarChips = useMemo<FilterChip[]>(() => {
    const chips: FilterChip[] = [];
    if (statusFilter !== "all") {
      const labelMap: Record<Exclude<StatusBucket, "all">, string> = {
        active: "正常",
        warning: "到期/超限",
        disabled: "停用",
      };
      chips.push({
        label: "状态",
        value: labelMap[statusFilter],
        valueTone: statusFilter === "disabled" ? "rose" : statusFilter === "warning" ? "amber" : "emerald",
        removable: true,
      });
    }
    return chips;
  }, [statusFilter]);

  const headerActions: PageHeaderAction[] = [
    { label: "审计流水", variant: "secondary", icon: "history" },
    { label: "+ 新建用户", variant: "primary", icon: "plus" },
  ];

  const handleHeaderAction = (action: PageHeaderAction) => {
    if (action.label === "审计流水") {
      window.location.assign("/admin/audit");
      return;
    }
    setCreateOpen(true);
  };

  const openManageDrawer = (user: AdminUserRow) => {
    setManagedUser(user);
    setManageAction("set-quota");
    setManageValue("");
  };

  const handleConfirmAction = () => {
    if (!pendingAction) return;
    actionFormRef.current?.submit();
    setPendingAction(null);
  };

  const confirmTone =
    pendingAction && DANGER_ACTIONS.has(pendingAction.action) ? "danger" : "default";

  const confirmDescription = useMemo(() => {
    if (!pendingAction) return "";
    const actLabel = ACTION_LABEL[pendingAction.action];
    const isNoValue =
      pendingAction.action === "regen-token" ||
      pendingAction.action === "disable" ||
      pendingAction.action === "enable";
    if (isNoValue) {
      return `确定对用户「${pendingAction.user.username}」执行「${actLabel}」操作吗？`;
    }
    const displayVal =
      pendingAction.action === "reset-password"
        ? "（已输入新密码）"
        : pendingAction.value || "（空）";
    return `确定对用户「${pendingAction.user.username}」执行「${actLabel}」，参数：${displayVal}？`;
  }, [pendingAction]);

  const activeOptMeta = ACTION_OPTIONS.find((o) => o.value === manageAction);
  const noValueRequired = Boolean(activeOptMeta?.noValue);
  const managedStatus = managedUser ? classifyUserStatus(managedUser, nowSec) : null;
  const managedQuota = managedUser ? getQuotaMetrics(managedUser) : null;

  return (
    <AppShell role={data.role} active="admin" logoutCsrf={data.logoutCsrf}>
      <div className="space-y-6">
        <PageHeader
          title="用户与配额管理"
          description="受邀成员账号管理、月度流量配额控制、到期续期与订阅链接重置。"
          actions={headerActions}
          onAction={handleHeaderAction}
        />

        {(data.expiring.length > 0 || data.nearQuota.length > 0 || data.msg || data.err) && (
          <div className="space-y-3">
            {data.expiring.length > 0 && (
              <AlertBanner
                tone="warning"
                title="7 天内到期"
                description={`${data.expiring.map((u) => u.username).join("、")}（续期请点击对应行「管理」设置到期天数）`}
              />
            )}
            {data.nearQuota.length > 0 && (
              <AlertBanner
                tone="warning"
                title="流量已达 85%"
                description={`${data.nearQuota.map((u) => u.username).join("、")}（超额将自动停发订阅）`}
              />
            )}
            {data.msg && <AlertBanner tone="success" title="操作成功" description={data.msg} />}
            {data.err && <AlertBanner tone="danger" title="操作失败" description={data.err} />}
          </div>
        )}

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="用户总数"
            value={data.totalCount}
            icon="users"
            className="!border-[var(--line)] !bg-[var(--paper-raised)]"
          />
          <StatCard
            label="启用中"
            value={data.activeCount}
            icon="check-circle"
            className="!border-[var(--line)] !bg-[var(--paper-raised)]"
          />
          <StatCard
            label="7 天内到期"
            value={data.expiring.length}
            icon="clock"
            className="!border-[var(--line)] !bg-[var(--paper-raised)]"
          />
          <StatCard
            label="流量 ≥85%"
            value={data.nearQuota.length}
            icon="activity"
            className="!border-[var(--line)] !bg-[var(--paper-raised)]"
          />
        </div>

        <div>
          <StatusCountTabs
            tabs={statusTabs}
            value={statusFilter}
            onChange={(id) => {
              setStatusFilter(id as StatusBucket);
              setPage(1);
            }}
          />

          <section className="overflow-hidden rounded-b-2xl rounded-tr-2xl border border-[var(--line)] bg-[var(--paper-raised)] shadow-[var(--shadow)]">
            <div className="border-b border-[var(--line)] p-3 sm:p-4">
              <form
                ref={searchFormRef}
                method="get"
                action="/admin"
                onSubmit={(e) => {
                  if (!searchFormRef.current) e.preventDefault();
                }}
              >
                <input type="hidden" name="q" value={query} />
                <FilterToolbar
                  chips={toolbarChips}
                  searchValue={query}
                  searchPlaceholder="搜索用户名 / 邮箱 / 备注"
                  actionLabel="搜索"
                  actionIcon="search"
                  onChipRemove={() => {
                    setStatusFilter("all");
                    setPage(1);
                  }}
                  onSearch={(val) => {
                    setQuery(val);
                    setPage(1);
                  }}
                  onAction={() => searchFormRef.current?.submit()}
                  className="!border-0 !bg-transparent !p-0 !shadow-none"
                />
              </form>
            </div>

            {pagedUsers.length === 0 ? (
              <EmptyState
                icon="users"
                title={query || statusFilter !== "all" ? "没有匹配的用户" : "还没有用户"}
                description={
                  query || statusFilter !== "all"
                    ? "换个关键词或切换状态筛选试试"
                    : "点击右上角「+ 新建用户」创建第一个受邀账号"
                }
                actionLabel={!query && statusFilter === "all" ? "+ 新建用户" : "清除筛选"}
                onAction={() => {
                  if (!query && statusFilter === "all") {
                    setCreateOpen(true);
                  } else {
                    setQuery("");
                    setStatusFilter("all");
                    setPage(1);
                  }
                }}
              />
            ) : (
              <div className="table-wrap">
                <table className="w-full min-w-[780px] border-collapse text-left text-[13px]">
                  <thead>
                    <tr className="border-b border-[var(--line)] bg-[var(--paper)]/70 text-[11.5px] font-semibold tracking-wide text-[var(--ink-3)]">
                      <th className="px-4 py-3">用户</th>
                      <th className="px-3 py-3">状态</th>
                      <th className="px-3 py-3">本期用量</th>
                      <th className="px-3 py-3">到期</th>
                      <th className="px-3 py-3">最后拉取</th>
                      <th className="px-4 py-3 text-right">操作</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--line)]">
                    {pagedUsers.map((u) => {
                      const statusMeta = classifyUserStatus(u, nowSec);
                      const { pct, meterColor } = getQuotaMetrics(u);

                      return (
                        <tr
                          key={u.id}
                          className="transition-colors hover:bg-[var(--surface-2)]/45"
                        >
                          <td className="px-4 py-3.5 align-middle">
                            <div className="flex items-center gap-3">
                              <div
                                aria-hidden="true"
                                className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-[var(--accent-wash)] font-serif-display text-sm font-semibold uppercase text-[var(--accent-ink)]"
                              >
                                {u.username.slice(0, 1) || "?"}
                              </div>
                              <div className="min-w-0">
                                <div className="flex flex-wrap items-center gap-1.5">
                                  <strong className="text-[13.5px] font-semibold text-[var(--ink)]">
                                    {u.username}
                                  </strong>
                                  {u.role === "admin" && (
                                    <Tag tone="accent" size="sm" label="admin" />
                                  )}
                                </div>
                                {(u.email || u.notes) && (
                                  <div className="mt-0.5 flex flex-wrap items-center gap-x-2 text-[11.5px] text-[var(--ink-3)]">
                                    {u.email && <span className="break-all text-[var(--ink-2)]">{u.email}</span>}
                                    {u.notes && <span className="break-all">{u.notes}</span>}
                                  </div>
                                )}
                              </div>
                            </div>
                          </td>

                          <td className="px-3 py-3.5 align-middle">
                            <Tag tone={statusMeta.tone} label={statusMeta.label} />
                          </td>

                          <td className="min-w-[170px] px-3 py-3.5 align-middle tabular">
                            <div className="text-xs font-medium text-[var(--ink)]">
                              {u.quotaBytes > 0
                                ? `${fmtBytes(u.usedBytes)} / ${fmtBytes(u.quotaBytes)}`
                                : `${fmtBytes(u.usedBytes)} / 不限量`}
                            </div>
                            {u.quotaBytes > 0 && (
                              <div className="mt-1.5 flex items-center gap-2">
                                <div
                                  className="h-1.5 flex-1 overflow-hidden rounded-full bg-[var(--sunken)]"
                                  role="presentation"
                                >
                                  <div
                                    className={`h-full rounded-full transition-all ${meterColor}`}
                                    style={{ width: `${pct.toFixed(1)}%` }}
                                  />
                                </div>
                                <span className="text-[11px] text-[var(--ink-3)]">
                                  {pct.toFixed(0)}%
                                </span>
                              </div>
                            )}
                          </td>

                          <td className="px-3 py-3.5 align-middle tabular">
                            <div className="text-xs font-medium text-[var(--ink)]">
                              {u.expireTs > 0 ? fmtDate(u.expireTs) : "不限"}
                            </div>
                            <div className="mt-0.5 text-[11px] text-[var(--ink-3)]">
                              每月 {u.resetDay} 日重置
                            </div>
                          </td>

                          <td className="px-3 py-3.5 align-middle tabular text-xs text-[var(--ink-2)]">
                            {fmtTs(u.lastUsed)}
                          </td>

                          <td className="px-4 py-3.5 align-middle">
                            <div className="flex items-center justify-end gap-2">
                              <a
                                href={`/dashboard/usage?u=${encodeURIComponent(u.username)}`}
                                className="inline-flex h-8 items-center gap-1 rounded-lg border border-[var(--line)] bg-[var(--paper)] px-2.5 text-xs font-medium text-[var(--ink-2)] transition-colors hover:border-[var(--line-2)] hover:text-[var(--ink)] hover:no-underline"
                              >
                                <UiIcon name="activity" size={12} />
                                <span>明细</span>
                              </a>
                              <button
                                type="button"
                                aria-label={`管理 ${u.username}`}
                                onClick={() => openManageDrawer(u)}
                                className="inline-flex h-8 items-center gap-1 rounded-lg border border-[var(--line-2)] bg-[var(--surface)] px-3 text-xs font-semibold text-[var(--ink)] transition-colors hover:bg-[var(--surface-2)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--accent)]"
                              >
                                <UiIcon name="settings" size={12} />
                                <span>管理</span>
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}

            {pageCount > 1 && (
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--line)] px-4 py-3">
                <span className="text-xs text-[var(--ink-3)]">
                  共 {filteredUsers.length} 个账号 · 第 {safePage} / {pageCount} 页
                </span>
                <Pagination
                  page={safePage}
                  pageCount={pageCount}
                  onChange={(next) => setPage(next)}
                />
              </div>
            )}
          </section>
        </div>

        <Accordion
          items={[
            {
              id: "quota-revoke",
              title: "配额与吊销说明",
              description: "计量口径、订阅 401 阻断与凭据轮换机制",
              icon: "info",
              content:
                "用量仅统计自建节点及计量中转入口上报字节；配额超限、到期或停用都会让订阅返回 401（客户端自动更新失败）。真踢出已导入节点仍需节点侧轮换凭据。所有管理操作与安全事件均记录在「审计流水」页（支持 CSV 导出）。",
            },
          ]}
          className="!border-[var(--line)] !bg-[var(--paper-raised)]"
        />
      </div>

      {/* Hidden programmatic POST form for confirmed actions */}
      <form
        ref={actionFormRef}
        method="post"
        action={
          pendingAction ? `/admin/users/${encodeURIComponent(pendingAction.user.id)}/action` : ""
        }
        className="hidden"
      >
        <input type="hidden" name="csrf" value={data.csrf} />
        <input type="hidden" name="action" value={pendingAction?.action ?? ""} />
        <input type="hidden" name="value" value={pendingAction?.value ?? ""} />
      </form>

      {/* Manage User SideDrawer */}
      <SideDrawer
        isOpen={Boolean(managedUser)}
        onClose={() => setManagedUser(null)}
        title={managedUser ? `管理账号 · ${managedUser.username}` : ""}
        description={
          managedUser
            ? [managedUser.id, managedUser.email, managedUser.notes].filter(Boolean).join(" · ")
            : undefined
        }
        size="md"
      >
        {managedUser && managedStatus && managedQuota && (
          <div className="space-y-5">
            {/* 1) Account snapshot */}
            <section className="space-y-3 rounded-xl border border-[var(--line)] bg-[var(--paper)] p-3.5">
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-semibold uppercase tracking-wide text-[var(--ink-3)]">
                  账号快照
                </span>
                <div className="flex items-center gap-1.5">
                  {managedUser.role === "admin" && (
                    <Tag tone="accent" size="sm" label="admin" />
                  )}
                  <Tag tone={managedStatus.tone} size="sm" label={managedStatus.label} />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="col-span-2">
                  <span className="block text-[11px] text-[var(--ink-3)]">本期用量</span>
                  <div className="mt-0.5 flex items-center justify-between gap-2 tabular">
                    <span className="font-semibold text-[var(--ink)]">
                      {managedUser.quotaBytes > 0
                        ? `${fmtBytes(managedUser.usedBytes)} / ${fmtBytes(managedUser.quotaBytes)}`
                        : `${fmtBytes(managedUser.usedBytes)} / 不限量`}
                    </span>
                    {managedUser.quotaBytes > 0 && (
                      <span className="text-[11px] text-[var(--ink-3)]">
                        {managedQuota.pct.toFixed(0)}%
                      </span>
                    )}
                  </div>
                  {managedUser.quotaBytes > 0 && (
                    <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-[var(--sunken)]">
                      <div
                        className={`h-full rounded-full ${managedQuota.meterColor}`}
                        style={{ width: `${managedQuota.pct.toFixed(1)}%` }}
                      />
                    </div>
                  )}
                </div>

                <div>
                  <span className="block text-[11px] text-[var(--ink-3)]">到期时间</span>
                  <span className="tabular font-medium text-[var(--ink)]">
                    {managedUser.expireTs > 0 ? fmtDate(managedUser.expireTs) : "不限"}
                  </span>
                  <span className="block text-[10.5px] text-[var(--ink-3)]">
                    每月 {managedUser.resetDay} 日重置
                  </span>
                </div>

                <div>
                  <span className="block text-[11px] text-[var(--ink-3)]">最后拉取</span>
                  <span className="tabular font-medium text-[var(--ink)]">
                    {fmtTs(managedUser.lastUsed)}
                  </span>
                </div>
              </div>
            </section>

            {/* 2) Action form */}
            <section className="space-y-3.5 rounded-xl border border-[var(--line)] bg-[var(--paper)] p-3.5">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-[var(--ink-3)]">
                管理操作
              </div>

              <FormField label="操作类型" htmlFor="manage-action-select">
                <select
                  id="manage-action-select"
                  aria-label={`为 ${managedUser.username} 选择操作`}
                  value={manageAction}
                  onChange={(e) => {
                    setManageAction(e.target.value as AdminActionType);
                    setManageValue("");
                  }}
                  className="h-9 w-full rounded-lg border border-[var(--line-2)] bg-[var(--surface)] px-2.5 text-xs font-medium text-[var(--ink)] focus:border-[var(--accent)] focus:outline-none"
                >
                  {ACTION_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </FormField>

              <FormField
                label="操作参数"
                htmlFor="manage-action-value"
                hint={
                  noValueRequired
                    ? "当前操作无需填写参数，点击下方按钮后将弹出二次确认"
                    : activeOptMeta?.placeholder
                }
              >
                <input
                  id="manage-action-value"
                  name="value"
                  type={manageAction === "reset-password" ? "password" : "text"}
                  value={manageValue}
                  disabled={noValueRequired}
                  onChange={(e) => setManageValue(e.target.value)}
                  placeholder={activeOptMeta?.placeholder || "参数"}
                  aria-label={`${managedUser.username} 操作参数`}
                  className="h-9 w-full rounded-lg border border-[var(--line-2)] bg-[var(--surface)] px-3 text-xs text-[var(--ink)] placeholder:text-[var(--ink-3)] focus:border-[var(--accent)] focus:outline-none disabled:cursor-not-allowed disabled:opacity-50"
                />
              </FormField>

              <div className="pt-1">
                <button
                  type="button"
                  onClick={() =>
                    setPendingAction({
                      user: managedUser,
                      action: manageAction,
                      value: manageValue,
                    })
                  }
                  className={`inline-flex h-9 w-full items-center justify-center gap-1.5 rounded-xl px-4 text-xs font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 ${
                    DANGER_ACTIONS.has(manageAction)
                      ? "bg-[var(--bad)] text-white hover:opacity-90 focus-visible:ring-[var(--bad)]"
                      : "bg-[var(--accent)] text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] focus-visible:ring-[var(--accent)]"
                  }`}
                >
                  <UiIcon
                    name={DANGER_ACTIONS.has(manageAction) ? "alert-triangle" : "check"}
                    size={13}
                  />
                  <span>执行操作</span>
                </button>
              </div>
            </section>

            {/* 3) Quick links */}
            <section className="space-y-2">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-[var(--ink-3)]">
                快捷跳转
              </div>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <a
                  href={`/dashboard/usage?u=${encodeURIComponent(managedUser.username)}`}
                  className="flex items-center justify-between rounded-xl border border-[var(--line)] bg-[var(--paper)] px-3 py-2.5 text-xs font-medium text-[var(--ink)] transition-colors hover:border-[var(--line-2)] hover:bg-[var(--surface-2)]/60 hover:no-underline"
                >
                  <span className="inline-flex items-center gap-2">
                    <UiIcon name="activity" size={14} className="text-[var(--accent)]" />
                    <span>查看用量趋势</span>
                  </span>
                  <UiIcon name="arrow-right" size={13} className="text-[var(--ink-3)]" />
                </a>
                <a
                  href={`/admin/audit?q=${encodeURIComponent(managedUser.username)}`}
                  className="flex items-center justify-between rounded-xl border border-[var(--line)] bg-[var(--paper)] px-3 py-2.5 text-xs font-medium text-[var(--ink)] transition-colors hover:border-[var(--line-2)] hover:bg-[var(--surface-2)]/60 hover:no-underline"
                >
                  <span className="inline-flex items-center gap-2">
                    <UiIcon name="history" size={14} className="text-[var(--accent)]" />
                    <span>相关审计流水</span>
                  </span>
                  <UiIcon name="arrow-right" size={13} className="text-[var(--ink-3)]" />
                </a>
              </div>
            </section>
          </div>
        )}
      </SideDrawer>

      {/* Confirm Dialog */}
      <ConfirmDialog
        isOpen={Boolean(pendingAction)}
        tone={confirmTone}
        title={pendingAction ? `确认执行「${ACTION_LABEL[pendingAction.action]}」` : ""}
        description={confirmDescription}
        confirmText="确认执行"
        cancelText="取消"
        onConfirm={handleConfirmAction}
        onCancel={() => setPendingAction(null)}
      />

      {/* Create User SideDrawer */}
      <SideDrawer
        isOpen={createOpen}
        onClose={() => setCreateOpen(false)}
        title="新建用户"
        description="创建后将跳转展示一次完整订阅链接"
        size="md"
      >
        <form method="post" action="/admin/users" className="space-y-4">
          <input type="hidden" name="csrf" value={data.csrf} />

          <FormField
            label="用户名"
            htmlFor="n-user"
            required
            hint="小写字母、数字、下划线或连字符，3–32 位"
          >
            <input
              id="n-user"
              name="username"
              type="text"
              required
              pattern="[a-z0-9][a-z0-9_-]{2,31}"
              autoCapitalize="none"
              spellCheck={false}
              className="h-9 w-full rounded-lg border border-[var(--line-2)] bg-[var(--paper)] px-3 text-sm text-[var(--ink)] focus:border-[var(--accent)] focus:outline-none"
            />
          </FormField>

          <FormField label="初始密码" htmlFor="n-pass" required hint="至少 8 位">
            <input
              id="n-pass"
              name="password"
              type="password"
              required
              minLength={8}
              autoComplete="new-password"
              className="h-9 w-full rounded-lg border border-[var(--line-2)] bg-[var(--paper)] px-3 text-sm text-[var(--ink)] focus:border-[var(--accent)] focus:outline-none"
            />
          </FormField>

          <FormField label="提醒邮箱" htmlFor="n-email" optional>
            <input
              id="n-email"
              name="email"
              type="text"
              placeholder="user@example.com"
              inputMode="email"
              className="h-9 w-full rounded-lg border border-[var(--line-2)] bg-[var(--paper)] px-3 text-sm text-[var(--ink)] placeholder:text-[var(--ink-3)] focus:border-[var(--accent)] focus:outline-none"
            />
          </FormField>

          <FormField label="备注" htmlFor="n-notes" optional>
            <input
              id="n-notes"
              name="notes"
              type="text"
              className="h-9 w-full rounded-lg border border-[var(--line-2)] bg-[var(--paper)] px-3 text-sm text-[var(--ink)] focus:border-[var(--accent)] focus:outline-none"
            />
          </FormField>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <FormField label="月配额 GB" htmlFor="n-quota" hint="0 为不限">
              <input
                id="n-quota"
                name="quota_gb"
                type="number"
                defaultValue={100}
                min={0}
                step={1}
                className="h-9 w-full rounded-lg border border-[var(--line-2)] bg-[var(--paper)] px-3 text-sm text-[var(--ink)] focus:border-[var(--accent)] focus:outline-none"
              />
            </FormField>

            <FormField label="有效期天数" htmlFor="n-expire" hint="0 为不限">
              <input
                id="n-expire"
                name="expire_days"
                type="number"
                defaultValue={0}
                min={0}
                step={1}
                className="h-9 w-full rounded-lg border border-[var(--line-2)] bg-[var(--paper)] px-3 text-sm text-[var(--ink)] focus:border-[var(--accent)] focus:outline-none"
              />
            </FormField>

            <FormField label="重置日" htmlFor="n-reset" hint="每月 1–28 日">
              <input
                id="n-reset"
                name="reset_day"
                type="number"
                defaultValue={1}
                min={1}
                max={28}
                className="h-9 w-full rounded-lg border border-[var(--line-2)] bg-[var(--paper)] px-3 text-sm text-[var(--ink)] focus:border-[var(--accent)] focus:outline-none"
              />
            </FormField>
          </div>

          <div className="flex items-center justify-end gap-2 border-t border-[var(--line)] pt-4">
            <button
              type="button"
              onClick={() => setCreateOpen(false)}
              className="inline-flex h-9 items-center justify-center rounded-lg border border-[var(--line-2)] bg-[var(--paper)] px-4 text-xs font-semibold text-[var(--ink-2)] hover:bg-[var(--paper-2)]"
            >
              取消
            </button>
            <button
              type="submit"
              className="inline-flex h-9 items-center justify-center gap-1.5 rounded-lg bg-[var(--accent)] px-4 text-xs font-semibold text-[var(--accent-fg)] hover:bg-[var(--accent-hover)]"
            >
              <UiIcon name="plus" size={14} />
              <span>创建用户</span>
            </button>
          </div>
        </form>
      </SideDrawer>
    </AppShell>
  );
};

export default AdminPage;
