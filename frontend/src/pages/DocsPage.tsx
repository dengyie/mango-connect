import React, { useMemo, useState } from "react";
import { AppShell } from "../layout/AppShell";
import { PageHeader } from "../components/awesome-ui/PageHeader";
import { SegmentedControl, type SegmentOption } from "../components/awesome-ui/SegmentedControl";
import { CodeBlock } from "../components/awesome-ui/CodeBlock";
import { Tag } from "../components/awesome-ui/Tag";
import ApiReferenceViewer from "../components/awesome-ui/ApiReferenceViewer";
import { UiIcon } from "../components/awesome-ui/UiIcon";
import type { PageBootstrap } from "../types/bootstrap";

export interface DocsPageProps {
  data: Extract<PageBootstrap, { page: "docs" }>;
}

const SUBSCRIPTION_CLI_SNIPPET = `# 测试 Clash / Mihomo 订阅输出（查看响应头 Subscription-Userinfo 与节点数）
curl -fsSLI "https://<domain>/sub/<token>?target=clash"

# 获取 Sing-Box JSON 配置并校验格式
curl -fsSL "https://<domain>/sub/<token>?target=singbox" | jq '.outbounds | length'

# 获取通用 Base64 URI 列表并解码预览
curl -fsSL "https://<domain>/sub/<token>?target=uri" | base64 -d`;

