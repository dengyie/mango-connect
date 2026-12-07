// Source: awesome-ui v3.19.0 llms.txt #249
import React, { useState } from "react";

export interface SpendPoint {
  /** x label, e.g. a date like 2026-03-13 */
  label: string;
  value: number;
}

export interface SpendTrendChartProps {
  headline?: string;
  unit?: string;
  unitSuffix?: string;
  granularities?: string[];
  defaultGranularity?: string;
  /** data points per granularity; key must match one of granularities */
  points?: Record<string, SpendPoint[]>;
  /** deterministic max, otherwise derived from data */
  maxY?: number;
  yTicks?: number;
  emptyText?: string;
  onGranularityChange?: (granularity: string) => void;
  className?: string;
}

export default function SpendTrendChart({
  headline = "每日趋势",
  unit = "",
  unitSuffix = "",
  granularities = ["按日", "按周"],
  defaultGranularity,
  points = {},
  maxY,
  yTicks = 4,
  emptyText = "暂无记录",
  onGranularityChange,
  className = "",
}: SpendTrendChartProps) {
  const granularitiesList = granularities.length ? granularities : ["按日"];
  const [granularity, setGranularity] = useState(
    defaultGranularity && granularitiesList.includes(defaultGranularity)
      ? defaultGranularity
      : granularitiesList[0]
  );

  const activeKey = granularitiesList.includes(granularity) ? granularity : granularitiesList[0];
  const data = points[activeKey] ?? [];
  const total = data.reduce((acc, p) => acc + p.value, 0);
  const rawMax = maxY ?? Math.max(...data.map((p) => p.value), 0);
  const max = rawMax > 0 ? rawMax : 1;

  const height = 188;
  const padLeft = 36;
  const padBottom = 26;
  const plotW = 100;

  const ticks = Array.from({ length: yTicks + 1 }, (_, i) => (max / yTicks) * (yTicks - i));

  const switchGranularity = (next: string) => {
    if (next === activeKey || !granularitiesList.includes(next)) return;
    setGranularity(next);
    onGranularityChange?.(next);
  };

  const formatTick = (t: number) => {
    if (t >= 10) return Math.round(t).toString();
    if (t >= 1) return t.toFixed(1).replace(/\.0$/, "");
    if (t > 0) return t.toFixed(2).replace(/0$/, "");
    return "0";
  };

  return (
    <div
      data-spend-trend-chart
      className={`rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow)] ${className}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p data-spend-trend-title className="text-sm font-semibold text-[var(--ink)]">
          {headline}
        </p>
        {granularitiesList.length > 1 && (
          <div
            data-spend-trend-granularity
            role="tablist"
            aria-label="统计粒度"
            className="flex items-center rounded-lg border border-[var(--line)] bg-[var(--surface-2)] p-0.5"
          >
            {granularitiesList.map((g) => (
              <button
                key={g}
                type="button"
                role="tab"
                aria-selected={g === activeKey}
                data-spend-trend-granularity-option={g}
                onClick={() => switchGranularity(g)}
                className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition-colors ${
                  g === activeKey
                    ? "bg-[var(--surface)] text-[var(--ink)] shadow-xs font-semibold"
                    : "text-[var(--ink-2)] hover:text-[var(--ink)]"
                }`}
              >
                {g}
              </button>
            ))}
          </div>
        )}
      </div>

      <p data-spend-trend-total className="font-mono-code tabular mt-1.5 text-2xl font-semibold text-[var(--ink)]">
        {unit}
        {total.toFixed(2)}
        {unitSuffix ? (
          <span className="ml-1 text-sm font-medium text-[var(--ink-2)]">{unitSuffix}</span>
        ) : null}
        <span className="ml-2 font-sans text-xs font-normal text-[var(--ink-3)]">
          合计 · {activeKey}
        </span>
      </p>

      <div className="relative mt-4" style={{ height }}>
        <svg
          data-spend-trend-svg
          width="100%"
          height={height}
          viewBox={`0 0 ${padLeft + plotW} ${height}`}
          preserveAspectRatio="none"
          role="img"
          aria-label={`${headline} ${activeKey} 柱状图`}
        >
          {/* y axis grid */}
          {ticks.map((_, i) => {
            const y = 8 + ((height - padBottom - 16) * i) / yTicks;
            return (
              <line
                key={i}
                x1={padLeft}
                x2={padLeft + plotW}
                y1={y}
                y2={y}
                stroke="var(--line-2)"
                strokeOpacity={0.55}
                strokeDasharray="3 4"
                vectorEffect="non-scaling-stroke"
              />
            );
          })}

          {/* bars */}
          {data.map((p, i) => {
            const n = data.length;
            const slot = plotW / n;
            const bw = Math.min(slot * 0.5, 7);
            const x = padLeft + slot * i + (slot - bw) / 2;
            const h = Math.max((p.value / max) * (height - padBottom - 16), p.value > 0 ? 3 : 0);
            const y = height - padBottom - h;
            return (
              <rect
                key={`${p.label}-${i}`}
                data-spend-trend-bar={p.label}
                x={x}
                y={y}
                width={bw}
                height={h}
                rx={1.5}
                fill="var(--accent)"
                opacity={p.value > 0 ? 0.9 : 0.2}
              >
                <title>{`${p.label}: ${unit}${p.value.toFixed(2)}${unitSuffix}`}</title>
              </rect>
            );
          })}
          {data.length === 0 ? (
            <text
              x={padLeft + plotW / 2}
              y={height / 2}
              textAnchor="middle"
              fontSize="10"
              fill="var(--ink-3)"
            >
              {emptyText}
            </text>
          ) : null}
        </svg>

        {/* y/x tick labels as HTML overlay so preserveAspectRatio never stretches text */}
        <div className="pointer-events-none absolute inset-0">
          {ticks.map((t, i) => {
            const y = 8 + ((height - padBottom - 16) * i) / yTicks;
            return (
              <span
                key={`label-${i}`}
                className="tabular absolute left-0 w-7 -translate-y-1/2 text-right text-[10px] leading-none text-[var(--ink-3)]"
                style={{ top: `${(y / height) * 100}%` }}
              >
                {formatTick(t)}
              </span>
            );
          })}
          {data.map((p, i) => {
            const n = data.length;
            const showLabel = n <= 10 || i === 0 || i === n - 1 || i % Math.ceil(n / 7) === 0;
            if (!showLabel) return null;
            const slot = plotW / n;
            const midX = padLeft + slot * i + slot / 2;
            const shortLabel = p.label.length > 5 && /^\d{4}-/.test(p.label) ? p.label.slice(5) : p.label;
            return (
              <span
                key={`x-${p.label}-${i}`}
                className="tabular absolute -translate-x-1/2 whitespace-nowrap text-[10px] leading-none text-[var(--ink-3)]"
                style={{
                  top: `${((height - padBottom + 10) / height) * 100}%`,
                  left: `${(midX / (padLeft + plotW)) * 100}%`,
                }}
              >
                {shortLabel}
              </span>
            );
          })}
        </div>
      </div>
    </div>
  );
}

export { SpendTrendChart };
