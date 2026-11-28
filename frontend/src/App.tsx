import { useEffect, useState } from "react";
import { Navigate, NavLink, Outlet, Route, Routes, useParams } from "react-router-dom";
import { api, MODELS_CHANGED_EVENT, type ModelStatus } from "./api";
import { CollapseButton, useRememberedToggle } from "./components/CollapseButton";
import { VaultProvider } from "./vault";
import { ChatPage } from "./pages/ChatPage";
import { CapturePage } from "./pages/CapturePage";
import { WikiPage } from "./pages/WikiPage";
import { SourcesPage } from "./pages/SourcesPage";
import { LogPage } from "./pages/LogPage";
import { ModelsPage } from "./pages/ModelsPage";

const NAV: [string, string][] = [
  ["chat", "Chat"],
  ["capture", "Capture"],
  ["wiki", "Wiki"],
  ["sources", "Sources"],
  ["log", "Log"],
  ["models", "Models"],
];

type Role = "chat" | "job" | "verify";

/** Model per role with its configuration status; not shown in this build (see Shell). */
export function ModelStatusLine() {
  const [models, setModels] = useState<Record<Role, string> | null>(null);
  const [status, setStatus] = useState<Record<string, ModelStatus> | null>(null);

  useEffect(() => {
    // Models can change on the Models page: reload them when it says so.
    const load = () => {
      api.config().then((c) => setModels(c.models)).catch(() => {});
      api.health().then((h) => setStatus(h.models_status ?? null)).catch(() => {});
    };
    load();
    window.addEventListener(MODELS_CHANGED_EVENT, load);
    return () => window.removeEventListener(MODELS_CHANGED_EVENT, load);
  }, []);

  if (models == null) return <div className="status"><div><span className="dot" /> model...</div></div>;
  const line = (role: Role, label: string) => {
    const st = status?.[role];
    return `${label}: ${models[role]}${st ? ` [${st.provider}] ${st.detail}` : ""}`;
  };
  const tip = [line("chat", "Chat"), line("job", "Wiki jobs"), line("verify", "Fact-check")].join("\n");
  const dot = (...roles: Role[]) =>
    roles.some((r) => ["missing", "invalid"].includes(status?.[r]?.status ?? "")) ? "dot-bad" : "dot-ok";
  return (
    <div className="status">
      {models.chat === models.job
        ? <div title={tip}><span className={`dot ${dot("chat", "job", "verify")}`} /> {models.chat}</div>
        : <>
          <div title={tip}><span className={`dot ${dot("chat")}`} /> chat · {models.chat}</div>
          <div title={tip}><span className={`dot ${dot("job", "verify")}`} /> jobs · {models.job}</div>
        </>}
    </div>
  );
}

function Shell() {
  const { vault = "default" } = useParams();
  const [navOpen, toggleNav] = useRememberedToggle("nav.open", true);

  return (
    <VaultProvider vault={vault}>
      <div className={`app${navOpen ? "" : " nav-collapsed"}`}>
        <nav className="sidebar">
          <div className="brand">
            <span className="logo" aria-hidden>W</span>
            <span className="brand-name">WikiChat</span>
            <CollapseButton collapsed={!navOpen} onToggle={toggleNav} label="navigation" className="nav-toggle" />
          </div>
          {NAV.map(([path, label]) => (
            <NavLink key={path} to={`/${vault}/${path}`} className="nav-link">{label}</NavLink>
          ))}
          {/* Model status lines hidden in this build; <ModelStatusLine /> re-enables them. */}
        </nav>
        <main className="main">
          <Outlet />
        </main>
      </div>
    </VaultProvider>
  );
}

/** "/" goes to the server's default vault (DEFAULT_VAULT); there is no vault picker. */
function Home() {
  const [vault, setVault] = useState<string | null>(null);
  useEffect(() => {
    api.config().then((c) => setVault(c.default_vault)).catch(() => setVault("default"));
  }, []);
  return vault ? <Navigate to={`/${vault}/chat`} replace /> : <div className="empty muted pulse">Loading...</div>;
}

export function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/:vault" element={<Shell />}>
        <Route index element={<Navigate to="chat" replace />} />
        <Route path="chat" element={<ChatPage />} />
        <Route path="chat/:conversationId" element={<ChatPage />} />
        <Route path="capture" element={<CapturePage />} />
        <Route path="wiki" element={<WikiPage />} />
        <Route path="wiki/:page" element={<WikiPage />} />
        <Route path="sources" element={<SourcesPage />} />
        <Route path="sources/:name" element={<SourcesPage />} />
        <Route path="log" element={<LogPage />} />
        <Route path="models" element={<ModelsPage />} />
      </Route>
    </Routes>
  );
}
