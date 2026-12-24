import { ArrowUp, Check, FileText, MessageSquare, Plus, Sparkles, Trash2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { SectionHeader } from "../components/SectionHeader";
import { apiRequest, streamApiRequest } from "../services/api";

type Citation = { chunk_id: string; document_id: string; document_name: string; excerpt: string; page_number?: number | null; section_title?: string | null };
type Message = { id: string; role: "user" | "assistant"; content: string; citations?: Citation[] };
type Conversation = { id: string; title: string; created_at?: string | null; updated_at?: string | null };
type ConversationDetail = Conversation & { messages: Message[] };
type DocumentRecord = { id: string; original_filename: string; processing_status: string };
type EventPayload = { type: "token" | "complete"; content?: string; message?: Message };

export function ChatPage() {
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [selectedDocuments, setSelectedDocuments] = useState<string[]>([]);
  const [draft, setDraft] = useState("");
  const [pendingMessages, setPendingMessages] = useState<Message[]>([]);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const conversations = useQuery({ queryKey: ["conversations"], queryFn: () => apiRequest<Conversation[]>("/chat/conversations") });
  const documents = useQuery({ queryKey: ["documents"], queryFn: () => apiRequest<{ items: DocumentRecord[] }>("/documents") });
  const detail = useQuery({ queryKey: ["conversation", selectedId], queryFn: () => apiRequest<ConversationDetail>(`/chat/conversations/${selectedId}`), enabled: Boolean(selectedId) });

  useEffect(() => {
    if (!selectedId && conversations.data?.length) setSelectedId(conversations.data[0].id);
  }, [conversations.data, selectedId]);

  const createConversation = useMutation({
    mutationFn: () => apiRequest<Conversation>("/chat/conversations", { method: "POST", body: JSON.stringify({}) }),
    onSuccess: (conversation) => { setSelectedId(conversation.id); setPendingMessages([]); void queryClient.invalidateQueries({ queryKey: ["conversations"] }); },
  });
  const deleteConversation = useMutation({
    mutationFn: (id: string) => apiRequest<void>(`/chat/conversations/${id}`, { method: "DELETE" }),
    onSuccess: (_, id) => { if (selectedId === id) { setSelectedId(null); setPendingMessages([]); } void queryClient.invalidateQueries({ queryKey: ["conversations"] }); },
  });

  const messages = useMemo(() => [...(detail.data?.messages ?? []), ...pendingMessages], [detail.data?.messages, pendingMessages]);
  const readyDocuments = documents.data?.items.filter((document) => document.processing_status === "completed") ?? [];

  async function submitQuestion() {
    const content = draft.trim();
    if (!content || sending) return;
    setError("");
    let conversationId = selectedId;
    if (!conversationId) conversationId = (await createConversation.mutateAsync()).id;
    const userMessage: Message = { id: `pending-user-${Date.now()}`, role: "user", content };
    const assistantMessage: Message = { id: `pending-assistant-${Date.now()}`, role: "assistant", content: "", citations: [] };
    setPendingMessages([userMessage, assistantMessage]);
    setDraft("");
    setSending(true);
    try {
      await streamApiRequest(`/chat/conversations/${conversationId}/messages/stream`, { content, document_ids: selectedDocuments.length ? selectedDocuments : null, top_k: 5 }, (event: EventPayload) => {
        if (event.type === "token") setPendingMessages((current) => current.map((message) => message.id === assistantMessage.id ? { ...message, content: `${message.content}${event.content ?? ""}` } : message));
        if (event.type === "complete" && event.message) setPendingMessages((current) => current.map((message) => message.id === assistantMessage.id ? event.message as Message : message));
      });
      await queryClient.invalidateQueries({ queryKey: ["conversation", conversationId] });
      await queryClient.invalidateQueries({ queryKey: ["conversations"] });
      setPendingMessages([]);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "The response could not be generated.");
    } finally {
      setSending(false);
    }
  }

  return <div className="chat-page">
    <SectionHeader eyebrow="Your research companion" title="AI Chat" description="Ask questions grounded in the documents you select." action={<button className="button button--secondary" onClick={() => createConversation.mutate()}><Plus size={16} />New conversation</button>} />
    <div className="chat-workspace chat-workspace--active">
      <aside className="chat-history" aria-label="Conversation history">
        <div className="chat-history__heading"><span>Conversations</span><button className="icon-button" aria-label="New conversation" onClick={() => createConversation.mutate()}><Plus size={15} /></button></div>
        {conversations.isLoading ? <span className="chat-muted">Loading…</span> : conversations.data?.length ? conversations.data.map((conversation) => <button className={`conversation-row ${conversation.id === selectedId ? "conversation-row--active" : ""}`} key={conversation.id} onClick={() => { setSelectedId(conversation.id); setPendingMessages([]); }}><MessageSquare size={14} /><span>{conversation.title}</span><Trash2 size={13} onClick={(event) => { event.stopPropagation(); deleteConversation.mutate(conversation.id); }} /></button>) : <span className="chat-muted">No conversations yet.</span>}
      </aside>
      <aside className="chat-sources" aria-label="Document sources"><p className="eyebrow">Sources</p>{readyDocuments.length ? readyDocuments.map((document) => <label className="source-option" key={document.id}><input type="checkbox" aria-label={document.original_filename} checked={selectedDocuments.includes(document.id)} onChange={() => setSelectedDocuments((current) => current.includes(document.id) ? current.filter((id) => id !== document.id) : [...current, document.id])} /><FileText size={14} aria-hidden="true" /><span>{document.original_filename}</span>{selectedDocuments.includes(document.id) && <Check size={13} aria-hidden="true" />}</label>) : <div className="source-empty"><FileText size={20} aria-hidden="true" /><span>Processed documents will appear here.</span></div>}</aside>
      <section className="chat-main">
        {messages.length ? <div className="message-list">{messages.map((message) => <article className={`chat-message chat-message--${message.role}`} key={message.id}><div className="message-role">{message.role === "assistant" ? <Sparkles size={13} /> : "You"}</div><div className="message-content">{message.content || (sending ? "Thinking…" : "")}{message.citations?.length ? <div className="citation-list">{message.citations.map((citation) => <div className="citation-card" key={citation.chunk_id}><FileText size={13} /><span><strong>{citation.document_name || "Source document"}</strong>{citation.page_number ? ` · page ${citation.page_number}` : ""}<small>{citation.excerpt}</small></span></div>)}</div> : null}</div></article>)}</div> : <div className="chat-welcome"><div className="chat-welcome__icon"><Sparkles size={20} /></div><h2>What would you like to understand?</h2><p>Select processed documents, then ask for a summary, an explanation or the evidence behind a claim.</p><div className="prompt-suggestions">{["Summarize the key findings", "What are the main risks?", "Show me the supporting evidence"].map((suggestion) => <button key={suggestion} onClick={() => setDraft(suggestion)}>{suggestion}</button>)}</div></div>}
        {error && <div className="auth-error" role="alert">{error}</div>}
        <form className="chat-composer" onSubmit={(event) => { event.preventDefault(); void submitQuestion(); }}><input value={draft} onChange={(event) => setDraft(event.target.value)} placeholder="Ask a question about your sources…" disabled={sending} /><button className="composer-send" aria-label="Send" disabled={sending || !draft.trim()}><ArrowUp size={17} /></button></form>
      </section>
    </div>
  </div>;
}
