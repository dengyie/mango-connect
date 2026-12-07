import React from "react";
import { AppShell } from "../layout/AppShell";
import { ClientImportTiles } from "../components/ClientImportTiles";
import { QrImportCard } from "../components/QrImportCard";
import { AlertBanner } from "../components/awesome-ui/AlertBanner";
import { LiquidGlass } from "../components/awesome-ui/LiquidGlass";
import { PageHeader } from "../components/awesome-ui/PageHeader";
import { Tag } from "../components/awesome-ui/Tag";
import { UiIcon } from "../components/awesome-ui/UiIcon";
import { copyText } from "../lib/clipboard";
import { useToast } from "../lib/toast";
import type { PageBootstrap } from "../types/bootstrap";

export type RevealBootstrap = Extract<PageBootstrap, { page: "reveal" }>;

export interface RevealPageProps {
  data: RevealBootstrap;
}

const RevealInner: React.FC<RevealPageProps> = ({ data }) => {
  const { pushToast } = useToast();
  const backHref = data.back || "/dashboard";

  const handleCopy = async () => {
    const ok = await copyText(data.url);
    if (ok) {
      pushToast("订阅链接已复制", "success");
    } else {
      pushToast("复制失败，请手动选中并复制", "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="space-y-4 border-b border-[var(--line)] pb-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-[var(--ink)]">订阅链接已生成</h1>
            {data.titleNote ? <Tag label={data.titleNote} tone="indigo" /> : null}
          </div>
          <a
            href={backHref}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--line-2)] bg-[var(--paper-raised)] px-3 py-1.5 text-xs font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)] hover:bg-[var(--paper-2)] hover:no-underline"
          >
            <UiIcon name="arrow-left" size={14} />
            <span>返回</span>
          </a>
        </div>

        <PageHeader
          title="新链接已就绪"
          description="请及时复制保存或扫码导入；旧链接已失效，之后也可随时在用户中心查看。"
          actions={[{ label: "返回用户中心", icon: "arrow-left", variant: "secondary" }]}
          onAction={() => window.location.assign(backHref)}
        />
      </div>

      <AlertBanner
        tone="warning"
        title="请妥善保存新链接"
        description="新订阅链接已生成，旧链接已失效。请复制保存；之后也可登录用户中心随时查看。"
      />

      <LiquidGlass
        variant="card"
        intensity="light"
        interactive={false}
        className="!border-[var(--line)] !bg-[var(--paper-raised)]/85 !p-5 sm:!p-6"
      >
        <div className="select-text space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)] pb-3.5">
            <div className="flex items-center gap-2">
              <UiIcon name="key" size={16} className="text-[var(--accent)]" />
              <h2 className="text-base font-semibold text-[var(--ink)]">完整订阅链接</h2>
            </div>
            {data.titleNote ? <Tag label={data.titleNote} tone="indigo" size="sm" /> : null}
          </div>

          <div className="space-y-4">
            <div className="flex flex-col gap-2 sm:flex-row">
              <label className="sr-only" htmlFor="reveal-url">
                订阅链接
              </label>
              <input
                id="reveal-url"
                type="text"
                readOnly
                value={data.url}
                spellCheck={false}
                onFocus={(e) => e.currentTarget.select()}
                className="min-w-0 flex-1 rounded-xl border border-[var(--line-2)] bg-[var(--paper)] px-3 py-2 font-mono text-xs text-[var(--ink)] focus:outline-none focus:ring-2 focus:ring-[var(--accent)]"
              />
              <button
                id="reveal-copy"
                type="button"
                onClick={handleCopy}
                className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl bg-[var(--ink)] px-4 py-2 text-xs font-semibold text-[var(--paper)] transition-opacity hover:opacity-90"
              >
                <UiIcon name="copy" size={14} />
                <span>复制链接</span>
              </button>
            </div>

            <QrImportCard targets={data.qrTargets} />
          </div>

          <div className="space-y-3 border-t border-[var(--line)] pt-5">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-[var(--ink)]">
              <UiIcon name="external-link" size={14} className="text-[var(--accent)]" />
              <span>直接导入客户端</span>
            </div>
            <p className="text-xs text-[var(--ink-2)]">
              导入按钮会唤起对应客户端；也可以手动复制链接，在客户端里手动添加。
            </p>
            <ClientImportTiles links={data.clientLinks} />
          </div>
        </div>
      </LiquidGlass>
    </div>
  );
};

export const RevealPage: React.FC<RevealPageProps> = ({ data }) => (
  <AppShell role={data.role} logoutCsrf={data.logoutCsrf}>
    <RevealInner data={data} />
  </AppShell>
);

export default RevealPage;
