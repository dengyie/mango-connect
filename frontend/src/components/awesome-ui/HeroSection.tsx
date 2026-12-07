// Source: awesome-ui v3.19.0 llms.txt #50
import React from "react";
import { UiIcon } from "./UiIcon";

export interface HeroSectionProps {
  /** Small pill above the headline. */
  eyebrow?: string;
  title: string;
  serifTitle?: boolean;
  description?: string;
  primaryCta?: string;
  secondaryCta?: string;
  /** Short proof points rendered as a check list under the CTAs. */
  highlights?: string[];
  align?: "left" | "center";
  onPrimary?: () => void;
  onSecondary?: () => void;
  className?: string;
}

export const HeroSection: React.FC<HeroSectionProps> = ({
  eyebrow,
  title,
  serifTitle = false,
  description,
  primaryCta,
  secondaryCta,
  highlights = [],
  align = "center",
  onPrimary,
  onSecondary,
  className = "",
}) => {
  const centered = align === "center";
  return (
    <section
      className={`flex flex-col ${centered ? "items-center text-center" : "items-start text-left"} ${className}`}
    >
      {eyebrow && (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--accent)]/25 bg-[var(--accent-wash)] px-3 py-1 text-[11px] font-semibold text-[var(--accent-ink)]">
          <UiIcon name="sparkles" size={12} className="text-[var(--accent)]" />
          {eyebrow}
        </span>
      )}

      <h1
        className={`mt-4 max-w-2xl text-3xl font-semibold tracking-tight text-[var(--ink)] sm:text-5xl sm:leading-[1.12] ${
          serifTitle ? "font-serif-display" : ""
        }`}
      >
        {title}
      </h1>

      {description && (
        <p
          className={`mt-4 max-w-xl text-sm leading-relaxed text-[var(--ink-2)] sm:text-base ${
            centered ? "mx-auto" : ""
          }`}
        >
          {description}
        </p>
      )}

      {(primaryCta || secondaryCta) && (
        <div className={`mt-6 flex flex-wrap items-center gap-2.5 ${centered ? "justify-center" : ""}`}>
          {primaryCta && (
            <button
              type="button"
              onClick={onPrimary}
              className="rounded-xl bg-[var(--accent)] px-5 py-2.5 text-xs font-semibold text-[var(--accent-fg)] shadow-xs transition-colors hover:bg-[var(--accent-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--accent)] focus-visible:ring-offset-2"
            >
              {primaryCta}
            </button>
          )}
          {secondaryCta && (
            <button
              type="button"
              onClick={onSecondary}
              className="rounded-xl border border-[var(--line-2)] bg-[var(--surface)] px-5 py-2.5 text-xs font-semibold text-[var(--ink)] transition-colors hover:bg-[var(--surface-2)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--accent)]"
            >
              {secondaryCta}
            </button>
          )}
        </div>
      )}

      {highlights.length > 0 && (
        <ul className={`mt-6 flex flex-wrap gap-x-5 gap-y-2 ${centered ? "justify-center" : ""}`}>
          {highlights.map((item) => (
            <li key={item} className="flex items-center gap-1.5 text-xs text-[var(--ink-2)]">
              <UiIcon name="check" size={13} className="shrink-0 text-[var(--ok)]" />
              {item}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
};

export default HeroSection;
