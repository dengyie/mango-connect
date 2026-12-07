import React, { useMemo, useRef, useState } from "react";
import { AppShell } from "../layout/AppShell";
import { ClientImportTiles } from "../components/ClientImportTiles";
import { QrImportCard } from "../components/QrImportCard";
import { Accordion, type AccordionItem } from "../components/awesome-ui/Accordion";
import { AlertBanner, type AlertBannerTone } from "../components/awesome-ui/AlertBanner";
import { AnimatedCounter } from "../components/awesome-ui/AnimatedCounter";
import { ConfirmDialog } from "../components/awesome-ui/ConfirmDialog";
import { FormField } from "../components/awesome-ui/FormField";
import { LiquidGlass } from "../components/awesome-ui/LiquidGlass";
import { PageHeader } from "../components/awesome-ui/PageHeader";
import { StatCard } from "../components/awesome-ui/StatCard";
import { Tag } from "../components/awesome-ui/Tag";
import { UiIcon } from "../components/awesome-ui/UiIcon";
import { UsageMeter } from "../components/awesome-ui/UsageMeter";
import { copyText } from "../lib/clipboard";
import { fmtBytes, fmtDate, fmtTs } from "../lib/format";
import { useToast } from "../lib/toast";
import type { PageBootstrap } from "../types/bootstrap";

export type DashboardBootstrap = Extract<PageBootstrap, { page: "dashboard" }>;

export interface DashboardPageProps {
  data: DashboardBootstrap;
}

const ERR_CODE_TEXT: Record<string, string> = {
  disabled: "账号已停用，无法下载配置",
  expired: "账号已到期，无法下载配置",
  quota_exceeded: "本期流量已用完，无法下载配置",
};

const FORMAT_CHIPS = [
  { fmt: "singbox", label: "Sing-Box JSON" },
  { fmt: "surge", label: "Surge CONF" },
  { fmt: "qx", label: "Quantumult X" },
  { fmt: "uri", label: "URI 列表" },
] as const;

const ACCORDION_ITEMS: AccordionItem[] = [
  {
    id: "how-sub-works",
    title: "订阅链接如何生效",
    description: "了解专属订阅地址、重置机制与计量范围",
    icon: "info",
    content: [
      "一键导入与扫码导入均使用你的专属订阅链接（长期有效）；旧版账号在未重置前会回退到 30 天签名导出链接。重置订阅链接会立即使旧地址失效，届时请重新导入。",
      "完整订阅链接可随时在右侧「订阅链接」卡片查看和复制（仅本人登录可见）；泄露后点「重置订阅链接」，旧链接随即失效。",
      "用量由计量节点侧上报累计（自建节点及经中转入口的外部节点）；未经过计量入口的直连流量不计入配额。",
    ].join("\n\n"),
  },
];

function resolveStatusBanner(reason: string): { tone: AlertBannerTone; title: string } {
  switch (reason) {
    case "disabled":
      return { tone: "danger", title: "账号已被停用，订阅已停止服务。请联系分享者。" };
    case "expired":
      return { tone: "danger", title: "账号已到期，订阅已停止服务。续期请联系分享者。" };
    case "quota_exceeded":
      return {
        tone: "warning",
        title: "本期流量已用完，订阅已暂停。等待下个周期自动恢复，或联系分享者调整配额。",
      };
    default:
      return { tone: "warning", title: `服务受限：${reason}` };
  }
}

function resolveMeterScale(quotaBytes: number): { divisor: number; unit: string } {
  if (quotaBytes >= 1024 ** 3) return { divisor: 1024 ** 3, unit: "GB" };
  if (quotaBytes >= 1024 ** 2) return { divisor: 1024 ** 2, unit: "MB" };
  if (quotaBytes >= 1024) return { divisor: 1024, unit: "KB" };
  return { divisor: 1, unit: "B" };
}

