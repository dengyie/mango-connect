// Source: awesome-ui v3.19.0 llms.txt #164
import React from "react";
import { UiIcon } from "./UiIcon";

export interface ApiKeyRow {
  id: string;
  name: string;
  preview: string;
  created?: string;
  lastUsed?: string;
  status?: "active" | "revoked";
}

export interface ApiKeyTableProps {
  title?: string;
  keys?: ApiKeyRow[];
  createLabel?: string;
  copyLabel?: string;
  actionLabel?: string;
  className?: string;
  onCreate?: () => void;
  onCopy?: (row: ApiKeyRow) => void;
  onRevoke?: (row: ApiKeyRow) => void;
}

/**
 * ApiKeyTable - 密钥/订阅令牌管理表格：展示名称、前缀预览、最近使用时间、状态与操作按钮。
 */
export default function ApiKeyTable({
  title = "订阅令牌",
  keys = [],
  createLabel = "生成新令牌",
  copyLabel = "复制",
  actionLabel = "吊销",
  className = "",
  onCreate,
  onCopy,
  onRevoke,
}: ApiKeyTableProps) {
  const active = keys.filter((k) => k.status !== "revoked").length;
  return (
    <div
      data-api-key-table
      className={`w-full overflow-hidden rounded-2xl border border-[var(--line)] bg-[var(--surface)] shadow-[var(--shadow)] ${className}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)] px-4 py-3.5">
        <h4 className="flex items-center gap-2 text-sm font-semibold text-[var(--ink)]">
          <span>{title}</span>
          <span
            data-api-key-count
            className="tabular rounded-full bg-[var(--surface-2)] px-2 py-0.5 text-[11px] font-medium text-[var(--ink-2)]"
          >
            {active} 有效
          </span>
        </h4>
        {onCreate && (
          <button
            type="button"
            data-api-key-create
            onClick={() => onCreate()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--accent)] px-3 py-1.5 text-xs font-semibold text-[var(--accent-fg)] transition-colors hover:bg-[var(--accent-hover)]"
          >
            <UiIcon name="plus" size={13} />
            <span>{createLabel}</span>
          </button>
        )}
      </div>

      {keys.length === 0 ? (
        <p data-api-key-empty className="px-4 py-8 text-center text-xs text-[var(--ink-3)]">
          暂无令牌记录。
        </p>
      ) : (
        <div className="table-wrap">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--line)] bg-[var(--surface-2)]/50 text-[11px] font-medium text-[var(--ink-3)]">
                <th className="px-4 py-2.5 font-medium">名称</th>
                <th className="px-3 py-2.5 font-medium">前缀</th>
                <th className="px-3 py-2.5 font-medium">最近使用</th>
                <th className="px-4 py-2.5 text-right font-medium">操作</th>
              </tr>
            </thead>
            <tbody data-api-key-list className="divide-y divide-[var(--line)]">
              {keys.map((k) => {
                const revoked = k.status === "revoked";
                const recentText = k.lastUsed || k.created || "—";
                return (
                  <tr key={k.id} data-api-key-row={k.id} className="transition-colors hover:bg-[var(--surface-2)]/40">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <span data-api-key-name className="font-medium text-[var(--ink)]">
                          {k.name}
                        </span>
                        <span
                          data-api-key-status
                          className={`rounded-full px-1.5 py-0.5 text-[10px] font-semibold ${
                            revoked
                              ? "bg-[var(--bad-wash)] text-[var(--bad)]"
                              : "bg-[var(--ok-wash)] text-[var(--ok)]"
                          }`}
                        >
                          {revoked ? "已失效" : "有效"}
                        </span>
                      </div>
                    </td>
                    <td
                      data-api-key-preview
                      className="font-mono-code max-w-[14rem] truncate px-3 py-3 text-[11px] text-[var(--ink-2)]"
                    >
                      {k.preview}
                    </td>
                    <td className="tabular whitespace-nowrap px-3 py-3 text-[11px] text-[var(--ink-2)]">
                      {recentText}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {!revoked && (
                        <div className="inline-flex items-center gap-1.5">
                          {onCopy && (
                            <button
                              type="button"
                              data-api-key-copy
                              onClick={() => onCopy(k)}
                              className="inline-flex items-center gap-1 rounded-lg border border-[var(--line-2)] bg-[var(--surface)] px-2.5 py-1 text-[11px] font-medium text-[var(--ink)] transition-colors hover:bg-[var(--surface-2)]"
                            >
                              <UiIcon name="copy" size={12} />
                              <span>{copyLabel}</span>
                            </button>
                          )}
                          {onRevoke && (
                            <button
                              type="button"
                              data-api-key-revoke
                              onClick={() => onRevoke(k)}
                              className="inline-flex items-center gap-1 rounded-lg border border-[var(--bad)]/30 bg-[var(--bad-wash)]/50 px-2.5 py-1 text-[11px] font-medium text-[var(--bad)] transition-colors hover:bg-[var(--bad-wash)]"
                            >
                              <span>{actionLabel}</span>
                            </button>
                          )}
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export { ApiKeyTable };
