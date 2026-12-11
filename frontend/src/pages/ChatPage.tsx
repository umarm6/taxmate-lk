// Chat with the TaxMate agents. Replies stream in token by token.

import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from "react";
import { useQueryClient } from "@tanstack/react-query";
import { MessageSquarePlus, Send, Sparkles, Trash2 } from "lucide-react";
import {
  keys,
  useConversations,
  useCreateConversation,
  useDeleteConversation,
  useHealth,
  useMessages,
} from "../api/queries";
import { MessageBubble } from "../components/chat/MessageBubble";
import { Button, cx, ErrorText, Spinner } from "../components/ui";
import { streamChat } from "../lib/sse";
import type { AgentName, ChatMessage } from "../types";

const SUGGESTIONS = [
  "I earn $1,500 a month from Upwork. How much tax will I pay?",
  "When are the quarterly instalments due?",
  "How much have I earned this tax year?",
  "මට TIN එකක් ඕනෙද?",
];

/** The assistant reply that is still arriving */
interface Draft {
  content: string;
  agent: AgentName | null;
  tools: string[];
}

export function ChatPage() {
  const qc = useQueryClient();
  const health = useHealth();
  const conversations = useConversations();
  const createConv = useCreateConversation();
  const deleteConv = useDeleteConversation();
  const [activeId, setActiveId] = useState<number | null>(null);
  const messages = useMessages(activeId);

  const [input, setInput] = useState("");
  const [pendingUser, setPendingUser] = useState<string | null>(null); // shown instantly
  const [draft, setDraft] = useState<Draft | null>(null);
  const [error, setError] = useState<string | null>(null);
  const bottom = useRef<HTMLDivElement>(null);
  const abort = useRef<AbortController | null>(null);

  // Open the most recent conversation once, when the page first loads.
  // (Only once: otherwise "New chat" sets activeId to null and this would reopen the old chat.)
  const autoOpened = useRef(false);
  useEffect(() => {
    if (autoOpened.current || !conversations.data) return;
    autoOpened.current = true;
    if (conversations.data.length) setActiveId(conversations.data[0].id);
  }, [conversations.data]);

  // Keep the newest message in view
  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.data, draft?.content, pendingUser]);

  const busy = draft !== null;

  const send = async (text: string) => {
    const content = text.trim();
    if (!content || busy) return;
    setInput("");
    setError(null);

    // Create a conversation on the first message
    let convId = activeId;
    if (convId === null) {
      convId = (await createConv.mutateAsync()).id;
      setActiveId(convId);
    }

    setPendingUser(content);
    setDraft({ content: "", agent: null, tools: [] });
    abort.current = new AbortController();
    try {
      await streamChat(
        convId,
        content,
        (e) => {
          if (e.type === "route")
            setDraft((d) => d && { ...d, agent: e.agent });
          else if (e.type === "tool")
            setDraft((d) => d && { ...d, tools: [...d.tools, e.name] });
          else if (e.type === "token")
            setDraft((d) => d && { ...d, content: d.content + e.text });
          else if (e.type === "error") setError(e.detail);
          else if (e.type === "done") {
            // Put the saved messages into the cache so there's no flicker
            qc.setQueryData<ChatMessage[]>(
              keys.messages(convId!),
              (old = []) => [
                ...old,
                {
                  id: -Date.now(),
                  role: "user",
                  content,
                  agent: null,
                  tools: [],
                  created_at: new Date().toISOString(),
                },
                e.message,
              ],
            );
          }
        },
        abort.current.signal,
      );
    } catch (err) {
      if ((err as Error).name !== "AbortError")
        setError((err as Error).message);
    } finally {
      setDraft(null);
      setPendingUser(null);
      qc.invalidateQueries({ queryKey: keys.messages(convId) });
      qc.invalidateQueries({ queryKey: keys.conversations }); // new title / order
      qc.invalidateQueries({ queryKey: ["summary"] }); // the bookkeeper may have saved income
      qc.invalidateQueries({ queryKey: ["income"] });
    }
  };

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    send(input);
  };
  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send(input);
    } // Shift+Enter = new line
  };

  const newChat = () => {
    abort.current?.abort();
    setActiveId(null);
    setError(null);
    setInput("");
  };
  const history = activeId === null ? [] : (messages.data ?? []);
  const empty = !history.length && !pendingUser;

  return (
    <div className="mx-auto flex h-[calc(100vh-8rem)] max-w-6xl gap-6">
      {/* Conversation list */}
      <aside className="hidden w-60 shrink-0 flex-col gap-2 lg:flex">
        <Button variant="secondary" onClick={newChat}>
          <MessageSquarePlus className="size-4" /> New chat
        </Button>
        <ul className="flex-1 space-y-1 overflow-y-auto">
          {conversations.data?.map((c) => (
            <li key={c.id} className="group flex items-center">
              <button
                onClick={() => setActiveId(c.id)}
                className={cx(
                  "min-w-0 flex-1 truncate rounded-lg px-3 py-2 text-left text-sm",
                  c.id === activeId
                    ? "bg-brand-50 font-semibold text-brand-700"
                    : "text-ink-700 hover:bg-ink-100",
                )}
              >
                {c.title}
              </button>
              <button
                aria-label="Delete chat"
                className="invisible p-1.5 text-ink-500 hover:text-red-700 group-hover:visible"
                onClick={() => {
                  deleteConv.mutate(c.id);
                  if (c.id === activeId) setActiveId(null);
                }}
              >
                <Trash2 className="size-3.5" />
              </button>
            </li>
          ))}
        </ul>
      </aside>

      {/* Messages + input */}
      <section className="flex min-w-0 flex-1 flex-col rounded-2xl border border-ink-100 bg-paper">
        {/* Phones: the sidebar is hidden, so offer "New chat" here */}
        {activeId !== null && (
          <div className="flex justify-end border-b border-ink-100 p-2 lg:hidden">
            <Button variant="secondary" onClick={newChat}>
              <MessageSquarePlus className="size-4" /> New chat
            </Button>
          </div>
        )}
        <div
          className="flex-1 space-y-5 overflow-y-auto p-4 md:p-6"
          aria-live="polite"
        >
          {empty && (
            <div className="mx-auto max-w-lg pt-8 text-center">
              <Sparkles className="mx-auto size-8 text-gold-400" />
              <h1 className="mt-3 text-2xl font-extrabold tracking-tight">
                Ask TaxMate
              </h1>
              <p className="mt-1 text-sm text-ink-500">
                A calculator, a tax-rules expert and a bookkeeper — the right
                one answers. English, සිංහල or தமிழ்.
              </p>
              <div className="mt-6 grid gap-2 sm:grid-cols-2">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => send(s)}
                    disabled={busy || health.data?.ai_configured === false}
                    className="rounded-xl border border-ink-100 bg-white p-3 text-left text-sm hover:border-brand-500 disabled:opacity-50"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.isLoading && activeId !== null && <Spinner />}
          {history.map((m) => (
            <MessageBubble key={m.id} {...m} />
          ))}
          {pendingUser && <MessageBubble role="user" content={pendingUser} />}
          {draft && (
            <MessageBubble
              role="assistant"
              agent={draft.agent}
              tools={draft.tools}
              streaming
              content={
                draft.content ||
                (draft.tools.length ? "Working on it…" : "Thinking…")
              }
            />
          )}
          <div ref={bottom} />
        </div>

        <form
          onSubmit={onSubmit}
          className="border-t border-ink-100 bg-white p-3 md:rounded-b-2xl"
        >
          {health.data?.ai_configured === false && (
            <p className="mb-2 text-sm text-gold-600">
              AI is off: set OPENROUTER_API_KEY in backend/.env and restart the
              backend.
            </p>
          )}
          {error && (
            <div className="mb-2">
              <ErrorText error={error} />
            </div>
          )}
          <div className="flex items-end gap-2">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={onKeyDown}
              rows={1}
              placeholder="Ask about your tax…"
              aria-label="Message"
              className="max-h-40 min-h-[44px] flex-1 resize-none rounded-xl border border-ink-300 px-3 py-2.5 text-[15px] focus:border-brand-500 focus:outline-none focus:ring-3 focus:ring-brand-100"
            />
            <Button
              type="submit"
              className="h-11"
              loading={busy}
              disabled={!input.trim()}
              aria-label="Send"
            >
              {!busy && <Send className="size-4" />}
            </Button>
          </div>
        </form>
      </section>
    </div>
  );
}