const DashboardInner: React.FC<DashboardPageProps> = ({ data }) => {
  const { pushToast } = useToast();
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [regenSubmitting, setRegenSubmitting] = useState(false);
  const regenFormRef = useRef<HTMLFormElement | null>(null);

  const { user } = data;
  const isAdmin = data.role === "admin" || user.role === "admin";
  const hasRestriction = Boolean(data.statusReason);
  const initial = (user.username.trim().slice(0, 1) || "?").toUpperCase();

  const quotaBytes = Number(user.quotaBytes) || 0;
  const usedBytes = Number(user.usedBytes) || 0;
  const hasQuota = quotaBytes > 0;

  const usageValue = hasQuota
    ? `${fmtBytes(usedBytes)} / ${fmtBytes(quotaBytes)}`
    : fmtBytes(usedBytes);
  const usageNote = hasQuota
    ? `本期剩余 ${fmtBytes(Math.max(0, quotaBytes - usedBytes))} · 已用 ${Math.min(100, Math.round((usedBytes / quotaBytes) * 100))}%`
    : "不限量 · 本期累计用量";

  const expireInfo = useMemo(() => {
    const expireTs = Number(user.expireTs) || 0;
    if (!expireTs) {
      return { value: "长期", note: "不设到期" };
    }
    const daysLeft = Math.floor((expireTs - Date.now() / 1000) / 86400);
    return {
      value: fmtDate(expireTs),
      note: daysLeft >= 0 ? `剩余 ${daysLeft} 天` : "已到期",
    };
  }, [user.expireTs]);

  const meterScale = useMemo(() => resolveMeterScale(quotaBytes), [quotaBytes]);
  const meterUsed = Number((usedBytes / meterScale.divisor).toFixed(2));
  const meterLimit = Number((quotaBytes / meterScale.divisor).toFixed(2));

  const statusBanner = data.statusReason ? resolveStatusBanner(data.statusReason) : null;
  const errDisplay = data.err ? ERR_CODE_TEXT[data.err] || data.err : "";

  const handleCopySubUrl = async () => {
    const ok = await copyText(data.subUrl);
    if (ok) {
      pushToast("订阅链接已复制", "success");
    } else {
      pushToast("复制失败，请手动复制订阅链接", "error");
    }
  };

  const handleConfirmRegen = () => {
    setRegenSubmitting(true);
    regenFormRef.current?.submit();
  };

  return (
    <div className="space-y-6">
      <section className="space-y-4 border-b border-[var(--line)] pb-5">
        <PageHeader
          title="用户中心"
          description="查看本期流量配额、专属订阅链接、客户端一键导入与账户安全设置"
          statusText={hasRestriction ? undefined : "状态正常"}
        />

        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex min-w-0 items-center gap-3.5">
            <div
              aria-hidden="true"
              className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-[var(--line-2)] bg-[var(--accent-wash)] text-lg font-bold text-[var(--accent-ink)] shadow-xs"
            >
              {initial}
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="truncate text-2xl font-bold tracking-tight text-[var(--ink)]">
                  {user.username}
                </h1>
                <Tag
                  label={isAdmin ? "管理员" : "成员"}
                  tone={isAdmin ? "indigo" : "neutral"}
                  icon={isAdmin ? "shield" : "user"}
                />
                <Tag
                  label={hasRestriction ? "服务受限" : "状态正常"}
                  tone={hasRestriction ? "amber" : "emerald"}
                />
              </div>
              {user.email ? (
                <p className="mt-0.5 truncate text-xs text-[var(--ink-3)]">{user.email}</p>
              ) : null}
            </div>
          </div>

          <nav aria-label="快捷入口" className="flex flex-wrap items-center gap-2">
            {isAdmin ? (
              <a
                href="/admin"
                className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--line-2)] bg-[var(--paper-raised)] px-3 py-1.5 text-xs font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)] hover:bg-[var(--paper-2)] hover:no-underline"
              >
                <UiIcon name="users" size={14} className="text-[var(--accent)]" />
                <span>管理页</span>
              </a>
            ) : null}
            <a
              href="/dashboard/usage"
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--line-2)] bg-[var(--paper-raised)] px-3 py-1.5 text-xs font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)] hover:bg-[var(--paper-2)] hover:no-underline"
            >
              <UiIcon name="activity" size={14} className="text-[var(--accent)]" />
              <span>流量明细</span>
            </a>
            <a
              href="/nodes"
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--line-2)] bg-[var(--paper-raised)] px-3 py-1.5 text-xs font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)] hover:bg-[var(--paper-2)] hover:no-underline"
            >
              <UiIcon name="globe" size={14} className="text-[var(--accent)]" />
              <span>节点现状</span>
            </a>
          </nav>
        </div>
      </section>

      {(statusBanner || data.msg || errDisplay) && (
        <div className="space-y-2.5">
          {statusBanner ? (
            <AlertBanner tone={statusBanner.tone} title={statusBanner.title} />
          ) : null}
          {data.msg ? <AlertBanner tone="success" title={data.msg} /> : null}
          {errDisplay ? <AlertBanner tone="danger" title={errDisplay} /> : null}
        </div>
      )}

      <section aria-label="账户概览" className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="flex flex-col overflow-hidden rounded-xl border border-[var(--line)] bg-[var(--paper-raised)]">
          <StatCard
            label="本期用量"
            value={usageValue}
            icon="activity"
            className="!rounded-none !border-0 !bg-transparent !pb-1"
          />
          <p className="px-4 pb-3.5 text-xs text-[var(--ink-2)]">
            {usageNote} ·{" "}
            <a href="/dashboard/usage" className="font-semibold text-[var(--accent)] hover:underline">
              查看明细
            </a>
          </p>
        </div>

        <div className="flex flex-col overflow-hidden rounded-xl border border-[var(--line)] bg-[var(--paper-raised)]">
          <StatCard
            label="到期时间"
            value={expireInfo.value}
            icon="calendar"
            className="!rounded-none !border-0 !bg-transparent !pb-1"
          />
          <p className="px-4 pb-3.5 text-xs text-[var(--ink-2)]">{expireInfo.note}</p>
        </div>

        <div className="flex flex-col overflow-hidden rounded-xl border border-[var(--line)] bg-[var(--paper-raised)]">
          <StatCard
            label="下次重置"
            value={data.nextReset || "—"}
            icon="refresh"
            className="!rounded-none !border-0 !bg-transparent !pb-1"
          />
          <p className="px-4 pb-3.5 text-xs text-[var(--ink-2)]">
            周期起点 {fmtDate(data.cycleStart)} · 每月 {data.resetDay} 日
          </p>
        </div>

        <div className="flex flex-col overflow-hidden rounded-xl border border-[var(--line)] bg-[var(--paper-raised)]">
          <StatCard
            label="分享节点"
            value=""
            icon="globe"
            className="!rounded-none !border-0 !bg-transparent !pb-0"
          />
          <div className="px-4 pb-3.5">
            <div className="text-2xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
              <AnimatedCounter target={data.nodeCount} suffix=" 个" />
            </div>
            <p className="mt-1 text-xs text-[var(--ink-2)]">
              最后拉取 {fmtTs(data.lastUsed)}
            </p>
          </div>
        </div>
      </section>

      {hasQuota ? (
        <UsageMeter
          label="本期流量配额"
          used={meterUsed}
          limit={meterLimit}
          unit={meterScale.unit}
          showLegend
          className="!border-[var(--line)] !bg-[var(--paper-raised)]"
        />
      ) : (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--line)] bg-[var(--paper-raised)] px-4 py-3.5">
          <div className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--ok-wash)] text-[var(--ok)]">
              <UiIcon name="activity" size={16} />
            </span>
            <div>
              <p className="text-xs font-semibold text-[var(--ink)]">不限量流量配额</p>
              <p className="text-xs text-[var(--ink-2)]">
                当前账户未设置月度流量上限，本期已累计使用 {fmtBytes(usedBytes)}。
              </p>
            </div>
          </div>
          <a
            href="/dashboard/usage"
            className="text-xs font-semibold text-[var(--accent)] hover:underline"
          >
            查看流量明细 →
          </a>
        </div>
      )}

      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-2">
        {/* Left column: Subscription Console */}
        <LiquidGlass
          variant="card"
          intensity="light"
          interactive={false}
          className="!border-[var(--line)] !bg-[var(--paper-raised)]/85 !p-5 sm:!p-6"
        >
          <div className="select-text space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)] pb-3.5">
              <div className="flex items-center gap-2">
                <UiIcon name="zap" size={16} className="text-[var(--accent)]" />
                <h2 className="text-base font-semibold text-[var(--ink)]">订阅控制台</h2>
              </div>
              <span className="text-xs text-[var(--ink-3)]">与站长自用配置全量对齐</span>
            </div>

            <div className="flex flex-col gap-3 rounded-xl border border-[var(--line)] bg-[var(--paper)]/80 p-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-sm font-semibold text-[var(--ink)]">一键下载配置文件</p>
                <p className="mt-0.5 text-xs text-[var(--ink-2)]">
                  登录态直接导出 yml，无需订阅链接。
                </p>
              </div>
              <a
                href="/sub/download"
                download
                className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl bg-[var(--accent)] px-4 py-2 text-xs font-semibold text-[var(--accent-fg)] shadow-xs transition-opacity hover:opacity-90 hover:no-underline"
              >
                <UiIcon name="download" size={14} />
                <span>下载 yml</span>
              </a>
            </div>

            <div className="space-y-3">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-[var(--ink)]">
                <UiIcon name="external-link" size={14} className="text-[var(--accent)]" />
                <span>一键导入</span>
              </div>
              <p className="text-xs text-[var(--ink-2)]">
                选择你的客户端，点击即自动导入；客户端会以此地址长期自动更新。
              </p>
              <ClientImportTiles links={data.clientLinks} />
              <p className="text-xs text-[var(--ink-3)]">
                还没装客户端？到{" "}
                <a href="/clients" className="font-semibold text-[var(--accent)] hover:underline">
                  客户端下载
                </a>{" "}
                获取（本站镜像，国内直连；附 GitHub 官方链接）。
              </p>
            </div>

            <div className="space-y-2.5 border-t border-[var(--line)] pt-5">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-[var(--ink)]">
                <UiIcon name="code" size={14} className="text-[var(--accent)]" />
                <span>其他格式下载</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {FORMAT_CHIPS.map((item) => (
                  <a
                    key={item.fmt}
                    href={`/sub/download?fmt=${item.fmt}`}
                    download
                    className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--line)] bg-[var(--paper)] px-3 py-1.5 text-xs font-medium text-[var(--ink-2)] transition-colors hover:border-[var(--accent)] hover:text-[var(--ink)] hover:no-underline"
                  >
                    <UiIcon name="download" size={12} />
                    <span>{item.label}</span>
                  </a>
                ))}
              </div>
            </div>

            <Accordion
              items={ACCORDION_ITEMS}
              className="!border-[var(--line)] !bg-[var(--paper)]/70"
            />
          </div>
        </LiquidGlass>

        {/* Right column: Subscription URL + Password Change */}
        <div className="space-y-6">
          <LiquidGlass
            variant="card"
            intensity="light"
            interactive={false}
            className="!border-[var(--line)] !bg-[var(--paper-raised)]/85 !p-5 sm:!p-6"
          >
            <div className="select-text space-y-4">
              <div className="flex items-center justify-between gap-2 border-b border-[var(--line)] pb-3.5">
                <div className="flex items-center gap-2">
                  <UiIcon name="key" size={16} className="text-[var(--accent)]" />
                  <h2 className="text-base font-semibold text-[var(--ink)]">订阅链接</h2>
                </div>
                <Tag
                  label={data.subKind === "export" ? "30 天签名" : "长期有效"}
                  tone={data.subKind === "export" ? "amber" : "emerald"}
                  size="sm"
                />
              </div>

              {data.subUrl ? (
                <>
                  <p className="text-xs text-[var(--ink-2)]">
                    你的专属 yml 订阅链接，在客户端里添加即可；请勿外传。
                  </p>
                  <div className="flex flex-col gap-2 sm:flex-row">
                    <label className="sr-only" htmlFor="sub-url">
                      订阅链接
                    </label>
                    <input
                      id="sub-url"
                      type="text"
                      readOnly
                      value={data.subUrl}
                      spellCheck={false}
                      onFocus={(e) => e.currentTarget.select()}
                      className="min-w-0 flex-1 rounded-xl border border-[var(--line-2)] bg-[var(--paper)] px-3 py-2 font-mono text-xs text-[var(--ink)] focus:outline-none focus:ring-2 focus:ring-[var(--accent)]"
                    />
                    <button
                      type="button"
                      onClick={handleCopySubUrl}
                      className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl bg-[var(--ink)] px-4 py-2 text-xs font-semibold text-[var(--paper)] transition-opacity hover:opacity-90"
                    >
                      <UiIcon name="copy" size={14} />
                      <span>复制</span>
                    </button>
                  </div>
                  <p className="text-xs leading-relaxed text-[var(--ink-3)]">
                    {data.subKind === "export"
                      ? "当前账号使用旧版令牌，此为账号签名 yml 链接（自生成起 30 天有效）。点「重置订阅链接」可换成长期固定链接；重置后旧链接与旧导入地址立即失效。"
                      : "长期有效，客户端会按此地址自动更新。泄露后点下方重置，旧链接与旧导入地址立即失效，新链接会显示在这里。"}
                  </p>
                  <QrImportCard targets={data.qrTargets} />
                </>
              ) : (
                <p className="text-xs text-[var(--ink-2)]">
                  暂未生成固定订阅链接，请点击下方按钮重新生成。
                </p>
              )}

              <div className="border-t border-[var(--line)] pt-4">
                <form ref={regenFormRef} method="post" action="/dashboard/regen-token">
                  <input type="hidden" name="csrf" value={data.csrf} />
                  <button
                    type="button"
                    onClick={() => setConfirmOpen(true)}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-rose-300 bg-rose-50 px-3.5 py-2 text-xs font-semibold text-rose-700 transition-colors hover:bg-rose-100 dark:border-rose-900/70 dark:bg-rose-950/40 dark:text-rose-300 dark:hover:bg-rose-950/70"
                  >
                    <UiIcon name="refresh" size={14} />
                    <span>重置订阅链接</span>
                  </button>
                </form>
              </div>
            </div>
          </LiquidGlass>

          <section className="rounded-2xl border border-[var(--line)] bg-[var(--paper-raised)] p-5 sm:p-6">
            <div className="mb-4 flex items-center gap-2 border-b border-[var(--line)] pb-3.5">
              <UiIcon name="lock" size={16} className="text-[var(--accent)]" />
              <h2 className="text-base font-semibold text-[var(--ink)]">修改密码</h2>
            </div>

            <form method="post" action="/dashboard/password" className="space-y-4">
              <input type="hidden" name="csrf" value={data.csrf} />
              <FormField label="当前密码" htmlFor="p-old" required>
                <input
                  id="p-old"
                  type="password"
                  name="old_password"
                  autoComplete="current-password"
                  required
                  className="w-full rounded-xl border border-[var(--line-2)] bg-[var(--paper)] px-3 py-2 text-sm text-[var(--ink)] focus:outline-none focus:ring-2 focus:ring-[var(--accent)]"
                />
              </FormField>

              <FormField label="新密码" htmlFor="p-new" required hint="至少 8 位">
                <input
                  id="p-new"
                  type="password"
                  name="new_password"
                  autoComplete="new-password"
                  required
                  minLength={8}
                  className="w-full rounded-xl border border-[var(--line-2)] bg-[var(--paper)] px-3 py-2 text-sm text-[var(--ink)] focus:outline-none focus:ring-2 focus:ring-[var(--accent)]"
                />
              </FormField>

              <div className="pt-1">
                <button
                  type="submit"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--ink)] px-4 py-2 text-xs font-semibold text-[var(--paper)] transition-opacity hover:opacity-90"
                >
                  <span>更新密码</span>
                </button>
              </div>
            </form>
          </section>
        </div>
      </div>

      <ConfirmDialog
        isOpen={confirmOpen}
        tone="danger"
        title="确认重置订阅链接？"
        description="重置后旧订阅链接与旧客户端导入地址将立即失效，需要重新导入或扫码更新配置。"
        confirmText="确认重置"
        cancelText="取消"
        loading={regenSubmitting}
        onCancel={() => {
          if (!regenSubmitting) setConfirmOpen(false);
        }}
        onConfirm={handleConfirmRegen}
      />
    </div>
  );
};

export const DashboardPage: React.FC<DashboardPageProps> = ({ data }) => (
  <AppShell role={data.role} active="dashboard" logoutCsrf={data.logoutCsrf}>
    <DashboardInner data={data} />
  </AppShell>
);

export default DashboardPage;
