import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Mic, MicOff, Plus, Send, Square, Trash2, Volume2, VolumeX } from "lucide-react";
import { api } from "../../lib/api";
import { MicRecorder } from "../../lib/recorder";
import { SentenceSplitter, SpeechQueue } from "../../lib/speech";
import type { AvatarMood, ChatEvent, Conversation, Message, Profile } from "../../lib/types";
import { Button } from "../../components/ui";
import { Avatar } from "../avatar/Avatar";

export function ChatPage({
  profile,
  llmOk,
  onProfileChange,
}: {
  profile: Profile;
  llmOk: boolean;
  onProfileChange: (p: Partial<Profile>) => void;
}) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [convId, setConvId] = useState<number | null>(null);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const recRef = useRef<MicRecorder | null>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const prefsRef = useRef({ voiceEn: profile.voice_en, voiceBn: profile.voice_bn });
  prefsRef.current = { voiceEn: profile.voice_en, voiceBn: profile.voice_bn };
  const speech = useMemo(() => new SpeechQueue(() => prefsRef.current), []);

  useEffect(() => speech.onSpeakingChange(setSpeaking), [speech]);
  useEffect(() => () => speech.stop(), [speech]);

  const loadConversations = useCallback(async () => {
    try {
      setConversations((await api.conversations()).conversations);
    } catch {
      /* sidebar is best-effort */
    }
  }, []);

  useEffect(() => {
    void loadConversations();
  }, [loadConversations]);

  // Warm the model with the current personality as soon as the chat is on screen (and again when the
  // personality changes), so the user's first message doesn't pay for model loading + prompt processing.
  const p = profile;
  useEffect(() => {
    api.warmup().catch(() => undefined);
  }, [
    p.model, p.user_name, p.companion_name, p.personality, p.custom_personality,
    p.language, p.response_length, p.affection, p.humor, p.formality,
  ]);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const openConversation = async (id: number) => {
    stop();
    const r = await api.conversation(id);
    setConvId(id);
    setMessages(r.messages.filter((m) => m.role !== ("system" as string)));
  };

  const newChat = () => {
    stop();
    setConvId(null);
    setMessages([]);
    inputRef.current?.focus();
  };

  const removeConversation = async (id: number) => {
    if (!window.confirm("Delete this conversation permanently?")) return;
    await api.deleteConversation(id);
    if (id === convId) newChat();
    void loadConversations();
  };

  function stop() {
    abortRef.current?.abort();
    abortRef.current = null;
    speech.stop();
  }

  const send = async (textArg?: string) => {
    const text = (textArg ?? input).trim();
    if (!text || busy) return;
    if (!profile.model) {
      setNotice("Choose an AI model in Models first.");
      return;
    }
    stop();
    setNotice(null);
    setInput("");
    setBusy(true);
    setMessages((m) => [...m, { role: "user", content: text }, { role: "assistant", content: "", pending: true }]);

    const ac = new AbortController();
    abortRef.current = ac;
    const splitter = new SentenceSplitter();
    const voiceOn = profile.voice_enabled;
    let reply = "";

    const patchLast = (fn: (m: Message) => Message) =>
      setMessages((ms) => ms.map((m, i) => (i === ms.length - 1 ? fn(m) : m)));

    try {
      await api.chat(
        { message: text, conversation_id: convId },
        (ev: ChatEvent) => {
          if (ev.type === "start") setConvId(ev.conversation_id);
          else if (ev.type === "delta") {
            reply += ev.text;
            patchLast((m) => ({ ...m, content: reply }));
            if (voiceOn) splitter.push(ev.text).forEach((s) => speech.enqueue(s));
          } else if (ev.type === "done") {
            patchLast((m) => ({ ...m, pending: false, id: ev.message_id ?? undefined }));
            if (voiceOn) splitter.flush().forEach((s) => speech.enqueue(s));
          } else if (ev.type === "error") {
            patchLast((m) => ({ ...m, pending: false, error: true, content: ev.message }));
          }
        },
        ac.signal,
      );
    } catch (e) {
      const aborted = (e as Error).name === "AbortError";
      patchLast((m) =>
        aborted
          ? { ...m, pending: false, content: (m.content || "") + (m.content ? " …" : "(stopped)") }
          : { ...m, pending: false, error: true, content: (e as Error).message },
      );
    } finally {
      setBusy(false);
      abortRef.current = null;
      void loadConversations();
    }
  };

  const toggleMic = async () => {
    if (recording) {
      setRecording(false);
      const blob = await recRef.current!.stop();
      if (blob.size < 2000) return;
      setTranscribing(true);
      try {
        const r = await api.stt(blob, profile.language);
        if (r.text) await send(r.text);
        else setNotice("I couldn't hear anything — try again a bit closer to the mic.");
      } catch (e) {
        setNotice((e as Error).message);
      } finally {
        setTranscribing(false);
      }
      return;
    }
    speech.stop(); // barge-in: talking interrupts her
    try {
      recRef.current = new MicRecorder();
      await recRef.current.start();
      setRecording(true);
    } catch {
      setNotice("Microphone permission was denied or no microphone was found.");
    }
  };

  const mood: AvatarMood = recording ? "listening" : speaking ? "speaking" : busy || transcribing ? "thinking" : "idle";
  const empty = messages.length === 0;

  return (
    <div className="flex h-full min-h-0">
      {/* conversations */}
      <aside className="hidden w-60 shrink-0 flex-col border-r border-white/5 p-3 xl:flex">
        <Button variant="outline" onClick={newChat} className="mb-3">
          <Plus size={16} /> New chat
        </Button>
        <div className="scroll-thin flex-1 space-y-1 overflow-y-auto">
          {conversations.map((c) => (
            <div
              key={c.id}
              className={`group flex items-center gap-1 rounded-lg px-2 py-1.5 text-sm ${c.id === convId ? "bg-white/10 text-violet-50" : "text-violet-200/70 hover:bg-white/5"}`}
            >
              <button className="flex-1 truncate text-left" onClick={() => void openConversation(c.id)}>
                {c.title}
              </button>
              <button
                aria-label={`Delete ${c.title}`}
                className="opacity-0 transition group-hover:opacity-100"
                onClick={() => void removeConversation(c.id)}
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))}
          {!conversations.length && <div className="px-2 text-xs text-violet-300/50">No conversations yet.</div>}
        </div>
      </aside>

      {/* avatar */}
      <section className="relative hidden w-[38%] max-w-[520px] shrink-0 lg:block">
        <Avatar avatar={profile.avatar} mood={mood} name={profile.companion_name} />
      </section>

      {/* chat */}
      <section className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between gap-3 border-b border-white/5 px-5 py-3">
          <div className="min-w-0">
            <div className="truncate font-display text-lg font-semibold">{profile.companion_name}</div>
            <div className="flex items-center gap-2 text-xs text-violet-300/70">
              <span className={`h-2 w-2 rounded-full ${llmOk ? "bg-emerald-400" : "bg-rose-400"}`} />
              {llmOk ? `Offline brain · ${profile.model ?? "no model"}` : "AI runtime not running"}
              {profile.online_voice_allowed && <span className="text-amber-200/70">· online voice on</span>}
            </div>
          </div>
          <Button
            variant="ghost"
            aria-label={profile.voice_enabled ? "Mute voice" : "Unmute voice"}
            onClick={() => {
              if (profile.voice_enabled) speech.stop();
              onProfileChange({ voice_enabled: !profile.voice_enabled });
            }}
          >
            {profile.voice_enabled ? <Volume2 size={18} /> : <VolumeX size={18} />}
          </Button>
        </header>

        <div ref={listRef} className="scroll-thin flex-1 space-y-4 overflow-y-auto px-5 py-6" aria-live="polite">
          {empty && (
            <div className="mx-auto mt-10 max-w-md text-center">
              <div className="lg:hidden h-64">
                <Avatar avatar={null} mood={mood} name={profile.companion_name} />
              </div>
              <p className="font-display text-2xl text-violet-50">Hi {profile.user_name} 💜</p>
              <p className="mt-2 text-sm text-violet-300/70">
                Say anything — in বাংলা or English. Press the mic to talk, or type below.
              </p>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[80%] whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-[15px] leading-relaxed ${
                  m.role === "user"
                    ? "bg-gradient-to-br from-violet-500 to-fuchsia-500 text-white"
                    : m.error
                      ? "border border-rose-400/30 bg-rose-500/10 text-rose-100"
                      : "glass text-violet-50"
                }`}
              >
                {m.content || (m.pending ? <TypingDots /> : "")}
              </div>
            </div>
          ))}
        </div>

        <footer className="border-t border-white/5 p-4">
          {notice && <div className="mb-2 text-xs text-amber-200/90">{notice}</div>}
          <div className="glass flex items-end gap-2 rounded-2xl p-2">
            <button
              type="button"
              aria-label={recording ? "Stop recording and send" : "Talk"}
              onClick={() => void toggleMic()}
              disabled={!MicRecorder.supported() || transcribing}
              title={MicRecorder.supported() ? "Push to talk" : "Microphone not supported"}
              className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl transition ${
                recording ? "animate-pulse bg-rose-500 text-white" : "bg-white/8 text-violet-100 hover:bg-white/12"
              } disabled:opacity-40`}
            >
              {recording ? <MicOff size={20} /> : <Mic size={20} />}
            </button>
            <textarea
              ref={inputRef}
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  void send();
                }
                if (e.key === "Escape") stop();
              }}
              placeholder={transcribing ? "Listening to what you said…" : `Message ${profile.companion_name}…`}
              aria-label="Message"
              className="max-h-40 min-h-11 flex-1 resize-none bg-transparent px-2 py-2.5 text-[15px] text-violet-50 outline-none placeholder:text-violet-300/40"
            />
            {busy || speaking ? (
              <Button variant="outline" onClick={stop} aria-label="Stop" className="h-11">
                <Square size={16} /> Stop
              </Button>
            ) : (
              <Button onClick={() => void send()} disabled={!input.trim()} aria-label="Send" className="h-11">
                <Send size={16} />
              </Button>
            )}
          </div>
          <div className="mt-1.5 text-center text-[11px] text-violet-300/40">
            {profile.companion_name} is an AI running on your computer. Enter to send · Shift+Enter new line · Esc to stop
          </div>
        </footer>
      </section>
    </div>
  );
}

function TypingDots() {
  return (
    <span className="inline-flex gap-1 py-1" aria-label="Thinking">
      {[0, 1, 2].map((i) => (
        <span key={i} className="h-2 w-2 animate-bounce rounded-full bg-violet-300/80" style={{ animationDelay: `${i * 120}ms` }} />
      ))}
    </span>
  );
}
