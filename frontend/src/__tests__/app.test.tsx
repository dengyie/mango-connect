import "./setup";
import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../App";
import { AppShell } from "../layout/AppShell";
import { QrImportCard } from "../components/QrImportCard";
import type { PageBootstrap, QrTarget } from "../types/bootstrap";

const SAMPLE_SVG =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10" fill="#000"/></svg>';

const SEVEN_QR_TARGETS: QrTarget[] = [
  { key: "clash", label: "Clash / Mihomo", payload: "https://sub.example.test/sub/tok123?target=clash", desc: "Clash 系列客户端", svg: SAMPLE_SVG },
  { key: "singbox", label: "Sing-Box", payload: "https://sub.example.test/sub/tok123?target=singbox", desc: "Sing-Box JSON 订阅", svg: SAMPLE_SVG },
  { key: "surge", label: "Surge", payload: "https://sub.example.test/sub/tok123?target=surge", desc: "Surge 托管配置", svg: SAMPLE_SVG },
  { key: "qx", label: "Quantumult X", payload: "https://sub.example.test/sub/tok123?target=qx", desc: "Quantumult X 订阅", svg: SAMPLE_SVG },
  { key: "shadowrocket", label: "Shadowrocket", payload: "sub://aHR0cHM6Ly9zdWIuZXhhbXBsZS50ZXN0", desc: "小火箭扫码导入", svg: SAMPLE_SVG },
  { key: "v2rayng", label: "v2rayNG", payload: "https://sub.example.test/sub/tok123?target=uri", desc: "v2rayNG 通用订阅", svg: SAMPLE_SVG },
  { key: "uri", label: "通用 URI", payload: "https://sub.example.test/sub/tok123?target=uri&raw=1", desc: "Base64 URI 列表", svg: SAMPLE_SVG },
];

const SAMPLE_CLIENT_LINKS = [
  { key: "clash", name: "Clash Verge Rev", href: "clash://install-config?url=https%3A%2F%2Fsub.example.test%2Fsub%2Ftok123" },
  { key: "shadowrocket", name: "Shadowrocket", href: "shadowrocket://add/sub://example" },
  { key: "singbox", name: "Sing-Box", href: "sing-box://import-remote-profile?url=https%3A%2F%2Fsub.example.test%2Fsub%2Ftok123" },
];

function mockClipboard() {
  const writeText = vi.fn().mockResolvedValue(undefined);
  Object.defineProperty(navigator, "clipboard", {
    configurable: true,
    writable: true,
    value: { writeText },
  });
  return writeText;
}

beforeEach(() => {
  vi.spyOn(HTMLFormElement.prototype, "submit").mockImplementation(() => undefined);
});

