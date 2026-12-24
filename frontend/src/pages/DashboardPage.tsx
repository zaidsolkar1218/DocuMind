import { ArrowUpRight, FileText, MessageSquareText, Plus, UploadCloud } from "lucide-react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";

import { SectionHeader } from "../components/SectionHeader";
import { StatusPill } from "../components/StatusPill";
import { apiRequest } from "../services/api";

type DocumentRecord = { id: string; original_filename: string; file_type: string; file_size: number; processing_status: string; created_at?: string | null };
type DashboardSummary = { documents_total: number; documents_processed: number; documents_processing: number; documents_failed: number; storage_used: number; conversations_total: number; ai_requests: number; file_type_counts: Record<string, number>; recent_uploads: DocumentRecord[] };

function formatBytes(bytes: number) { if (bytes < 1024) return `${bytes} B`; if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`; return `${(bytes / (1024 * 1024)).toFixed(1)} MB`; }

export function DashboardPage() {
  const summary = useQuery({ queryKey: ["dashboard-summary"], queryFn: () => apiRequest<DashboardSummary>("/dashboard/summary") });
  const data = summary.data;
  return <div className="dashboard-page">
    <SectionHeader eyebrow="Your workspace" title="Overview" description="A live view of your document intelligence workspace." action={<Link to="/documents" className="button"><UploadCloud size={16} />Add documents</Link>} />
    {summary.isLoading ? <div className="dashboard-loading" role="status">Loading workspace metrics…</div> : summary.isError ? <div className="upload-error" role="alert">Workspace metrics could not be loaded. Refresh to try again.</div> : <>
      <section className="stat-grid" aria-label="Workspace metrics">
        <div className="stat-card"><div className="stat-card__head"><span>Documents</span><FileText size={17} /></div><strong>{data?.documents_total ?? 0}</strong><small>{data?.documents_processed ?? 0} processed · {data?.documents_processing ?? 0} in progress</small></div>
        <div className="stat-card"><div className="stat-card__head"><span>Storage used</span><FileText size={17} /></div><strong>{formatBytes(data?.storage_used ?? 0)}</strong><small>{data?.documents_failed ?? 0} failed documents</small></div>
        <div className="stat-card stat-card--accent"><div className="stat-card__head"><span>AI activity</span><span className="live-dot" /></div><strong>{data?.ai_requests ?? 0}</strong><small>{data?.conversations_total ?? 0} saved conversations</small></div>
      </section>
      <section className="dashboard-grid">
        <div className="panel panel--large"><div className="panel__header"><div><p className="eyebrow">Continue your work</p><h2>Recent uploads</h2></div><Link className="icon-button" aria-label="Open documents" to="/documents"><ArrowUpRight size={17} /></Link></div>
          {data?.recent_uploads.length ? <div className="recent-upload-list">{data.recent_uploads.map((document) => <Link className="recent-upload" to="/documents" key={document.id}><FileText size={16} /><span><strong>{document.original_filename}</strong><small>{document.file_type.toUpperCase()} · {document.processing_status}</small></span><ArrowUpRight size={14} /></Link>)}</div> : <div className="empty-state"><div className="empty-state__icon"><MessageSquareText size={22} /></div><h3>Your workspace is quiet—for now.</h3><p>Upload a document to start asking questions, finding evidence and building your first research thread.</p><Link to="/documents" className="button button--secondary"><Plus size={16} />Upload your first document</Link></div>}
        </div>
        <div className="panel"><div className="panel__header"><div><p className="eyebrow">Library mix</p><h2>File types</h2></div></div>{data?.file_type_counts && Object.keys(data.file_type_counts).length ? <div className="type-summary">{Object.entries(data.file_type_counts).map(([type, count]) => <div key={type}><span>{type.toUpperCase()}</span><strong>{count}</strong></div>)}</div> : <p className="panel-muted">Your file types will appear here after the first upload.</p>}</div>
      </section>
      <section className="workspace-note"><StatusPill tone="success">Workspace online</StatusPill><span>Metrics are scoped to your account and update after library changes.</span></section>
    </>}
  </div>;
}
