import { Bell, Check, LogOut, Palette, ShieldCheck, UserRound } from "lucide-react";
import { useEffect, useState } from "react";

import { SectionHeader } from "../components/SectionHeader";
import { useAuth } from "../contexts/AuthContext";

type SettingsTab = "profile" | "appearance" | "notifications" | "privacy";
const tabs: { id: SettingsTab; label: string; description: string; icon: typeof UserRound }[] = [
  { id: "profile", label: "Profile", description: "Workspace identity", icon: UserRound },
  { id: "appearance", label: "Appearance", description: "Interface preferences", icon: Palette },
  { id: "notifications", label: "Notifications", description: "Choose what you receive", icon: Bell },
  { id: "privacy", label: "Privacy & security", description: "Session and data controls", icon: ShieldCheck },
];

export function SettingsPage() {
  const { user, logout } = useAuth();
  const [activeTab, setActiveTab] = useState<SettingsTab>("profile");
  const [theme, setTheme] = useState(() => localStorage.getItem("documind-theme") ?? "midnight");
  const [density, setDensity] = useState(() => localStorage.getItem("documind-density") ?? "comfortable");
  const [processingNotifications, setProcessingNotifications] = useState(() => localStorage.getItem("documind-processing-notifications") !== "false");
  const [aiNotifications, setAiNotifications] = useState(() => localStorage.getItem("documind-ai-notifications") !== "false");

  useEffect(() => { document.documentElement.dataset.theme = theme; localStorage.setItem("documind-theme", theme); }, [theme]);
  useEffect(() => { document.documentElement.dataset.density = density; localStorage.setItem("documind-density", density); }, [density]);
  useEffect(() => { localStorage.setItem("documind-processing-notifications", String(processingNotifications)); }, [processingNotifications]);
  useEffect(() => { localStorage.setItem("documind-ai-notifications", String(aiNotifications)); }, [aiNotifications]);

  const active = tabs.find((tab) => tab.id === activeTab) ?? tabs[0];
  const ActiveIcon = active.icon;
  return <div>
    <SectionHeader eyebrow="Workspace preferences" title="Settings" description="Shape how DocuMind fits into your way of working." />
    <div className="settings-layout">
      <nav className="settings-nav" aria-label="Settings sections">
        {tabs.map(({ id, label, description, icon: Icon }) => <button key={id} type="button" className={`settings-nav__item ${activeTab === id ? "settings-nav__item--active" : ""}`} aria-selected={activeTab === id} onClick={() => setActiveTab(id)}><Icon size={17} /><span><strong>{label}</strong><small>{description}</small></span></button>)}
      </nav>
      <section className="settings-card panel" aria-labelledby="settings-panel-title">
        <div className="settings-panel-heading"><div className="settings-panel-heading__icon"><ActiveIcon size={17} /></div><div><p className="eyebrow">{active.label}</p><h2 id="settings-panel-title">{active.description}</h2></div></div>
        {activeTab === "profile" && <div className="profile-form"><label>Display name<input value={user?.name ?? "Workspace member"} readOnly /></label><label>Email address<input value={user?.email ?? "Not available"} readOnly /></label><label>Workspace type<select defaultValue="personal" aria-label="Workspace type"><option value="personal">Personal workspace</option></select></label><p className="settings-note">Your identity is managed by the authenticated workspace account.</p></div>}
        {activeTab === "appearance" && <div className="profile-form"><label>Theme<select value={theme} onChange={(event) => setTheme(event.target.value)}><option value="midnight">Midnight</option><option value="high-contrast">High contrast</option></select></label><label>Interface density<select value={density} onChange={(event) => setDensity(event.target.value)}><option value="comfortable">Comfortable</option><option value="compact">Compact</option></select></label><div className="settings-confirmation" role="status"><Check size={15} />Appearance preferences are saved on this device.</div></div>}
        {activeTab === "notifications" && <div className="settings-options"><label className="settings-toggle"><span><strong>Processing updates</strong><small>Show notifications when document processing finishes or fails.</small></span><input type="checkbox" checked={processingNotifications} onChange={(event) => setProcessingNotifications(event.target.checked)} /></label><label className="settings-toggle"><span><strong>AI response updates</strong><small>Show notifications for completed AI responses.</small></span><input type="checkbox" checked={aiNotifications} onChange={(event) => setAiNotifications(event.target.checked)} /></label><div className="settings-confirmation" role="status"><Check size={15} />Notification preferences are saved on this device.</div></div>}
        {activeTab === "privacy" && <div className="settings-options"><div className="privacy-status"><ShieldCheck size={18} /><div><strong>Secure session active</strong><p>Your session is protected by an expiring access token and a refresh cookie.</p></div></div><div className="privacy-status"><ShieldCheck size={18} /><div><strong>Private document workspace</strong><p>Document searches, downloads, dashboard metrics and AI retrieval are scoped to your account.</p></div></div><button type="button" className="button button--secondary settings-logout" onClick={() => void logout()}><LogOut size={15} />Log out of this workspace</button></div>}
      </section>
    </div>
  </div>;
}