describe("1. All 10 Pages Render Cleanly & Interactive Flows", () => {
  describe("LandingPage", () => {
    const baseLanding: Omit<Extract<PageBootstrap, { page: "landing" }>, "role"> = {
      page: "landing",
      logoutCsrf: "csrf-landing",
      nodeCount: 18,
      regions: [
        { region: "香港", count: 6 },
        { region: "日本", count: 8 },
        { region: "新加坡", count: 4 },
      ],
      clients: ["Clash Verge Rev", "FlClash", "Shadowrocket"],
      formatCount: 5,
    };

    it("renders anon landing in PublicShell without sidebar, /clients, 进入用户中心, or mango-share, and shows /login CTA + core bands", () => {
      render(<App bootstrap={{ ...baseLanding, role: "anon" }} />);

      // PublicShell top Navbar + FooterSection, NO 248px sidebar
      expect(document.querySelector("[data-side-nav]")).not.toBeInTheDocument();
      expect(document.querySelector("header nav")).toBeInTheDocument();
      expect(document.querySelector("footer")).toBeInTheDocument();

      expect(
        screen.getByText("受邀制节点订阅，配置下载与节点现状都在用户中心")
      ).toBeInTheDocument();

      // Absent for anon
      expect(document.querySelectorAll('a[href="/clients"]').length).toBe(0);
      expect(screen.queryByText("进入用户中心")).not.toBeInTheDocument();
      expect(document.body.textContent).not.toMatch(/mango-share/i);

      // /login CTA & nav link + invite hint
      expect(screen.getByRole("button", { name: "登录" })).toBeInTheDocument();
      expect(document.querySelector('header a[href="/login"]')).toBeInTheDocument();
      expect(screen.getByText("未获取链接？联系分享者。")).toBeInTheDocument();

      // StatsBand, Stepper, BentoFeatureGrid (UiIcons, zero emojis), LogoCloud
      expect(document.querySelector("[data-stats-band]")).toBeInTheDocument();
      expect(screen.getByText("受邀接入流程")).toBeInTheDocument();
      expect(screen.getByText("获取受邀账号")).toBeInTheDocument();

      const bentoGrid = document.querySelector("[data-bento-grid]") as HTMLElement;
      expect(bentoGrid).toBeInTheDocument();
      expect(bentoGrid.querySelectorAll("[data-bento-icon] svg").length).toBe(4);
      expect(bentoGrid.textContent).not.toMatch(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u);

      expect(document.querySelector("[data-logocloud]")).toBeInTheDocument();
    });

    it("renders user landing with PublicShell top nav & footer links (/dashboard, /nodes, /clients) and working CTA", async () => {
      const user = userEvent.setup();
      const assignSpy = vi.fn();
      vi.stubGlobal("location", { ...window.location, assign: assignSpy });

      render(<App bootstrap={{ ...baseLanding, role: "user" }} />);

      expect(document.querySelector("[data-side-nav]")).not.toBeInTheDocument();

      const primaryCta = screen.getByRole("button", { name: "进入用户中心" });
      expect(primaryCta).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "节点现状" })).toBeInTheDocument();

      expect(document.querySelector('header nav a[href="/dashboard"]')).toBeInTheDocument();
      expect(document.querySelector('header nav a[href="/nodes"]')).toBeInTheDocument();
      expect(document.querySelector('header nav a[href="/clients"]')).toBeInTheDocument();
      expect(document.querySelector('footer a[href="/dashboard"]')).toBeInTheDocument();
      expect(document.querySelector('footer a[href="/nodes"]')).toBeInTheDocument();
      expect(document.querySelector('footer a[href="/clients"]')).toBeInTheDocument();

      await user.click(primaryCta);
      expect(assignSpy).toHaveBeenCalledWith("/dashboard");
    });

    it("renders admin landing with /dashboard, /nodes, /clients, and admin nav/footer routes", async () => {
      const user = userEvent.setup();
      const assignSpy = vi.fn();
      vi.stubGlobal("location", { ...window.location, assign: assignSpy });

      render(<App bootstrap={{ ...baseLanding, role: "admin" }} />);

      const primaryCta = screen.getByRole("button", { name: "进入用户中心" });
      expect(primaryCta).toBeInTheDocument();
      expect(document.querySelector('header nav a[href="/dashboard"]')).toBeInTheDocument();
      expect(document.querySelector('header nav a[href="/nodes"]')).toBeInTheDocument();
      expect(document.querySelector('header nav a[href="/clients"]')).toBeInTheDocument();
      expect(document.querySelector('header nav a[href="/admin"]')).toBeInTheDocument();
      expect(document.querySelector('footer a[href="/admin"]')).toBeInTheDocument();
      expect(document.querySelector('footer a[href="/admin/audit"]')).toBeInTheDocument();
      expect(screen.getAllByText("用户管理").length).toBeGreaterThanOrEqual(1);

      await user.click(primaryCta);
      expect(assignSpy).toHaveBeenCalledWith("/dashboard");
    });
  });

  describe("LoginPage", () => {
    it("renders login form with csrf, error banner, username/password fields, and no theme toggle or /clients", () => {
      render(
        <App
          bootstrap={{
            page: "login",
            csrf: "login-csrf-token",
            error: "用户名或密码错误",
            username: "alice",
            brandName: "mango-connect",
          }}
        />
      );

      const form = document.querySelector('form[method="post"][action="/login"]');
      expect(form).toBeInTheDocument();

      const csrfInput = form?.querySelector('input[name="csrf"]') as HTMLInputElement;
      expect(csrfInput).toBeInTheDocument();
      expect(csrfInput.value).toBe("login-csrf-token");

      expect(screen.getByText("无法登录")).toBeInTheDocument();
      expect(screen.getByText("用户名或密码错误")).toBeInTheDocument();

      const usernameInput = document.getElementById("f-user") as HTMLInputElement;
      const passwordInput = document.getElementById("f-pass") as HTMLInputElement;
      expect(usernameInput).toBeInTheDocument();
      expect(usernameInput).toHaveAttribute("name", "username");
      expect(usernameInput.value).toBe("alice");
      expect(passwordInput).toBeInTheDocument();
      expect(passwordInput).toHaveAttribute("name", "password");
      expect(passwordInput.type).toBe("password");

      expect(screen.getByText(/受邀制私有节点订阅 · 3x-ui 逐字节对齐/)).toBeInTheDocument();
      expect(document.querySelector('[data-mode="dark"]')).not.toBeInTheDocument();
      expect(document.querySelector('a[href="/clients"]')).not.toBeInTheDocument();
    });
  });

  describe("DashboardPage", () => {
    const dashboardData: Extract<PageBootstrap, { page: "dashboard" }> = {
      page: "dashboard",
      role: "user",
      logoutCsrf: "logout-csrf",
      csrf: "dash-csrf",
      user: {
        id: "u-1",
        username: "alice",
        role: "user",
        status: "active",
        quotaBytes: 100 * 1024 ** 3,
        usedBytes: 25 * 1024 ** 3,
        expireTs: Math.floor(Date.now() / 1000) + 20 * 86400,
        cycleStart: Math.floor(Date.now() / 1000) - 10 * 86400,
        resetDay: 1,
        email: "alice@example.test",
      },
      statusReason: "",
      subUrl: "https://sub.example.test/sub/tok123",
      subKind: "token",
      exportUrl: "/sub/download",
      clientLinks: SAMPLE_CLIENT_LINKS,
      qrTargets: SEVEN_QR_TARGETS,
      nodeCount: 16,
      lastUsed: Math.floor(Date.now() / 1000) - 3600,
      cycleStart: Math.floor(Date.now() / 1000) - 10 * 86400,
      nextReset: "2026-06-01",
      resetDay: 1,
      msg: "",
      err: "",
    };

    it("renders ProfileHeader, 4 StatCards, UsageMeter + ActivityRings, ResourceList, OnboardingChecklist, single LiquidGlass with flat QrImportCard, regen ConfirmDialog, and password form", async () => {
      const user = userEvent.setup();
      const writeText = mockClipboard();

      render(<App bootstrap={dashboardData} />);

      // ProfileHeader (username, role/status tags, shortcut links)
      expect(screen.getByRole("heading", { level: 1, name: "alice" })).toBeInTheDocument();
      expect(screen.getByText("成员")).toBeInTheDocument();
      expect(screen.getAllByText("状态正常").length).toBeGreaterThanOrEqual(1);
      const shortcutNav = screen.getByRole("navigation", { name: "快捷入口" });
      expect(shortcutNav.querySelector('a[href="/dashboard/usage"]')).toBeInTheDocument();
      expect(shortcutNav.querySelector('a[href="/nodes"]')).toBeInTheDocument();

      // 4 StatCards + UsageMeter + ActivityRings
      expect(screen.getByText("本期用量")).toBeInTheDocument();
      expect(screen.getByText("到期时间")).toBeInTheDocument();
      expect(screen.getByText("下次重置")).toBeInTheDocument();
      expect(screen.getAllByText(/分享节点/).length).toBeGreaterThanOrEqual(2);
      expect(screen.getByText("本期流量配额")).toBeInTheDocument();

      const activityRings = document.querySelector("[data-activity-rings]") as HTMLElement;
      expect(activityRings).toBeInTheDocument();
      expect(within(activityRings).getByText("本期已用流量")).toBeInTheDocument();
      expect(within(activityRings).getByText("当月周期进度")).toBeInTheDocument();
      expect(within(activityRings).getByText("分享节点覆盖")).toBeInTheDocument();

      // ResourceList format downloads + Download yml + client links
      const resourceList = document.querySelector("[data-resource-list]") as HTMLElement;
      expect(resourceList).toBeInTheDocument();
      expect(within(resourceList).getByText("Sing-Box JSON")).toBeInTheDocument();
      expect(document.querySelector('a[href="/sub/download?fmt=singbox"]')).toBeInTheDocument();
      expect(document.querySelector('a[href="/sub/download?fmt=surge"]')).toBeInTheDocument();

      const downloadLink = document.querySelector('a[href="/sub/download"]');
      expect(downloadLink).toBeInTheDocument();
      expect(downloadLink).toHaveTextContent("下载 yml");
      expect(screen.getByText("Clash Verge Rev")).toBeInTheDocument();

      // OnboardingChecklist
      expect(screen.getByText("快速上手指南")).toBeInTheDocument();
      expect(screen.getByText("安装客户端")).toBeInTheDocument();
      expect(screen.getByText("导入订阅链接")).toBeInTheDocument();
      expect(screen.getByText("验证节点连通性")).toBeInTheDocument();

      // Single LiquidGlass around #sub-url & flat QrImportCard (no nested glass!)
      const glassPanes = document.querySelectorAll(".liquid-glass-pane");
      expect(glassPanes.length).toBe(1);
      const subUrlInput = document.getElementById("sub-url") as HTMLInputElement;
      expect(subUrlInput).toBeInTheDocument();
      expect(subUrlInput).toHaveAttribute("readonly");
      expect(subUrlInput.value).toBe("https://sub.example.test/sub/tok123");
      expect(glassPanes[0].contains(subUrlInput)).toBe(true);

      const qrBox = document.querySelector("[data-qr-box]") as HTMLElement;
      expect(qrBox).toBeInTheDocument();
      expect(glassPanes[0].contains(qrBox)).toBe(true);
      expect(qrBox.querySelectorAll(".liquid-glass-pane").length).toBe(0);

      const copyBtn = screen.getByRole("button", { name: "复制" });
      await user.click(copyBtn);
      expect(writeText).toHaveBeenCalledWith("https://sub.example.test/sub/tok123");
      expect(await screen.findByText("订阅链接已复制")).toBeInTheDocument();

      // 7 QR targets
      expect(document.querySelectorAll("[data-qr-tab]").length).toBe(7);

      // ConfirmDialog on reset token + submits form
      const submitSpy = vi.spyOn(HTMLFormElement.prototype, "submit");
      await user.click(screen.getByRole("button", { name: "重置订阅链接" }));
      const dialog = screen.getByRole("dialog", { name: "确认重置订阅链接？" });
      expect(dialog).toBeInTheDocument();

      await user.click(within(dialog).getByRole("button", { name: "确认重置" }));
      expect(submitSpy).toHaveBeenCalledTimes(1);

      // Password change form
      const pwForm = document.querySelector('form[method="post"][action="/dashboard/password"]');
      expect(pwForm).toBeInTheDocument();
      expect(pwForm?.querySelector('input[name="old_password"]')).toBeInTheDocument();
      expect(pwForm?.querySelector('input[name="new_password"]')).toBeInTheDocument();
    });
  });

  describe("RevealPage", () => {
    it("renders single PageHeader, Stepper, single outer LiquidGlass, reveal-url, reveal-copy, QrImportCard, and ClientImportTiles", async () => {
      const user = userEvent.setup();
      const writeText = mockClipboard();

      render(
        <App
          bootstrap={{
            page: "reveal",
            role: "user",
            logoutCsrf: "logout-csrf",
            url: "https://sub.example.test/sub/new-token-xyz",
            back: "/dashboard",
            titleNote: "新令牌",
            clientLinks: SAMPLE_CLIENT_LINKS,
            qrTargets: SEVEN_QR_TARGETS,
          }}
        />
      );

      expect(document.querySelectorAll("[data-page-header]").length).toBe(1);
      expect(screen.getByText("链接已生成")).toBeInTheDocument();
      expect(screen.getByText("复制或扫码导入")).toBeInTheDocument();
      expect(screen.getByText("在客户端刷新节点")).toBeInTheDocument();

      const glassPanes = document.querySelectorAll(".liquid-glass-pane");
      expect(glassPanes.length).toBe(1);

      const revealInput = document.getElementById("reveal-url") as HTMLInputElement;
      expect(revealInput).toBeInTheDocument();
      expect(revealInput).toHaveAttribute("readonly");
      expect(revealInput.value).toBe("https://sub.example.test/sub/new-token-xyz");
      expect(glassPanes[0].contains(revealInput)).toBe(true);

      const copyBtn = document.getElementById("reveal-copy") as HTMLButtonElement;
      expect(copyBtn).toBeInTheDocument();
      expect(glassPanes[0].contains(copyBtn)).toBe(true);
      await user.click(copyBtn);
      expect(writeText).toHaveBeenCalledWith("https://sub.example.test/sub/new-token-xyz");
      expect(await screen.findByText("订阅链接已复制")).toBeInTheDocument();

      const qrBox = document.querySelector("[data-qr-box]") as HTMLElement;
      const deepLinks = document.querySelector(".deep-links") as HTMLElement;
      expect(qrBox).toBeInTheDocument();
      expect(glassPanes[0].contains(qrBox)).toBe(true);
      expect(qrBox.querySelectorAll(".liquid-glass-pane").length).toBe(0);
      expect(deepLinks).toBeInTheDocument();
      expect(glassPanes[0].contains(deepLinks)).toBe(true);
      expect(within(deepLinks).getByText("Shadowrocket")).toBeInTheDocument();
    });
  });

  describe("UsagePage", () => {
    const baseUsage: Extract<PageBootstrap, { page: "usage" }> = {
      page: "usage",
      role: "user",
      actorRole: "admin",
      logoutCsrf: "logout-csrf",
      csrf: "usage-csrf",
      isAdmin: true,
      targetName: "alice",
      user: {
        id: "u-1",
        username: "alice",
        role: "user",
        status: "active",
        quotaBytes: 50 * 1024 ** 3,
        usedBytes: 12 * 1024 ** 3,
        expireTs: 0,
        cycleStart: 1700000000,
        resetDay: 1,
      },
      statusReason: "",
      days: 14,
      detail: {
        total: { up: 2 * 1024 ** 3, down: 10 * 1024 ** 3 },
        daily: [
          { date: "2026-05-01", up: 1024 ** 3, down: 4 * 1024 ** 3 },
          { date: "2026-05-02", up: 1024 ** 3, down: 6 * 1024 ** 3 },
        ],
        by_node: [
          { node: "HK-01", up: 1024 ** 3, down: 7 * 1024 ** 3 },
          { node: "JP-02", up: 1024 ** 3, down: 3 * 1024 ** 3 },
        ],
      },
      msg: "",
      err: "",
    };

    it("renders targetName heading without tebi text, charts, sr-only table, admin user switcher, and switches timeframe via fetch", async () => {
      const user = userEvent.setup();
      const fetchMock = vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          ok: true,
          total: { up: 5 * 1024 ** 3, down: 20 * 1024 ** 3 },
          daily: [
            { date: "2026-04-15", up: 2 * 1024 ** 3, down: 8 * 1024 ** 3 },
            { date: "2026-05-01", up: 3 * 1024 ** 3, down: 12 * 1024 ** 3 },
          ],
          by_node: [{ node: "SG-03", up: 5 * 1024 ** 3, down: 20 * 1024 ** 3 }],
        }),
      });
      vi.stubGlobal("fetch", fetchMock);

      render(<App bootstrap={baseUsage} />);

      expect(document.querySelectorAll("[data-page-header]").length).toBe(1);
      expect(screen.getByRole("heading", { level: 1, name: "alice" })).toBeInTheDocument();
      expect(document.body.textContent).not.toMatch(/tebi/i);

      // Charts + HabitStreakGrid + RankList + DataTable + accessible daily table
      expect(document.querySelector("[data-metric-line-chart]")).toBeInTheDocument();
      expect(document.querySelector("[data-spend-trend-chart]")).toBeInTheDocument();
      expect(document.querySelector("[data-habit-grid]")).toBeInTheDocument();
      expect(document.querySelector("[data-usage-donut]")).toBeInTheDocument();
      expect(document.querySelector("[data-rank-list]")).toBeInTheDocument();
      expect(screen.getByText("按节点明细")).toBeInTheDocument();

      const srTable = document.querySelector("table.sr-only");
      expect(srTable).toBeInTheDocument();
      expect(srTable).toHaveTextContent("2026-05-01");
      expect(srTable).toHaveTextContent("2026-05-02");

      // Admin user switcher form
      const switcherForm = document.querySelector('form[method="get"][action="/dashboard/usage"]');
      expect(switcherForm).toBeInTheDocument();
      expect(switcherForm?.querySelector('input[name="u"]')).toBeInTheDocument();

      // Single TimeframePicker switching days via fetch
      const pickers = document.querySelectorAll("[data-timeframe-picker]");
      expect(pickers.length).toBe(1);
      const picker = pickers[0] as HTMLElement;
      const preset30 = picker.querySelector('[data-preset="30天"]') as HTMLButtonElement;
      await user.click(preset30);

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          "/api/usage?days=30&u=alice",
          expect.objectContaining({ credentials: "same-origin" })
        );
      });
      expect(await screen.findByText("近 30 天合计")).toBeInTheDocument();
      expect(screen.getAllByText("SG-03").length).toBeGreaterThan(0);
    });

    it("renders empty states with 暂无 and hides admin switcher when isAdmin is false", () => {
      render(
        <App
          bootstrap={{
            ...baseUsage,
            isAdmin: false,
            actorRole: "user",
            detail: { total: { up: 0, down: 0 }, daily: [], by_node: [] },
          }}
        />
      );

      expect(screen.getByText("暂无每日流量记录")).toBeInTheDocument();
      expect(screen.getByText("暂无节点流量记录")).toBeInTheDocument();
      expect(document.querySelector('form[action="/dashboard/usage"]')).not.toBeInTheDocument();
    });
  });

  describe("NodesPage", () => {
    const nodesData: Extract<PageBootstrap, { page: "nodes" }> = {
      page: "nodes",
      role: "user",
      logoutCsrf: "logout-csrf",
      error: "",
      aligned: true,
      alignedAt: "2026-05-01T10:00:00Z",
      nodes: [
        { name: "HK-BGP-01", type: "vless", status: "alive", alive: true, delay: 45, udp: true },
        { name: "JP-Tokyo-02", type: "trojan", status: "suspect", alive: false, delay: 320, fails: 3, udp: false },
        { name: "US-LA-03", type: "vmess", status: "dead", alive: false, delay: null, udp: false },
        { name: "SG-New-04", type: "hysteria2", status: "pending", alive: false, delay: null, udp: true },
      ],
    };

    it("filters by status tabs & search, toggles grid/table view, opens SideDrawer inspector, and refreshes via /nodes/api", async () => {
      const user = userEvent.setup();
      const fetchMock = vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          ok: true,
          nodes: [
            { name: "HK-BGP-01", type: "vless", status: "alive", alive: true, delay: 38, udp: true },
            { name: "JP-Tokyo-02", type: "trojan", status: "alive", alive: true, delay: 95, udp: true },
          ],
          error: null,
        }),
      });
      vi.stubGlobal("fetch", fetchMock);

      render(<App bootstrap={nodesData} />);

      // Single PageHeader, StatusIndicator, MetricStrip, SegmentBreakdownBars
      expect(document.querySelectorAll("[data-page-header]").length).toBe(1);
      expect(screen.getByText("部分可用")).toBeInTheDocument();
      expect(document.querySelector("[data-metric-strip]")).toBeInTheDocument();
      expect(document.querySelector("[data-segment-breakdown]")).toBeInTheDocument();

      // Grid initially shows all 4 nodes
      expect(document.getElementById("nodes-grid")).toBeInTheDocument();
      expect(screen.getByText("HK-BGP-01")).toBeInTheDocument();
      expect(screen.getByText("SG-New-04")).toBeInTheDocument();

      // Pill Tabs filtering
      const statusTablist = screen.getByRole("tablist", { name: "按节点状态筛选" });
      await user.click(within(statusTablist).getByRole("tab", { name: /可用/ }));
      expect(screen.getByText("HK-BGP-01")).toBeInTheDocument();
      expect(screen.queryByText("JP-Tokyo-02")).not.toBeInTheDocument();

      await user.click(within(statusTablist).getByRole("tab", { name: /存疑/ }));
      expect(screen.getByText("JP-Tokyo-02")).toBeInTheDocument();

      await user.click(within(statusTablist).getByRole("tab", { name: /死亡/ }));
      expect(screen.getByText("US-LA-03")).toBeInTheDocument();

      await user.click(within(statusTablist).getByRole("tab", { name: /未探测/ }));
      expect(screen.getByText("SG-New-04")).toBeInTheDocument();

      await user.click(within(statusTablist).getByRole("tab", { name: /全部/ }));

      // Search filtering
      const searchInput = document.querySelector("[data-toolbar-search]") as HTMLInputElement;
      await user.type(searchInput, "Tokyo");
      expect(screen.getByText("JP-Tokyo-02")).toBeInTheDocument();
      expect(screen.queryByText("HK-BGP-01")).not.toBeInTheDocument();

      await user.clear(searchInput);

      // Grid vs Table toggle
      await user.click(document.querySelector('[data-view-mode="list"]') as HTMLElement);
      expect(document.getElementById("nodes-grid")).not.toBeInTheDocument();
      expect(document.querySelector("table")).toBeInTheDocument();

      await user.click(document.querySelector('[data-view-mode="grid"]') as HTMLElement);
      expect(document.getElementById("nodes-grid")).toBeInTheDocument();

      // Clicking a node opens SideDrawer inspector with EventTagGrid
      await user.click(screen.getByText("HK-BGP-01"));
      const drawer = screen.getByRole("dialog", { name: "HK-BGP-01" });
      expect(drawer).toBeInTheDocument();
      expect(drawer.querySelector("[data-tag-grid]")).toBeInTheDocument();
      expect(within(drawer).getByText("探测策略说明")).toBeInTheDocument();
      await user.click(within(drawer).getByRole("button", { name: "关闭" }));

      // Manual refresh polling /nodes/api + updating counts
      await user.click(screen.getByRole("button", { name: "刷新" }));
      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          "/nodes/api",
          expect.objectContaining({ credentials: "same-origin" })
        );
      });
      expect(await screen.findByText("节点状态已刷新")).toBeInTheDocument();
      expect(within(statusTablist).getByRole("tab", { name: /可用/ })).toHaveTextContent("可用2");
    });
  });

  describe("ClientsPage", () => {
    const clientsData: Extract<PageBootstrap, { page: "clients" }> = {
      page: "clients",
      role: "user",
      logoutCsrf: "logout-csrf",
      manifest: { generated: 1714560000, apps: { flclash: {} } },
      mirrorEnabled: true,
      device: "android",
      platforms: [
        {
          key: "android",
          label: "Android",
          apps: [
            {
              id: "flclash",
              name: "FlClash",
              recommended: true,
              blurb: "基于 Clash.Meta 内核的多平台客户端",
              fmt: "Clash YAML",
              version: "v0.8.80",
              files: [
                {
                  label: "Android arm64-v8a APK",
                  mirror: {
                    name: "FlClash-arm64.apk",
                    size: 28 * 1024 ** 2,
                    sha256: "abc123def456",
                    url: "/mirror/FlClash-arm64.apk",
                    github_url: "https://github.com/example/flclash/releases/download/v0.8.80/FlClash-arm64.apk",
                  },
                },
              ],
            },
          ],
        },
        {
          key: "ios",
          label: "iOS",
          apps: [
            {
              id: "shadowrocket",
              name: "Shadowrocket",
              recommended: true,
              blurb: "老牌 iOS 规则代理工具",
              fmt: "URI / Clash",
              store: true,
              price: "$2.99",
              url: "https://apps.apple.com/us/app/shadowrocket/id932747118",
            },
          ],
        },
      ],
    };

    it("pins matching device platform, switches platform tabs, renders mirror vs GitHub links, Android guide, and iOS App Store notice", async () => {
      const user = userEvent.setup();
      render(<App bootstrap={clientsData} />);

      // Device match initially selects android & shows tag
      expect(screen.getByText("已按你的设备置顶")).toBeInTheDocument();
      expect(screen.getByText("FlClash")).toBeInTheDocument();
      expect(screen.queryByText("Shadowrocket")).not.toBeInTheDocument();

      // Mirror & GitHub links
      expect(document.querySelector('a[href="/mirror/FlClash-arm64.apk"]')).toHaveTextContent("镜像下载");
      expect(
        document.querySelector('a[href="https://github.com/example/flclash/releases/download/v0.8.80/FlClash-arm64.apk"]')
      ).toHaveTextContent("GitHub");

      // Stepper + McpConnectPanel (no emojis) + Android guide & iOS App Store notice
      expect(screen.getByText("快速上手流程")).toBeInTheDocument();
      expect(screen.getByText("下载并安装客户端")).toBeInTheDocument();
      const mcpPanel = document.querySelector("[data-mcp-panel]") as HTMLElement;
      expect(mcpPanel).toBeInTheDocument();
      expect(mcpPanel.textContent).not.toMatch(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u);
      expect(screen.getByText("Android 安装指引")).toBeInTheDocument();
      expect(screen.getByText("iOS 下载提示：需使用非国区 Apple ID")).toBeInTheDocument();

      // Switch segmentation tab to "all" & "ios"
      const group = screen.getByRole("radiogroup", { name: "按操作系统筛选客户端" });
      await user.click(within(group).getByRole("radio", { name: /全部平台/ }));
      expect(screen.getByText("Shadowrocket")).toBeInTheDocument();
      expect(screen.getByText("FlClash")).toBeInTheDocument();

      await user.click(within(group).getByRole("radio", { name: /iOS/ }));
      expect(screen.getByText("Shadowrocket")).toBeInTheDocument();
      expect(screen.queryByText("FlClash")).not.toBeInTheDocument();
    });
  });

  describe("DocsPage", () => {
    const docsData: Extract<PageBootstrap, { page: "docs" }> = {
      page: "docs",
      role: "user",
      logoutCsrf: "logout-csrf",
      sections: [
        {
          key: "sub",
          title: "订阅端点",
          items: [
            { endpoint: "GET /sub/<token>?target=clash", description: "导出 Clash / Mihomo YAML 配置" },
          ],
        },
      ],
      apiSpecs: [
        {
          id: "clash",
          title: "Clash / Mihomo YAML",
          method: "GET",
          endpoint: "https://sub.example.test/sub/<token>?target=clash",
          params: [{ name: "target", type: "string", required: true, description: "目标格式 clash" }],
          responses: [{ status: "200", tone: "success", label: "YAML 配置", schema: "text/yaml", body: "mixed-port: 7890" }],
          languages: [{ id: "cli", label: "CLI", sample: "curl -fsSL https://sub.example.test/sub/tok?target=clash" }],
        },
        {
          id: "singbox",
          title: "Sing-Box JSON",
          method: "GET",
          endpoint: "https://sub.example.test/sub/<token>?target=singbox",
          params: [{ name: "target", type: "string", required: true, description: "目标格式 singbox" }],
          responses: [{ status: "200", tone: "success", label: "JSON 配置", schema: "application/json", body: '{"outbounds":[]}' }],
          languages: [{ id: "cli", label: "CLI", sample: "curl -fsSL https://sub.example.test/sub/tok?target=singbox" }],
        },
      ],
    };

    it("renders DocsPageLayout, TOC, endpoint docs, and switches ApiReferenceViewer specs without /pets bug", async () => {
      const user = userEvent.setup();
      const writeText = mockClipboard();
      render(<App bootstrap={docsData} />);

      expect(document.querySelector("[data-docspage]")).toBeInTheDocument();
      expect(document.querySelector("[data-docspage-toc]")).toBeInTheDocument();
      const toc = screen.getByRole("navigation", { name: "文档目录" });
      expect(within(toc).getByText("订阅端点")).toBeInTheDocument();
      expect(document.querySelector(".endpoint code")).toHaveTextContent(
        "GET /sub/<token>?target=clash"
      );

      // Copy page button works cleanly (no dead buttons)
      const copyPageBtn = document.querySelector("[data-docspage-copy]") as HTMLButtonElement;
      expect(copyPageBtn).toBeInTheDocument();
      await user.click(copyPageBtn);
      expect(writeText).toHaveBeenCalled();

      // Initial ApiReferenceViewer spec
      expect(document.querySelector("[data-api-viewer]")).toBeInTheDocument();
      expect(document.querySelector("[data-api-endpoint]")).toHaveTextContent(
        "https://sub.example.test/sub/<token>?target=clash"
      );
      expect(document.body.textContent).not.toMatch(/\/pets|petstore/i);

      // Switch spec to Sing-Box JSON
      const specGroup = screen.getByRole("radiogroup", { name: "选择订阅格式接口规范" });
      await user.click(within(specGroup).getByRole("radio", { name: "Sing-Box JSON" }));

      expect(document.querySelector("[data-api-endpoint]")).toHaveTextContent(
        "https://sub.example.test/sub/<token>?target=singbox"
      );
      expect(document.querySelector("[data-api-json]")).toHaveTextContent('{"outbounds":[]}');
      expect(document.body.textContent).not.toMatch(/\/pets|petstore/i);
    });
  });

  describe("AdminPage", () => {
    const nowSec = Math.floor(Date.now() / 1000);
    const adminData: Extract<PageBootstrap, { page: "admin" }> = {
      page: "admin",
      role: "admin",
      logoutCsrf: "logout-csrf",
      csrf: "admin-csrf",
      q: "",
      msg: "",
      err: "",
      totalCount: 2,
      activeCount: 1,
      expiring: [
        {
          id: "u-1",
          username: "alice",
          role: "user",
          status: "active",
          email: "alice@example.test",
          notes: "VIP",
          quotaBytes: 100 * 1024 ** 3,
          usedBytes: 90 * 1024 ** 3,
          expireTs: nowSec + 3 * 86400,
          resetDay: 1,
          lastUsed: nowSec - 600,
        },
      ],
      nearQuota: [
        {
          id: "u-1",
          username: "alice",
          role: "user",
          status: "active",
          email: "alice@example.test",
          notes: "VIP",
          quotaBytes: 100 * 1024 ** 3,
          usedBytes: 90 * 1024 ** 3,
          expireTs: nowSec + 3 * 86400,
          resetDay: 1,
          lastUsed: nowSec - 600,
        },
      ],
      users: [
        {
          id: "u-1",
          username: "alice",
          role: "user",
          status: "active",
          email: "alice@example.test",
          notes: "VIP",
          quotaBytes: 100 * 1024 ** 3,
          usedBytes: 90 * 1024 ** 3,
          expireTs: nowSec + 3 * 86400,
          resetDay: 1,
          lastUsed: nowSec - 600,
        },
        {
          id: "u-2",
          username: "bob",
          role: "user",
          status: "disabled",
          email: "bob@example.test",
          notes: "",
          quotaBytes: 50 * 1024 ** 3,
          usedBytes: 5 * 1024 ** 3,
          expireTs: 0,
          resetDay: 15,
          lastUsed: 0,
        },
      ],
    };

    it("renders banners, flush StatusCountTabs & search, clean .table-wrap rows, Manage SideDrawer with password masking + ConfirmDialog, and Create User drawer", async () => {
      const user = userEvent.setup();
      render(<App bootstrap={adminData} />);

      // Warning banners
      expect(screen.getAllByText("7 天内到期").length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText("流量已达 85%")).toBeInTheDocument();

      // Flush StatusCountTabs & users table
      expect(document.querySelector("[data-status-count-tabs]")).toBeInTheDocument();
      const tableWrap = document.querySelector(".table-wrap") as HTMLElement;
      expect(tableWrap).toBeInTheDocument();
      expect(within(tableWrap).getByText("alice")).toBeInTheDocument();
      expect(within(tableWrap).getByText("bob")).toBeInTheDocument();

      // Status filter
      await user.click(document.querySelector('[data-status-tab="disabled"]') as HTMLElement);
      expect(within(tableWrap).getByText("bob")).toBeInTheDocument();
      expect(within(tableWrap).queryByText("alice")).not.toBeInTheDocument();

      await user.click(document.querySelector('[data-status-tab="all"]') as HTMLElement);

      // Search filter
      const searchInput = document.querySelector("[data-toolbar-search]") as HTMLInputElement;
      await user.type(searchInput, "alice");
      expect(within(tableWrap).getByText("alice")).toBeInTheDocument();
      expect(within(tableWrap).queryByText("bob")).not.toBeInTheDocument();

      // Clean table row with 明细 & 管理 buttons
      const detailLink = within(tableWrap).getByRole("link", { name: "明细" });
      expect(detailLink).toHaveAttribute("href", "/dashboard/usage?u=alice");
      const manageBtn = within(tableWrap).getByRole("button", { name: "管理 alice" });
      expect(manageBtn).toHaveTextContent("管理");

      // Clicking 管理 opens "管理账号 · alice" SideDrawer
      await user.click(manageBtn);
      const manageDrawer = screen.getByRole("dialog", { name: "管理账号 · alice" });
      expect(manageDrawer).toBeInTheDocument();

      // Action select + reset-password masks input[name="value"] as password
      const actionSelect = within(manageDrawer).getByLabelText("为 alice 选择操作");
      await user.selectOptions(actionSelect, "reset-password");
      const valueInput = within(manageDrawer).getByLabelText("alice 操作参数") as HTMLInputElement;
      expect(valueInput).toHaveAttribute("name", "value");
      expect(valueInput.type).toBe("password");

      // Clicking 执行操作 opens ConfirmDialog
      await user.click(within(manageDrawer).getByRole("button", { name: "执行操作" }));
      const confirmDialog = screen.getByRole("dialog", { name: "确认执行「重置密码」" });
      expect(confirmDialog).toBeInTheDocument();
      await user.click(within(confirmDialog).getByRole("button", { name: "取消" }));

      // Close Manage drawer before opening Create User drawer
      await user.click(within(manageDrawer).getByRole("button", { name: "关闭抽屉" }));
      expect(screen.queryByRole("dialog", { name: "管理账号 · alice" })).not.toBeInTheDocument();

      // Clicking + 新建用户 opens Create User SideDrawer
      await user.click(screen.getByRole("button", { name: "+ 新建用户" }));
      const createDrawer = screen.getByRole("dialog", { name: "新建用户" });
      expect(createDrawer).toBeInTheDocument();
      expect(createDrawer.querySelector('form[method="post"][action="/admin/users"]')).toBeInTheDocument();
    });
  });

  describe("AuditPage", () => {
    const auditEntry = {
      at: 1714560000,
      actor: "admin",
      action: "user.create",
      target: "alice",
      ip: "198.51.100.10",
      detail: { quota_gb: 100 },
    };

    it("renders category Tabs, AuditLogTable with trend bars & zero greyed page-2 rows, filters by category/search, and opens SideDrawer with EventTagGrid & JSON CodeBlock", async () => {
      const user = userEvent.setup();
      render(
        <App
          bootstrap={{
            page: "audit",
            role: "admin",
            logoutCsrf: "logout-csrf",
            q: "",
            entries: [
              auditEntry,
              {
                at: 1714561000,
                actor: "admin",
                action: "token.regen",
                target: "bob",
                ip: "198.51.100.11",
                detail: { reason: "leaked" },
              },
            ],
          }}
        />
      );

      // Category Tabs
      const catTablist = screen.getByRole("tablist", { name: "审计事件分类" });
      expect(within(catTablist).getByRole("tab", { name: /全部/ })).toBeInTheDocument();
      expect(within(catTablist).getByRole("tab", { name: /用户管理/ })).toBeInTheDocument();

      // AuditLogTable + trend bars + clean rows (no greyed page-2 rows)
      expect(document.querySelector("[data-audit-table]")).toBeInTheDocument();
      expect(document.querySelectorAll("[data-audit-trend-bar]").length).toBe(7);
      const initialRows = document.querySelectorAll("[data-audit-row]");
      expect(initialRows.length).toBe(2);
      initialRows.forEach((row) => {
        expect(row.className).not.toMatch(/opacity-/);
      });
      expect(screen.getByText("user.create")).toBeInTheDocument();
      expect(screen.getByText("token.regen")).toBeInTheDocument();

      // Category tab filtering
      await user.click(within(catTablist).getByRole("tab", { name: /用户管理/ }));
      expect(screen.getByText("user.create")).toBeInTheDocument();
      expect(screen.queryByText("token.regen")).not.toBeInTheDocument();
      await user.click(within(catTablist).getByRole("tab", { name: /全部/ }));

      // Search filtering
      const searchInput = document.querySelector("[data-toolbar-search]") as HTMLInputElement;
      await user.type(searchInput, "alice");
      expect(screen.getByText("user.create")).toBeInTheDocument();
      expect(screen.queryByText("token.regen")).not.toBeInTheDocument();

      // Clicking row opens SideDrawer with EventTagGrid + formatted JSON CodeBlock
      const row = document.querySelector("[data-audit-row]") as HTMLElement;
      await user.click(row);
      const drawer = screen.getByRole("dialog", { name: "审计条目详情" });
      expect(drawer).toBeInTheDocument();
      expect(drawer.querySelector("[data-tag-grid]")).toBeInTheDocument();
      expect(drawer.textContent).toContain('"action": "user.create"');
      expect(drawer.textContent).toContain('"quota_gb": 100');
    });

    it("renders empty state when entries is empty", () => {
      render(
        <App
          bootstrap={{
            page: "audit",
            role: "admin",
            logoutCsrf: "logout-csrf",
            q: "",
            entries: [],
          }}
        />
      );

      expect(screen.getByText("暂无记录")).toBeInTheDocument();
    });
  });
});

