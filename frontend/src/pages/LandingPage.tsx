import React from "react";
import { PublicShell } from "../layout/PublicShell";
import { HeroSection } from "../components/awesome-ui/HeroSection";
import { StatsBand } from "../components/awesome-ui/StatsBand";
import { AnimatedCounter } from "../components/awesome-ui/AnimatedCounter";
import { Tag } from "../components/awesome-ui/Tag";
import { SpotlightGlareCard } from "../components/awesome-ui/SpotlightGlareCard";
import { Stepper, type StepperStep } from "../components/awesome-ui/Stepper";
import { BentoFeatureGrid, type BentoTile } from "../components/awesome-ui/BentoFeatureGrid";
import { LogoCloud } from "../components/awesome-ui/LogoCloud";
import { UiIcon } from "../components/awesome-ui/UiIcon";
import type { PageBootstrap } from "../types/bootstrap";

export interface LandingPageProps {
  data: Extract<PageBootstrap, { page: "landing" }>;
}

function navigateTo(href: string) {
  window.location.assign(href);
}

export const LandingPage: React.FC<LandingPageProps> = ({ data }) => {
  const authed = data.role === "user" || data.role === "admin";

  const onboardingSteps: StepperStep[] = [
    {
      id: "invite",
      label: "获取受邀账号",
      description: "领取用户名与初始密码",
    },
    {
      id: "client",
      label: "安装客户端",
      description: "桌面与移动端全平台兼容",
    },
    {
      id: "import",
      label: "登录并一键导入",
      description: "获取专属链接或扫码导入",
    },
    {
      id: "sync",
      label: "自动周期更新",
      description: "节点与规则无感同步",
    },
  ];

  const bentoTiles: BentoTile[] = [
    {
      id: "step-account",
      title: "1. 获取受邀账号",
      description: "向分享者领取受邀用户名与初始密码，每个账号拥有独立流量配额与有效期。",
      icon: "key",
      span: 2,
    },
    {
      id: "step-client",
      title: "2. 安装客户端",
      description: authed
        ? "前往客户端下载页，按系统选择 Clash Verge Rev、FlClash 或 Shadowrocket。"
        : "按设备系统准备主流代理客户端，支持桌面端与移动端全平台。",
      icon: "layers",
      span: 1,
    },
    {
      id: "step-portal",
      title: "3. 登录并一键导入",
      description: authed
        ? "在控制台获取专属订阅链接、二维码与客户端一键导入入口。"
        : "登录后即可获取专属订阅链接、二维码与客户端一键导入入口。",
      icon: "zap",
      span: 1,
    },
    {
      id: "step-sync",
      title: "4. 自动周期更新",
      description: "客户端按周期自动拉取最新节点与分流规则，节点变更与下线无感同步。",
      icon: "refresh",
      span: 2,
    },
  ];

  const handleTileClick = (tile: BentoTile) => {
    if (!authed) {
      navigateTo("/login");
      return;
    }
    if (tile.id === "step-client") {
      navigateTo("/clients");
      return;
    }
    if (tile.id === "step-sync") {
      navigateTo("/nodes");
      return;
    }
    navigateTo("/dashboard");
  };

  return (
    <PublicShell role={data.role} logoutCsrf={data.logoutCsrf} activeHref="/">
      <div className="space-y-14">
        {/* Borderless Editorial Hero */}
        <div className="pt-2 sm:pt-6">
          <HeroSection
            eyebrow="受邀制 · 与 3x-ui 逐字节对齐"
            title="受邀制节点订阅，配置下载与节点现状都在用户中心"
            serifTitle={true}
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
            <div className="mt-5 flex justify-center">
              <a
                href="/clients"
                className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--line)] bg-[var(--surface)] px-3.5 py-1.5 text-xs font-medium text-[var(--ink-2)] transition-colors hover:border-[var(--line-2)] hover:text-[var(--ink)] hover:no-underline"
              >
                <UiIcon name="download" size={13} />
                <span>下载客户端</span>
              </a>
            </div>
          ) : (
            <p className="mt-5 text-center text-xs text-[var(--ink-3)]">
              未获取链接？联系分享者。
            </p>
          )}
        </div>

        {/* Service KPIs Band */}
        <section aria-label="服务核心指标">
          <StatsBand
            stats={[
              {
                value: <AnimatedCounter target={data.nodeCount} duration={900} />,
                label: "当前分享节点",
                note: "实时与订阅池保持同步",
              },
              {
                value: <AnimatedCounter target={data.regions.length} duration={900} />,
                label: "覆盖地区",
                note: "多区域线路按需分流切换",
              },
              {
                value: <AnimatedCounter target={data.formatCount} duration={900} />,
                label: "订阅格式",
                note: "Clash / Sing-Box / Surge / QX / URI",
              },
            ]}
          />
        </section>

        {/* Covered Regions */}
        <section id="regions" className="scroll-mt-20">
          <SpotlightGlareCard glareOpacity={0.18} className="!rounded-2xl">
            <div className="select-text p-6 sm:p-7">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="font-serif-display text-xl font-semibold tracking-tight text-[var(--ink)]">
                    覆盖地区与节点分布
                  </h2>
                  <p className="mt-1 text-xs leading-relaxed text-[var(--ink-2)]">
                    按节点所属地区自动归类，同一组规则适配所有客户端。
                  </p>
                </div>
                <Tag
                  tone="amber"
                  size="md"
                  label={`共 ${data.regions.length} 个地区`}
                  icon="globe"
                />
              </div>

              {data.regions.length > 0 ? (
                <div className="mt-5 flex flex-wrap gap-2">
                  {data.regions.map((item) => (
                    <Tag
                      key={item.region}
                      tone="neutral"
                      size="md"
                      icon="globe"
                      label={`${item.region} · ${item.count}`}
                      className="!border !border-[var(--line)] !bg-[var(--paper)] !px-3 !py-1 !text-xs !text-[var(--ink)]"
                    />
                  ))}
                </div>
              ) : (
                <p className="mt-4 text-xs text-[var(--ink-3)]">
                  暂无可展示的地区分布信息。
                </p>
              )}
            </div>
          </SpotlightGlareCard>
        </section>

        {/* Onboarding Stepper + Core Capabilities Bento */}
        <div className="space-y-6">
          <section
            id="how-it-works"
            className="scroll-mt-20 rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-6 shadow-[var(--shadow)] sm:p-7"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="font-serif-display text-xl font-semibold tracking-tight text-[var(--ink)]">
                  受邀接入流程
                </h2>
                <p className="mt-1 text-xs text-[var(--ink-2)]">
                  从获取账号到自动周期同步，全程零手工录入节点。
                </p>
              </div>
              <Tag tone="amber" size="sm" label="4 步上手" icon="layers" />
            </div>

            <div className="mt-6 overflow-x-auto pb-1">
              <Stepper
                steps={onboardingSteps}
                current={authed ? 3 : 1}
                className="min-w-[540px]"
              />
            </div>
          </section>

          <section id="features" className="scroll-mt-20">
            <BentoFeatureGrid
              title="四步完成受邀接入"
              description="从获取账号到自动更新订阅，全程零手工配置节点。"
              tiles={bentoTiles}
              onTileClick={handleTileClick}
              className="!border-[var(--line)] !bg-[var(--surface-2)]/45"
            />
          </section>
        </div>

        {/* Supported Clients */}
        {data.clients.length > 0 && (
          <LogoCloud
            kicker="适配主流代理客户端"
            logos={data.clients.map((name) => ({ name }))}
          />
        )}
      </div>
    </PublicShell>
  );
};

export default LandingPage;
