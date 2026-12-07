import React from "react";
import { AppShell } from "../layout/AppShell";
import { HeroSection } from "../components/awesome-ui/HeroSection";
import { AnimatedCounter } from "../components/awesome-ui/AnimatedCounter";
import { Tag } from "../components/awesome-ui/Tag";
import { SpotlightGlareCard } from "../components/awesome-ui/SpotlightGlareCard";
import { BentoFeatureGrid, type BentoTile } from "../components/awesome-ui/BentoFeatureGrid";
import { LogoCloud } from "../components/awesome-ui/LogoCloud";
import { SiteFooter, type SiteFooterColumn } from "../components/awesome-ui/SiteFooter";
import { UiIcon } from "../components/awesome-ui/UiIcon";
import type { PageBootstrap } from "../types/bootstrap";

export interface LandingPageProps {
  data: Extract<PageBootstrap, { page: "landing" }>;
}

const REGION_FLAGS: Record<string, string> = {
  香港: "🇭🇰",
  台湾: "🇹🇼",
  日本: "🇯🇵",
  新加坡: "🇸🇬",
  美国: "🇺🇸",
  韩国: "🇰🇷",
  英国: "🇬🇧",
  德国: "🇩🇪",
  法国: "🇫🇷",
  荷兰: "🇳🇱",
  加拿大: "🇨🇦",
  澳大利亚: "🇦🇺",
  印度: "🇮🇳",
  土耳其: "🇹🇷",
  阿根廷: "🇦🇷",
  马来西亚: "🇲🇾",
  泰国: "🇹🇭",
  越南: "🇻🇳",
  菲律宾: "🇵🇭",
  俄罗斯: "🇷🇺",
};

function navigateTo(href: string) {
  window.location.assign(href);
}