describe("2. Global Chrome & Controls", () => {
  it("ThemeToggle switches dark / light / auto and updates html class, datasets, and localStorage", async () => {
    const user = userEvent.setup();

    render(
      <AppShell role="user" active="dashboard" logoutCsrf="csrf">
        <div>content</div>
      </AppShell>
    );

    const darkBtn = document.querySelector('[data-mode="dark"]') as HTMLButtonElement;
    const lightBtn = document.querySelector('[data-mode="light"]') as HTMLButtonElement;
    const autoBtn = document.querySelector('[data-mode="auto"]') as HTMLButtonElement;

    await user.click(darkBtn);
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(document.documentElement.dataset.resolvedTheme).toBe("dark");
    expect(localStorage.getItem("mango-connect-theme")).toBe("dark");

    await user.click(lightBtn);
    expect(document.documentElement.classList.contains("dark")).toBe(false);
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(document.documentElement.dataset.resolvedTheme).toBe("light");
    expect(localStorage.getItem("mango-connect-theme")).toBe("light");

    await user.click(autoBtn);
    expect(document.documentElement.classList.contains("dark")).toBe(false);
    expect(document.documentElement.dataset.theme).toBe("auto");
    expect(document.documentElement.dataset.resolvedTheme).toBe("light");
    expect(localStorage.getItem("mango-connect-theme")).toBe("auto");
  });

  it("CommandPalette opens on Ctrl+K / Cmd+K and filters items cleanly", async () => {
    const user = userEvent.setup();

    render(
      <AppShell role="user" active="dashboard" logoutCsrf="csrf">
        <div>content</div>
      </AppShell>
    );

    // Open with Ctrl+K
    fireEvent.keyDown(document, { key: "k", ctrlKey: true });
    let dialog = screen.getByRole("dialog", { name: "命令面板" });
    expect(dialog).toBeInTheDocument();

    const input = within(dialog).getByPlaceholderText("搜索页面或快捷操作...");
    await user.type(input, "节点现状");

    const options = within(dialog).getAllByRole("option");
    expect(options.length).toBe(1);
    expect(options[0]).toHaveTextContent("节点现状");

    await user.clear(input);
    await user.type(input, "zzznomatch");
    expect(within(dialog).getByText("无匹配结果")).toBeInTheDocument();

    // Close via Escape, reopen with Cmd+K
    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("dialog", { name: "命令面板" })).not.toBeInTheDocument();

    fireEvent.keyDown(document, { key: "k", metaKey: true });
    dialog = screen.getByRole("dialog", { name: "命令面板" });
    expect(dialog).toBeInTheDocument();
  });

  it("QrImportCard switches tabs, copies payload via clipboard mock, and opens zoom Modal", async () => {
    const user = userEvent.setup();
    const writeText = mockClipboard();

    render(
      <AppShell role="user" active="dashboard" logoutCsrf="csrf">
        <QrImportCard targets={SEVEN_QR_TARGETS} />
      </AppShell>
    );

    // Initial panel is clash
    expect(document.querySelector('[data-qr-panel="clash"]')).toBeInTheDocument();

    // Switch tab to singbox
    await user.click(document.querySelector('[data-qr-tab="singbox"]') as HTMLElement);
    expect(document.querySelector('[data-qr-panel="singbox"]')).toBeInTheDocument();

    // Copy active payload
    await user.click(document.querySelector("[data-qr-copy]") as HTMLElement);
    expect(writeText).toHaveBeenCalledWith("https://sub.example.test/sub/tok123?target=singbox");

    // Open zoom Modal
    await user.click(screen.getByRole("button", { name: "放大二维码" }));
    const modal = screen.getByRole("dialog", { name: "Sing-Box · 扫码导入" });
    expect(modal).toBeInTheDocument();
  });
});
