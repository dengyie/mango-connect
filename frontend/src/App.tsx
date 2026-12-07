import React from "react";
import type { PageBootstrap } from "./types/bootstrap";
import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import DashboardPage from "./pages/DashboardPage";
import RevealPage from "./pages/RevealPage";
import UsagePage from "./pages/UsagePage";
import NodesPage from "./pages/NodesPage";
import ClientsPage from "./pages/ClientsPage";
import DocsPage from "./pages/DocsPage";
import AdminPage from "./pages/AdminPage";
import AuditPage from "./pages/AuditPage";

export interface AppProps {
  bootstrap: PageBootstrap;
}

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

class AppErrorBoundary extends React.Component<
  { children: React.ReactNode },
  ErrorBoundaryState
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, message: "" };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      message: error?.message || "页面渲染出现异常",
    };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-[var(--paper)] p-6 text-[var(--ink)]">
          <div className="w-full max-w-md rounded-2xl border border-[var(--line)] bg-[var(--paper-raised)] p-6 shadow-sm">
            <h1 className="text-lg font-semibold text-[var(--ink)]">
              页面加载失败
            </h1>
            <p className="mt-2 text-xs leading-relaxed text-[var(--ink-2)]">
              {this.state.message}
            </p>
            <div className="mt-4 flex gap-2">
              <button
                type="button"
                onClick={() => window.location.reload()}
                className="rounded-lg bg-[var(--ink)] px-3.5 py-1.5 text-xs font-semibold text-[var(--paper)]"
              >
                刷新重试
              </button>
              <a
                href="/"
                className="rounded-lg border border-[var(--line-2)] px-3.5 py-1.5 text-xs font-semibold text-[var(--ink)]"
              >
                返回首页
              </a>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

function renderPage(bootstrap: PageBootstrap): React.ReactNode {
  switch (bootstrap.page) {
    case "landing":
      return <LandingPage data={bootstrap} />;
    case "login":
      return <LoginPage data={bootstrap} />;
    case "dashboard":
      return <DashboardPage data={bootstrap} />;
    case "reveal":
      return <RevealPage data={bootstrap} />;
    case "usage":
      return <UsagePage data={bootstrap} />;
    case "nodes":
      return <NodesPage data={bootstrap} />;
    case "clients":
      return <ClientsPage data={bootstrap} />;
    case "docs":
      return <DocsPage data={bootstrap} />;
    case "admin":
      return <AdminPage data={bootstrap} />;
    case "audit":
      return <AuditPage data={bootstrap} />;
    default: {
      const exhaustive: never = bootstrap;
      return (
        <div className="p-8 text-sm text-[var(--ink-2)]">
          未知页面类型：{String((exhaustive as { page?: string }).page || "")}
        </div>
      );
    }
  }
}

export const App: React.FC<AppProps> = ({ bootstrap }) => (
  <AppErrorBoundary>{renderPage(bootstrap)}</AppErrorBoundary>
);

export default App;
