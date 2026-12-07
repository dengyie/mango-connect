// Source: awesome-ui v3.19.0 llms.txt #81
import React from "react";
import { UiIcon } from "./UiIcon";

export interface TimeframePickerProps {
  presets?: string[];
  value?: string;
  rangeLabel?: string;
  disabled?: boolean;
  onChange?: (value: string) => void;
  onStep?: (direction: -1 | 1, value: string) => void;
  className?: string;
}

export const TimeframePicker: React.FC<TimeframePickerProps> = ({
  presets = ["Today", "7d", "30d", "90d", "12mo"],
  value,
  rangeLabel,
  disabled = false,
  onChange,
  onStep,
  className = "",
}) => {
  const current = value ?? presets[0] ?? "";

  return (
    <div
      data-timeframe-picker
      role="group"
      aria-label="Timeframe"
      className={`flex flex-wrap items-center gap-2 ${className}`}
    >
      <div className="flex items-center overflow-hidden rounded-xl border border-[var(--line-2)] bg-[var(--surface)]">
        {presets.map((preset) => {
          const active = preset === current;
          return (
            <button
              key={preset}
              type="button"
              data-preset={preset}
              aria-pressed={active ? "true" : "false"}
              disabled={disabled}
              onClick={() => onChange?.(preset)}
              className={`px-3 py-1.5 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[var(--accent)] ${
                active
                  ? "bg-[var(--accent)] font-semibold text-[var(--accent-fg)]"
                  : "text-[var(--ink-2)] hover:bg-[var(--surface-2)] hover:text-[var(--ink)]"
              } ${disabled ? "cursor-not-allowed opacity-50" : ""}`}
            >
              {preset}
            </button>
          );
        })}
      </div>
      <div className="flex items-center overflow-hidden rounded-xl border border-[var(--line-2)] bg-[var(--surface)]">
        <button
          type="button"
          data-step="-1"
          aria-label="上一周期"
          disabled={disabled}
          onClick={() => onStep?.(-1, current)}
          className="px-2 py-1.5 text-[var(--ink-2)] transition-colors hover:bg-[var(--surface-2)] hover:text-[var(--ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[var(--accent)]"
        >
          <UiIcon name="chevron-left" size={13} />
        </button>
        {rangeLabel ? (
          <span className="tabular flex items-center gap-1.5 border-x border-[var(--line)] px-3 py-1.5 text-xs font-medium text-[var(--ink)]">
            <UiIcon name="calendar" size={12} className="text-[var(--ink-3)]" />
            {rangeLabel}
          </span>
        ) : null}
        <button
          type="button"
          data-step="1"
          aria-label="下一周期"
          disabled={disabled}
          onClick={() => onStep?.(1, current)}
          className="px-2 py-1.5 text-[var(--ink-2)] transition-colors hover:bg-[var(--surface-2)] hover:text-[var(--ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[var(--accent)]"
        >
          <UiIcon name="chevron-right" size={13} />
        </button>
      </div>
    </div>
  );
};

export default TimeframePicker;
