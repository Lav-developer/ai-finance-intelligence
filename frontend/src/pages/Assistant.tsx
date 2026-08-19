import React, { useEffect, useRef, useState } from "react";
import { Loader2, MessagesSquare, Send, Sparkles, Trash2 } from "lucide-react";
import { API, ChatMessage, Recommendation } from "../services/api";
import { Badge, Empty } from "../components/UI";
import { cn, formatDate } from "../utils/format";

const SUGGESTIONS = [
  "What are my top 3 expense categories?",
  "How much did I spend on Food & Dining?",
  "Am I saving more than last month?",
  "What if my expenses increase by 15%?",
  "Which categories are growing fastest?",
  "What is liquidity?",
  "How long is my cash runway?",
];

interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: ChatMessage["citations"];
  intent?: string;
  latency_ms?: number;
  created_at: string;
}

export default function Assistant() {
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [recs, setRecs] = useState<Recommendation[]>([]);
  const scrollRef = useRef<HTMLDivElement>(null);

  async function send(text?: string) {
    const message = (text ?? input).trim();
    if (!message || busy) return;
    setInput("");
    const optimistic: ChatTurn = {
      id: `local-${Date.now()}`,
      role: "user",
      content: message,
      created_at: new Date().toISOString(),
    };
    setTurns((prev) => [...prev, optimistic]);
    setBusy(true);
    try {
      const r = await API.chat(message, conversationId ?? undefined);
      setConversationId(r.conversation_id);
      setTurns((prev) => [
        ...prev,
        {
          id: `local-${r.assistant_message_id}`,
          role: "assistant",
          content: r.answer,
          citations: r.citations,
          intent: r.intent,
          latency_ms: r.latency_ms,
          created_at: r.created_at,
        },
      ]);
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    setTurns([]);
    setConversationId(null);
  }

  useEffect(() => {
    API.recommendations().then((r) => setRecs(r.items)).catch(() => undefined);
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [turns.length]);

  return (
    <div className="grid lg:grid-cols-3 gap-4">
      <div className="lg:col-span-2 card-padded flex flex-col" style={{ minHeight: "70vh" }}>
        <div className="flex items-center justify-between mb-2">
          <div>
            <h1 className="text-xl font-bold flex items-center gap-2">
              <MessagesSquare size={18} className="text-brand-600" /> AI Assistant
            </h1>
            <p className="text-xs text-ink-500">
              Numbers come from your transactions. The LLM only explains what the data already shows.
            </p>
          </div>
          <button className="btn-ghost" onClick={reset} title="Clear conversation">
            <Trash2 size={14} /> Reset
          </button>
        </div>

        <div ref={scrollRef} className="flex-1 overflow-y-auto space-y-3 pr-2 scroll-fade">
          {turns.length === 0 ? (
            <div className="space-y-4">
              <Empty
                icon={<Sparkles size={32} />}
                title="Ask anything about your money"
                subtitle="Try one of these:"
              />
              <div className="flex flex-wrap gap-2">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    className="btn-secondary text-sm"
                    onClick={() => send(s)}
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            turns.map((t) => (
              <div key={t.id} className={cn("flex", t.role === "user" ? "justify-end" : "justify-start")}>
                <div
                  className={cn(
                    "rounded-lg p-3 max-w-[85%] text-sm",
                    t.role === "user"
                      ? "bg-brand-600 text-white"
                      : "bg-ink-100 dark:bg-ink-800 text-ink-900 dark:text-ink-100"
                  )}
                >
                  <div className="whitespace-pre-wrap">{t.content}</div>
                  {t.role === "assistant" && t.citations && t.citations.length > 0 && (
                    <div className="mt-2 pt-2 border-t border-ink-200/40 dark:border-ink-700/60">
                      <div className="text-[10px] uppercase tracking-wide opacity-70 mb-1">Sources</div>
                      <div className="flex flex-wrap gap-1">
                        {t.citations.slice(0, 5).map((c, idx) => (
                          <Badge key={idx} className="bg-white/30 dark:bg-ink-700 text-ink-700 dark:text-ink-200">
                            {c.type}: {c.label}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}
                  {t.role === "assistant" && t.intent && (
                    <div className="text-[10px] mt-1 opacity-60">
                      intent: {t.intent} · {t.latency_ms ?? 0} ms
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
          {busy && (
            <div className="flex justify-start">
              <div className="bg-ink-100 dark:bg-ink-800 rounded-lg p-3 text-sm flex items-center gap-2">
                <Loader2 className="animate-spin" size={14} /> Thinking…
              </div>
            </div>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send();
          }}
          className="mt-3 flex gap-2"
        >
          <input
            className="input flex-1"
            placeholder="Ask about your money…"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={busy}
          />
          <button className="btn-primary" disabled={busy || !input.trim()} type="submit">
            <Send size={14} />
          </button>
        </form>
      </div>

      <div className="space-y-3">
        <div className="card-padded">
          <h2 className="text-sm font-semibold mb-2 flex items-center gap-2">
            <Sparkles size={14} className="text-brand-600" /> Recommendations
          </h2>
          {recs.length === 0 ? (
            <Empty title="No recommendations yet" subtitle="Import data to see personalised suggestions." />
          ) : (
            <div className="space-y-2 text-sm">
              {recs.map((r, idx) => (
                <div key={idx} className="border border-ink-100 dark:border-ink-800 rounded-lg p-3">
                  <div className="flex items-center gap-2 mb-1">
                    <Badge className={r.priority === "high" ? "bg-rose-100 text-rose-700" : r.priority === "medium" ? "bg-amber-100 text-amber-700" : "bg-sky-100 text-sky-700"}>
                      {r.priority}
                    </Badge>
                    <span className="font-medium">{r.title}</span>
                  </div>
                  <p className="text-xs text-ink-600 dark:text-ink-300">{r.explanation}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}