// Source: awesome-ui v3.19.0 llms.txt #271
import React from "react";

export type RingTone = "accent" | "emerald" | "amber" | "rose" | "sky" | "indigo" | "violet";

export interface ActivityRing {
  id: string;
  label: string;
  value: number;
  goal: number;
  /** Unit printed after the numbers, e.g. "GiB" / "天" / "个". */
  unit?: string;
  tone?: RingTone;
}

export interface ActivityRingsProps {
  /** 1–4 rings, drawn outermost first. */
  rings: ActivityRing[];
  /** Overall square size in px. */
  size?: number;
  strokeWidth?: number;
  /** Gap between ring bands in px. */
  gap?: number;
  legend?: boolean;
  /** Optional caption under the legend. */
  caption?: string;
  className?: string;
}

const DEFAULT_RING_COLORS = ["var(--accent)", "var(--ok)", "var(--warn)", "var(--bad)"];

const TONES: Record<RingTone, string> = {
  accent: "var(--accent)",
  emerald: "var(--ok)",
  amber: "var(--warn)",
  rose: "var(--bad)",
  sky: "var(--warn)",
  indigo: "var(--accent)",
  violet: "var(--accent)",
};

const fmt = (n: number): string => (Number.isFinite(n) ? n.toLocaleString("en-US") : "0");

export const ActivityRings: React.FC<ActivityRingsProps> = ({
  rings,
  size = 164,
  strokeWidth = 13,
  gap = 4,
  legend = true,
  caption,
  className = "",
}) => {
  const list = rings.slice(0, 4);
  if (!list.length) return null;

  const center = size / 2;
  const ringStep = strokeWidth + gap;

  return (
    <div
      data-activity-rings
      className={`flex flex-col items-center gap-4 rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow)] sm:flex-row sm:items-center sm:gap-6 ${className}`}
    >
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        role="img"
        aria-label={list.map((ring) => `${ring.label} ${fmt(ring.value)} / ${fmt(ring.goal)}`).join("，")}
        className="shrink-0"
      >
        {list.map((ring, index) => {
          const radius = center - strokeWidth / 2 - index * ringStep;
          const circumference = 2 * Math.PI * radius;
          const goal = ring.goal > 0 ? ring.goal : 1;
          const ratio = Math.max(0, Math.min(1, ring.value / goal));
          const color = ring.tone
            ? TONES[ring.tone] ?? DEFAULT_RING_COLORS[index % DEFAULT_RING_COLORS.length]
            : DEFAULT_RING_COLORS[index % DEFAULT_RING_COLORS.length];
          return (
            <g key={ring.id} data-ring-id={ring.id} data-ring-ratio={ratio.toFixed(3)}>
              <circle
                cx={center}
                cy={center}
                r={radius}
                fill="none"
                strokeWidth={strokeWidth}
                className="stroke-[var(--surface-2)]"
              />
              <circle
                cx={center}
                cy={center}
                r={radius}
                fill="none"
                stroke={color}
                strokeWidth={strokeWidth}
                strokeLinecap="round"
                strokeDasharray={`${circumference} ${circumference}`}
                strokeDashoffset={circumference * (1 - ratio)}
                transform={`rotate(-90 ${center} ${center})`}
              />
            </g>
          );
        })}
      </svg>

      {legend && (
        <div className="w-full min-w-0 space-y-2.5">
          {list.map((ring, index) => {
            const goal = ring.goal > 0 ? ring.goal : 1;
            const pct = Math.min(999, Math.round((ring.value / goal) * 100));
            const color = ring.tone
              ? TONES[ring.tone] ?? DEFAULT_RING_COLORS[index % DEFAULT_RING_COLORS.length]
              : DEFAULT_RING_COLORS[index % DEFAULT_RING_COLORS.length];
            const done = pct >= 100;
            return (
              <div key={ring.id} data-ring-legend={ring.id} className="flex items-center justify-between gap-3">
                <span className="flex min-w-0 items-center gap-2">
                  <span
                    aria-hidden="true"
                    className="h-2.5 w-2.5 shrink-0 rounded-full"
                    style={{ backgroundColor: color }}
                  />
                  <span className="truncate text-xs font-medium text-[var(--ink)]">{ring.label}</span>
                </span>
                <span className="flex shrink-0 items-baseline gap-1.5">
                  <span className="tabular text-xs font-semibold text-[var(--ink)]">{fmt(ring.value)}</span>
                  <span className="tabular text-[11px] text-[var(--ink-3)]">
                    / {fmt(ring.goal)}
                    {ring.unit ? ` ${ring.unit}` : ""}
                  </span>
                  <span
                    className={`tabular rounded-full px-1.5 py-0.5 text-[10px] font-semibold ${
                      done
                        ? "bg-[var(--ok-wash)] text-[var(--ok)]"
                        : "bg-[var(--surface-2)] text-[var(--ink-2)]"
                    }`}
                  >
                    {pct}%
                  </span>
                </span>
              </div>
            );
          })}
          {caption ? <p className="text-[11px] leading-4 text-[var(--ink-3)]">{caption}</p> : null}
        </div>
      )}
    </div>
  );
};

export default ActivityRings;
