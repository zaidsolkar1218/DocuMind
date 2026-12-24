import { useEffect, useRef, useState } from "react";
import { BookOpen, ChevronDown, FileText, LayoutDashboard, LogOut, MessageSquareText, Plus, Search, Settings, Sparkles, X } from "lucide-react";
import { NavLink, Outlet, useLocation } from "react-router-dom";

import { Brand } from "../components/Brand";
import { useAuth } from "../contexts/AuthContext";

type WorkspaceProfile = { name: string; description: string };

const WORKSPACE_STORAGE_KEY = "documind-workspace-profile";
const defaultWorkspace: WorkspaceProfile = { name: "AI workspace", description: "Secure session active" };

const navigation = [
  { label: "Overview", to: "/dashboard", icon: LayoutDashboard },
  { label: "Documents", to: "/documents", icon: FileText },
  { label: "AI chat", to: "/chat", icon: MessageSquareText },
  { label: "Research", to: "/research", icon: BookOpen },
  { label: "Settings", to: "/settings", icon: Settings },
];

function readWorkspace(): WorkspaceProfile {
  try {
    const saved = window.localStorage.getItem(WORKSPACE_STORAGE_KEY);
    if (!saved) return defaultWorkspace;
    const parsed = JSON.parse(saved) as Partial<WorkspaceProfile>;
    return { name: parsed.name?.trim() || defaultWorkspace.name, description: parsed.description?.trim() || defaultWorkspace.description };
  } catch {
    return defaultWorkspace;
  }
}

export function AppShell() {
  const location = useLocation();
  const { user, logout } = useAuth();
  const [workspace, setWorkspace] = useState<WorkspaceProfile>(defaultWorkspace);
  const [workspaceOpen, setWorkspaceOpen] = useState(false);
  const [draft, setDraft] = useState(defaultWorkspace);
  const nameRef = useRef<HTMLInputElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  useEffect(() => setWorkspace(readWorkspace()), []);

  useEffect(() => {
    if (!workspaceOpen) return;
    nameRef.current?.focus();
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setWorkspaceOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [workspaceOpen]);

  useEffect(() => {
    if (!workspaceOpen) triggerRef.current?.focus();
  }, [workspaceOpen]);

  const current = navigation.find((item) => location.pathname.startsWith(item.to))?.label ?? "Overview";
  const openWorkspaceDialog = () => {
    setDraft(workspace);
    setWorkspaceOpen(true);
  };
  const saveWorkspace = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const next = { name: draft.name.trim(), description: draft.description.trim() || defaultWorkspace.description };
    if (!next.name) return;
    window.localStorage.setItem(WORKSPACE_STORAGE_KEY, JSON.stringify(next));
    setWorkspace(next);
    setWorkspaceOpen(false);
  };

  return (
    <div className="app-frame">
      <aside className="sidebar" aria-label="Workspace sidebar">
        <Brand />
        <button ref={triggerRef} className="new-workspace-button" type="button" aria-haspopup="dialog" aria-expanded={workspaceOpen} onClick={openWorkspaceDialog}>
          <Plus size={15} aria-hidden="true" />New workspace<span className="shortcut" aria-hidden="true">⌘ K</span>
        </button>
        <nav className="sidebar__nav" aria-label="Primary navigation">
          <p className="nav-label">Workspace</p>
          {navigation.slice(0, 4).map(({ label, to, icon: Icon }) => <NavLink key={to} to={to} className={({ isActive }) => `nav-item${isActive ? " nav-item--active" : ""}`}><Icon size={16} aria-hidden="true" /><span>{label}</span></NavLink>)}
          <p className="nav-label nav-label--spaced">Account</p>
          <NavLink to="/settings" className={({ isActive }) => `nav-item${isActive ? " nav-item--active" : ""}`}><Settings size={16} aria-hidden="true" /><span>Settings</span></NavLink>
        </nav>
        <div className="sidebar__bottom">
          <div className="usage-card"><span className="usage-card__icon"><Sparkles size={13} aria-hidden="true" /></span><div><strong>{workspace.name}</strong><span>{workspace.description}</span></div><ChevronDown className="muted-icon" size={14} aria-hidden="true" /></div>
          <div className="profile-row"><span className="avatar" aria-hidden="true">{user?.name?.slice(0, 1).toUpperCase() ?? "U"}</span><div><strong>{user?.name ?? "User"}</strong><span>{user?.email ?? ""}</span></div><button className="icon-button" type="button" aria-label="Log out" onClick={() => void logout()}><LogOut size={15} aria-hidden="true" /></button></div>
        </div>
      </aside>
      <main className="main-content">
        <header className="topbar"><div className="breadcrumb"><span>Workspace</span><span>/</span><strong>{current}</strong></div><div className="topbar__actions"><button className="icon-button" type="button" aria-label="Search is unavailable"><Search size={16} aria-hidden="true" /></button><span className="topbar__avatar" aria-hidden="true">{user?.name?.slice(0, 1).toUpperCase() ?? "U"}</span></div></header>
        <Outlet />
      </main>
      {workspaceOpen && <div className="modal-backdrop" role="presentation" onClick={() => setWorkspaceOpen(false)}><section className="workspace-modal" role="dialog" aria-modal="true" aria-labelledby="workspace-dialog-title" onClick={(event) => event.stopPropagation()}><div className="panel__header"><div><p className="eyebrow">Workspace profile</p><h2 id="workspace-dialog-title">Create a workspace</h2></div><button className="icon-button" type="button" aria-label="Close workspace dialog" onClick={() => setWorkspaceOpen(false)}><X size={17} aria-hidden="true" /></button></div><form className="workspace-form" onSubmit={saveWorkspace}><label htmlFor="workspace-name">Workspace name<input ref={nameRef} id="workspace-name" value={draft.name} maxLength={80} required onChange={(event) => setDraft({ ...draft, name: event.target.value })} /></label><label htmlFor="workspace-description">Workspace description<textarea id="workspace-description" value={draft.description} maxLength={160} onChange={(event) => setDraft({ ...draft, description: event.target.value })} /></label><p className="settings-note">This profile is stored on this device. Documents remain in your authenticated account library.</p><div className="modal-actions"><button className="button button--secondary" type="button" onClick={() => setWorkspaceOpen(false)}>Cancel</button><button className="button" type="submit">Create workspace</button></div></form></section></div>}
    </div>
  );
}
