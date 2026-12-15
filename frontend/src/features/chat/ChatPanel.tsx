import { ArrowUp, Bot, Sparkles } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { AgentEvent, ChatMessage } from "../../types/paint";
import { renderMarkdown } from "./renderMarkdown";

type Props = {
  messages: ChatMessage[];
  onSend: (message: string) => Promise<void>;
  busy: boolean;
  agentReady: boolean;
  statusNote: string | null;
  progress: AgentEvent[];
  t: (key: string) => string;
};

export function ChatPanel({
  messages,
  onSend,
  busy,
  agentReady,
  statusNote,
  progress,
  t,
}: Props) {
  const [draft, setDraft] = useState("");
  const endRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    endRef.current?.scrollIntoView?.({ behavior: "smooth", block: "end" });
  }, [messages, busy]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    const value = draft.trim();
    if (!value || busy) return;
    setDraft("");
    await onSend(value);
  }

  return (
    <section className="panel chat-panel" aria-label={t("assistant")}>
      <header className="chat-panel__heading">
        <div className="assistant-avatar">
          <Sparkles size={19} />
        </div>
        <div className="chat-panel__title">
          <h2>{t("assistant")}</h2>
          <span className={`online-indicator ${!agentReady ? "online-indicator--warn" : ""}`}>
            {busy ? t("connecting") : agentReady ? t("ready") : t("assistantUnavailable")}
          </span>
        </div>
      </header>

      {!agentReady && statusNote && (
        <p className="chat-warning" role="alert">
          {statusNote}
        </p>
      )}

      <div className="chat-messages" aria-live="polite">
        {messages.map((message, index) => (
          <div key={`${message.role}-${index}`} className={`chat-message chat-message--${message.role}`}>
            {message.role === "assistant" && (
              <span className="message-avatar">
                <Bot size={16} />
              </span>
            )}
            {message.role === "assistant" ? (
              <div className="chat-bubble chat-md">{renderMarkdown(message.content)}</div>
            ) : (
              <div className="chat-bubble">{message.content}</div>
            )}
          </div>
        ))}
        {busy && (
          <div className="chat-progress" role="status">
            <span className="typing-dots">
              <i />
              <i />
              <i />
            </span>
            <span>{progress.at(-1)?.label ?? t("connecting")}</span>
          </div>
        )}
        <div ref={endRef} />
      </div>

      <form className="chat-composer" onSubmit={submit}>
        <label className="sr-only" htmlFor="chat-input">
          {t("chatPlaceholder")}
        </label>
        <input
          id="chat-input"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder={t("chatPlaceholder")}
          maxLength={4000}
          disabled={busy}
        />
        <button
          type="submit"
          className="send-button"
          disabled={!draft.trim() || busy}
          aria-label={t("send")}
        >
          <ArrowUp size={20} />
        </button>
      </form>
      <p className="chat-disclaimer">{t("disclaimer")}</p>
    </section>
  );
}
