// Source: awesome-ui v3.19.0 llms.txt #10
import React, { useCallback, useEffect, useState } from "react";
import { Sun, Moon, Monitor } from "./UiIcon";

export type ThemeMode = "auto" | "light" | "dark";

export interface ThemeToggleProps {
  storageKey?: string;
  onChange?: (mode: ThemeMode, resolved: "light" | "dark") => void;
  className?: string;
}

const getSystemPrefersDark = (): boolean =>
  typeof window !== "undefined" &&
  typeof window.matchMedia === "function" &&
  window.matchMedia("(prefers-color-scheme: dark)").matches;

export const ThemeToggle: React.FC<ThemeToggleProps> = ({
  storageKey = "mango-connect-theme",
  onChange,
  className = "",
}) => {
  const [mode, setMode] = useState<ThemeMode>("auto");

  const resolveTheme = useCallback((m: ThemeMode): "light" | "dark" => {
    if (m === "light" || m === "dark") return m;
    return getSystemPrefersDark() ? "dark" : "light";
  }, []);

  const syncDom = useCallback(
    (nextMode: ThemeMode, persist: boolean) => {
      const resolved = resolveTheme(nextMode);
      const root = document.documentElement;
      root.dataset.theme = nextMode;
      root.dataset.resolvedTheme = resolved;
      root.style.colorScheme = resolved;
      if (resolved === "dark") {
        root.classList.add("dark");
      } else {
        root.classList.remove("dark");
      }
      const meta = document.querySelector('meta[name="theme-color"]');
      if (meta) {
        meta.setAttribute("content", resolved === "dark" ? "#14171c" : "#f6f3ec");
      }
      setMode(nextMode);
      if (persist) {
        try {
          localStorage.setItem(storageKey, nextMode);
        } catch {
          // Ignore storage quota/security errors
        }
      }
      if (typeof window !== "undefined") {
        window.dispatchEvent(
          new CustomEvent("mango-connect-theme-change", {
            detail: { mode: nextMode, resolved },
          })
        );
      }
      if (onChange) onChange(nextMode, resolved);
    },
    [onChange, resolveTheme, storageKey]
  );

  const applyTheme = useCallback(
    (nextMode: ThemeMode) => {
      syncDom(nextMode, true);
    },
    [syncDom]
  );

  useEffect(() => {
    let saved: ThemeMode = "auto";
    try {
      const raw = localStorage.getItem(storageKey);
      if (raw === "auto" || raw === "light" || raw === "dark") {
        saved = raw;
      }
    } catch {
      // Ignore storage access errors
    }
    syncDom(saved, false);
  }, [storageKey, syncDom]);

  useEffect(() => {
    if (mode !== "auto") return;
    if (typeof window === "undefined" || typeof window.matchMedia !== "function") return;
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const handleChange = () => syncDom("auto", false);
    if (typeof mq.addEventListener === "function") {
      mq.addEventListener("change", handleChange);
      return () => mq.removeEventListener("change", handleChange);
    }
    mq.addListener(handleChange);
    return () => mq.removeListener(handleChange);
  }, [mode, syncDom]);

  return (
    <div
      className={`inline-flex items-center p-1 rounded-xl bg-zinc-100 dark:bg-zinc-800/80 border border-zinc-200/80 dark:border-zinc-700/80 text-xs font-medium text-zinc-500 dark:text-zinc-400 select-none ${className}`}
      role="group"
      aria-label="主题切换"
    >
      <button
        type="button"
        data-mode="auto"
        aria-pressed={mode === "auto"}
        onClick={() => applyTheme("auto")}
        className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg transition-all ${
          mode === "auto"
            ? "bg-white dark:bg-zinc-900 text-zinc-900 dark:text-zinc-100 shadow-xs font-semibold"
            : "hover:text-zinc-900 dark:hover:text-zinc-100"
        }`}
        title="跟随系统"
      >
        <Monitor className="w-3.5 h-3.5" />
        <span>自动</span>
      </button>

      <button
        type="button"
        data-mode="light"
        aria-pressed={mode === "light"}
        onClick={() => applyTheme("light")}
        className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg transition-all ${
          mode === "light"
            ? "bg-white dark:bg-zinc-900 text-zinc-900 dark:text-zinc-100 shadow-xs font-semibold"
            : "hover:text-zinc-900 dark:hover:text-zinc-100"
        }`}
        title="浅色主题"
      >
        <Sun className="w-3.5 h-3.5" />
        <span>浅色</span>
      </button>

      <button
        type="button"
        data-mode="dark"
        aria-pressed={mode === "dark"}
        onClick={() => applyTheme("dark")}
        className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg transition-all ${
          mode === "dark"
            ? "bg-white dark:bg-zinc-900 text-zinc-900 dark:text-zinc-100 shadow-xs font-semibold"
            : "hover:text-zinc-900 dark:hover:text-zinc-100"
        }`}
        title="深色主题"
      >
        <Moon className="w-3.5 h-3.5" />
        <span>深色</span>
      </button>
    </div>
  );
};