export const LandingPage: React.FC<LandingPageProps> = ({ data }) => {
  const authed = data.role === "user" || data.role === "admin";

  const bentoTiles: BentoTile[] = [
    {
      id: "step-account",
      title: "1. 获取账号",
      description: "向分享者领取受邀用户名与初始密码，每个账号拥有独立流量配额与有效期。",
      icon: "🔑",
      span: 2,
    },
    {
      id: "step-client",
      title: "2. 安装客户端",
      description: authed
        ? "前往客户端下载页，按系统选择 Clash Verge Rev、FlClash 或 Shadowrocket。"
        : "按设备系统准备主流代理客户端，支持桌面端与移动端全平台。",
      icon: "📦",
      span: 1,
    },
    {
      id: "step-portal",
      title: authed ? "3. 打开用户面板" : "3. 登录后导入",
      description: authed
        ? "在控制台获取专属订阅链接、二维码与客户端一键导入入口。"
        : "登录后即可获取专属订阅链接、二维码与客户端一键导入入口。",
      icon: "🧭",
      span: 1,
    },
    {
      id: "step-sync",
      title: "4. 自动更新",
      description: "客户端按周期自动拉取最新节点与分流规则，节点变更与下线无感同步。",
      icon: "🔄",
      span: 2,
    },
  ];

  const handleTileClick = (tile: BentoTile) => {
    if (tile.id === "step-client") {
      navigateTo(authed ? "/clients" : "/login");
      return;
    }
    if (tile.id === "step-portal") {
      navigateTo(authed ? "/dashboard" : "/login");
      return;
    }
    if (tile.id === "step-account") {
      navigateTo(authed ? "/dashboard" : "/login");
      return;
    }
    navigateTo(authed ? "/nodes" : "/login");
  };

  const footerColumns: SiteFooterColumn[] = authed
    ? [
        {
          heading: "控制台",
          links: [
            { label: "用户中心", href: "/dashboard" },
            { label: "节点现状", href: "/nodes" },
          ],
        },
        {
          heading: "接入支持",
          links: [
            { label: "下载客户端", href: "/clients" },
            { label: "技术文档", href: "/docs" },
          ],
        },
      ]
    : [
        {
          heading: "访问入口",
          links: [
            { label: "首页概览", href: "/" },
            { label: "受邀登录", href: "/login" },
          ],
        },
      ];

  return (
    <AppShell role={data.role} active="landing" logoutCsrf={data.logoutCsrf}>
      <div className="space-y-8">
        {/* Hero */}
        <section className="rounded-2xl border border-[var(--line)] bg-[var(--paper-raised)] px-6 py-10 shadow-[var(--shadow)] sm:px-10 sm:py-12">
          <HeroSection
            eyebrow="受邀制 · 与 3x-ui 逐字节对齐"
            title="受邀制节点订阅，配置下载与节点现状都在用户中心"
            description="同一套节点、同一套分流规则，客户端按周期自动更新。"
            primaryCta={authed ? "进入用户中心" : "登录"}
            secondaryCta={authed ? "节点现状" : undefined}
            onPrimary={() => navigateTo(authed ? "/dashboard" : "/login")}
            onSecondary={authed ? () => navigateTo("/nodes") : undefined}
            highlights={[
              "3x-ui 逐字节流量与到期同步",
              "5 种主流订阅格式自适应",
              "本地镜像与 SHA-256 校验",
            ]}
          />

          {authed ? (
            <div className="mt-4 flex justify-center">
              <a
                href="/clients"
                className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--line)] bg-[var(--paper)] px-3.5 py-1.5 text-xs font-medium text-[var(--ink-2)] transition-colors hover:border-[var(--line-2)] hover:text-[var(--ink)] hover:no-underline"
              >
                <UiIcon name="download" size={13} />
                <span>下载客户端</span>
              </a>
            </div>
          ) : (
            <p className="mt-4 text-center text-xs text-[var(--ink-3)]">
              未获取链接？联系分享者。
            </p>
          )}
        </section>

        {/* KPI Stats using AnimatedCounter */}
        <section
          aria-label="服务核心指标"
          className="grid grid-cols-1 gap-4 sm:grid-cols-3"
        >
          <div className="rounded-2xl border border-[var(--line)] bg-[var(--paper-raised)] p-5 shadow-xs">
            <div className="flex items-center justify-between text-xs text-[var(--ink-3)]">
              <span>当前分享节点</span>
              <UiIcon name="globe" size={15} className="text-[var(--accent)]" />
            </div>
            <div className="mt-2 text-3xl font-bold tracking-tight text-[var(--ink)]">
              <AnimatedCounter target={data.nodeCount} duration={900} />
            </div>
            <p className="mt-1 text-[11px] text-[var(--ink-3)]">
              实时与订阅池保持同步
            </p>
          </div>

          <div className="rounded-2xl border border-[var(--line)] bg-[var(--paper-raised)] p-5 shadow-xs">
            <div className="flex items-center justify-between text-xs text-[var(--ink-3)]">
              <span>覆盖地区</span>
              <UiIcon name="layers" size={15} className="text-[var(--accent)]" />
            </div>
            <div className="mt-2 text-3xl font-bold tracking-tight text-[var(--ink)]">
              <AnimatedCounter target={data.regions.length} duration={900} />
            </div>
            <p className="mt-1 text-[11px] text-[var(--ink-3)]">
              多区域线路按需分流切换
            </p>
          </div>

          <div className="rounded-2xl border border-[var(--line)] bg-[var(--paper-raised)] p-5 shadow-xs">
            <div className="flex items-center justify-between text-xs text-[var(--ink-3)]">
              <span>订阅格式</span>
              <UiIcon name="code" size={15} className="text-[var(--accent)]" />
            </div>
            <div className="mt-2 text-3xl font-bold tracking-tight text-[var(--ink)]">
              <AnimatedCounter target={data.formatCount} duration={900} />
            </div>
            <p className="mt-1 text-[11px] text-[var(--ink-3)]">
              Clash / Sing-Box / Surge / QX / URI
            </p>
          </div>
        </section>

        {/* Covered Regions */}
        <SpotlightGlareCard glareOpacity={0.22} className="!rounded-2xl">
          <div className="select-text p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-semibold text-[var(--ink)]">
                  覆盖地区与节点分布
                </h2>
                <p className="mt-0.5 text-xs text-[var(--ink-3)]">
                  按节点所属地区自动归类，同一组规则适配所有客户端。
                </p>
              </div>
              <Tag
                tone="indigo"
                label={`共 ${data.regions.length} 个地区`}
                icon="globe"
              />
            </div>

            {data.regions.length > 0 ? (
              <div className="mt-4 flex flex-wrap gap-2">
                {data.regions.map((item) => {
                  const flag = item.flag || REGION_FLAGS[item.region] || "🌐";
                  return (
                    <Tag
                      key={item.region}
                      tone="neutral"
                      size="md"
                      label={`${flag} ${item.region} · ${item.count}`}
                      className="!border !border-[var(--line)] !bg-[var(--paper)] !px-3 !py-1 !text-xs !text-[var(--ink)]"
                    />
                  );
                })}
              </div>
            ) : (
              <p className="mt-4 text-xs text-[var(--ink-3)]">
                暂无可展示的地区分布信息。
              </p>
            )}
          </div>
        </SpotlightGlareCard>

        {/* 4-step onboarding Bento */}
        <BentoFeatureGrid
          title="四步完成受邀接入"
          description="从获取账号到自动更新订阅，全程零手工配置节点。"
          tiles={bentoTiles}
          onTileClick={handleTileClick}
          className="!border-[var(--line)] !bg-[var(--paper-raised)]/80"
        />

        {/* Supported Clients */}
        {data.clients.length > 0 && (
          <LogoCloud
            kicker="适配主流代理客户端"
            logos={data.clients.map((name) => ({ name }))}
            className="!border-[var(--line)] !bg-[var(--paper-raised)]/80"
          />
        )}

        {/* Footer */}
        <SiteFooter
          columns={footerColumns}
          tagline="mango-connect · 受邀订阅"
          copyright="未授权访问将被拒绝"
        />
      </div>
    </AppShell>
  );
};

export default LandingPage;