export const DocsPage: React.FC<DocsPageProps> = ({ data }) => {
  const [activeAnchor, setActiveAnchor] = useState<string>(
    data.sections[0] ? `doc-${data.sections[0].key}` : "api-reference"
  );
  const [selectedSpecId, setSelectedSpecId] = useState<string>(
    data.apiSpecs[0]?.id ?? ""
  );

  const specOptions = useMemo<SegmentOption[]>(
    () =>
      data.apiSpecs.map((spec) => ({
        value: spec.id,
        label: spec.title || spec.id,
      })),
    [data.apiSpecs]
  );

  const activeSpec = useMemo(
    () =>
      data.apiSpecs.find((s) => s.id === selectedSpecId) ?? data.apiSpecs[0],
    [data.apiSpecs, selectedSpecId]
  );

  const tocItems = useMemo(
    () => [
      ...data.sections.map((sec) => ({
        id: `doc-${sec.key}`,
        label: sec.title,
      })),
      ...(data.apiSpecs.length > 0
        ? [{ id: "api-reference", label: "订阅接口参考 (/sub)" }]
        : []),
      { id: "doc-snippets", label: "命令行验证示例" },
    ],
    [data.sections, data.apiSpecs.length]
  );

  return (
    <AppShell role={data.role} active="docs" logoutCsrf={data.logoutCsrf}>
      <div className="space-y-6">
        <PageHeader
          title="技术文档"
          description="订阅格式说明、令牌鉴权规则、3x-ui 逐字节对齐机制与多客户端适配接口。"
          actions={[
            { label: "返回我的面板", variant: "secondary", icon: "arrow-left" },
          ]}
          onAction={() => window.location.assign("/dashboard")}
        />

        {/* Responsive 2-column layout: sticky TOC + main docs content */}
        <div className="grid grid-cols-1 gap-8 lg:grid-cols-[210px_minmax(0,1fr)]">
          {/* TOC Rail */}
          <aside className="lg:sticky lg:top-8 lg:self-start">
            <div className="rounded-xl border border-[var(--line)] bg-[var(--paper-raised)] p-4">
              <p className="text-[11px] font-bold uppercase tracking-wider text-[var(--ink-3)]">
                目录导航
              </p>
              <nav aria-label="文档目录" className="mt-2.5 flex flex-wrap gap-1.5 lg:flex-col lg:gap-1">
                {tocItems.map((item) => {
                  const isActive = activeAnchor === item.id;
                  return (
                    <a
                      key={item.id}
                      href={`#${item.id}`}
                      onClick={() => setActiveAnchor(item.id)}
                      className={`rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors hover:no-underline ${
                        isActive
                          ? "bg-[var(--accent-wash)] text-[var(--accent-ink)]"
                          : "text-[var(--ink-2)] hover:bg-[var(--paper-2)] hover:text-[var(--ink)]"
                      }`}
                    >
                      {item.label}
                    </a>
                  );
                })}
              </nav>
            </div>
          </aside>

          {/* Main Documentation Column */}
          <div className="select-text min-w-0 space-y-8">
            {data.sections.map((sec) => (
              <section
                key={sec.key}
                id={`doc-${sec.key}`}
                className="scroll-mt-20 rounded-2xl border border-[var(--line)] bg-[var(--paper-raised)] p-5 shadow-xs sm:p-6"
              >
                <div className="flex items-center justify-between gap-2 border-b border-[var(--line)] pb-3">
                  <h2 className="flex items-center gap-2 text-base font-semibold text-[var(--ink)]">
                    <UiIcon
                      name="file-text"
                      size={16}
                      className="text-[var(--accent)]"
                    />
                    <span>{sec.title}</span>
                  </h2>
                  <Tag tone="neutral" size="sm" label={sec.key} />
                </div>

                <div className="mt-4 divide-y divide-[var(--line)]">
                  {sec.items.map((item, idx) => (
                    <div
                      key={`${sec.key}-${idx}`}
                      className="endpoint space-y-1.5 py-3 first:pt-0 last:pb-0"
                    >
                      <div>
                        <code className="inline-block max-w-full break-all rounded-md border border-[var(--line)] bg-[var(--paper)] px-2 py-0.5 font-mono text-xs font-semibold text-[var(--accent-ink)]">
                          {item.endpoint}
                        </code>
                      </div>
                      <p className="text-xs leading-relaxed text-[var(--ink-2)]">
                        {item.description}
                      </p>
                    </div>
                  ))}
                </div>
              </section>
            ))}

            {/* Interactive ApiReferenceViewer for /sub/<token> formats */}
            {activeSpec && (
              <section
                id="api-reference"
                className="scroll-mt-20 space-y-4 rounded-2xl border border-[var(--line)] bg-[var(--paper-raised)] p-5 shadow-xs sm:p-6"
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="flex items-center gap-2 text-base font-semibold text-[var(--ink)]">
                      <UiIcon
                        name="code"
                        size={16}
                        className="text-[var(--accent)]"
                      />
                      <span>订阅接口参考（/sub/&lt;token&gt;）</span>
                    </h2>
                    <p className="mt-0.5 text-xs text-[var(--ink-3)]">
                      切换目标格式查看请求参数、响应头与配置输出样例。
                    </p>
                  </div>
                </div>

                {specOptions.length > 1 && (
                  <div className="overflow-x-auto pb-1">
                    <SegmentedControl
                      options={specOptions}
                      value={activeSpec.id}
                      onChange={(val) => setSelectedSpecId(val)}
                      size="sm"
                      ariaLabel="选择订阅格式接口规范"
                      className="min-w-max"
                    />
                  </div>
                )}

                <ApiReferenceViewer
                  key={activeSpec.id}
                  title={activeSpec.title}
                  method={activeSpec.method}
                  endpoint={activeSpec.endpoint}
                  paramsTitle={activeSpec.paramsTitle || "查询参数"}
                  params={activeSpec.params}
                  responsesTitle={activeSpec.responsesTitle || "响应示例"}
                  responses={activeSpec.responses}
                  languages={activeSpec.languages}
                  activeLanguageId={activeSpec.languages?.[0]?.id || "cli"}
                  responseTitle={activeSpec.responseTitle}
                />
              </section>
            )}

            {/* Quick CLI CodeBlock snippets */}
            <section
              id="doc-snippets"
              className="scroll-mt-20 space-y-3 rounded-2xl border border-[var(--line)] bg-[var(--paper-raised)] p-5 shadow-xs sm:p-6"
            >
              <div className="flex items-center gap-2">
                <UiIcon
                  name="terminal"
                  size={16}
                  className="text-[var(--accent)]"
                />
                <h2 className="text-base font-semibold text-[var(--ink)]">
                  命令行调试与格式验证
                </h2>
              </div>
              <p className="text-xs text-[var(--ink-2)]">
                使用 curl 核验订阅响应头（如{" "}
                <code className="rounded bg-[var(--paper)] px-1 py-0.5 font-mono text-[11px]">
                  Subscription-Userinfo
                </code>
                ）与目标配置内容：
              </p>
              <CodeBlock
                filename="verify-subscription.sh"
                language="bash"
                code={SUBSCRIPTION_CLI_SNIPPET}
                showCopy
              />
            </section>
          </div>
        </div>
      </div>
    </AppShell>
  );
};

export default DocsPage;
