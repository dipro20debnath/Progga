import { useCallback, useEffect, useState, type ReactNode } from "react";
import { Activity, Boxes, Brain, Heart, MessageCircleHeart, Mic2, Puzzle, Shield, UserRound } from "lucide-react";
import { api } from "./lib/api";
import type { Health, Profile } from "./lib/types";
import { Button, ErrorNote } from "./components/ui";
import { Onboarding } from "./features/onboarding/Onboarding";
import { ChatPage } from "./features/chat/ChatPage";
import { MemoryPage } from "./features/memory/MemoryPage";
import { ModelsPage } from "./features/models/ModelsPage";
import { VoicePage } from "./features/voice/VoicePage";
import { AvatarPage } from "./features/avatar/AvatarPage";
import { PersonalityPage } from "./features/settings/PersonalityPage";
import { PrivacyPage } from "./features/settings/PrivacyPage";
import { DiagnosticsPage } from "./features/settings/DiagnosticsPage";

type Page = "chat" | "personality" | "memory" | "voice" | "avatar" | "models" | "privacy" | "diagnostics";

const NAV: { id: Page | "plugins"; label: string; icon: ReactNode; soon?: boolean }[] = [
  { id: "chat", label: "Companion", icon: <MessageCircleHeart size={19} /> },
  { id: "personality", label: "Personality", icon: <Heart size={19} /> },
  { id: "memory", label: "Memory", icon: <Brain size={19} /> },
  { id: "voice", label: "Voice", icon: <Mic2 size={19} /> },
  { id: "avatar", label: "Avatar", icon: <UserRound size={19} /> },
  { id: "models", label: "Models", icon: <Boxes size={19} /> },
  { id: "plugins", label: "Plugins", icon: <Puzzle size={19} />, soon: true },
  { id: "privacy", label: "Privacy", icon: <Shield size={19} /> },
  { id: "diagnostics", label: "Diagnostics", icon: <Activity size={19} /> },
];

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [page, setPage] = useState<Page>("chat");
  const [error, setError] = useState<string | null>(null);
  const [onboarding, setOnboarding] = useState(false);

  const refreshHealth = useCallback(async () => {
    try {
      setHealth(await api.health());
      setError(null);
    } catch {
      setError("Can't reach the PROGGA backend. Is `progga start` running?");
    }
  }, []);

  useEffect(() => {
    (async () => {
      await refreshHealth();
      try {
        const p = (await api.getProfile()).profile;
        setProfile(p);
        setOnboarding(!p);
      } catch {
        /* handled by health error */
      }
    })();
    const t = setInterval(refreshHealth, 15000);
    return () => clearInterval(t);
  }, [refreshHealth]);

  const saveProfile = useCallback(async (p: Profile) => {
    const saved = (await api.saveProfile(p)).profile;
    setProfile(saved);
  }, []);

  const patchProfile = useCallback(
    (patch: Partial<Profile>) => {
      setProfile((cur) => {
        if (!cur) return cur;
        const next = { ...cur, ...patch };
        api.saveProfile(next).catch((e: Error) => setError(e.message));
        return next;
      });
    },
    [],
  );

  if (error && !health) {
    return (
      <div className="flex h-full items-center justify-center p-6">
        <div className="max-w-md space-y-3">
          <ErrorNote>{error}</ErrorNote>
          <Button variant="outline" onClick={() => window.location.reload()}>
            Retry
          </Button>
        </div>
      </div>
    );
  }
  if (!health) return <div className="flex h-full items-center justify-center text-violet-300/70">Waking up…</div>;

  if (onboarding || !profile) {
    return (
      <div className="h-full overflow-y-auto">
        <Onboarding
          onDone={(p) => {
            setProfile(p);
            setOnboarding(false);
            setPage("chat");
            void refreshHealth();
          }}
        />
      </div>
    );
  }

  return (
    <div className="flex h-full">
      <nav className="flex w-16 shrink-0 flex-col items-center gap-1 border-r border-white/5 py-4 md:w-52 md:items-stretch md:px-3" aria-label="Main">
        <div className="mb-5 flex items-center gap-2 px-2">
          <img src="/favicon.svg" alt="" className="h-8 w-8" />
          <span className="hidden font-display text-lg font-semibold tracking-wide md:inline">PROGGA</span>
        </div>
        {NAV.map((n) => (
          <button
            key={n.id}
            disabled={n.soon}
            title={n.soon ? `${n.label} — coming soon` : n.label}
            aria-current={page === n.id ? "page" : undefined}
            onClick={() => !n.soon && setPage(n.id as Page)}
            className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition ${
              page === n.id ? "bg-white/10 text-violet-50" : "text-violet-300/70 hover:bg-white/5 hover:text-violet-100"
            } disabled:cursor-not-allowed disabled:opacity-40`}
          >
            {n.icon}
            <span className="hidden md:inline">{n.label}</span>
            {n.soon && <span className="ml-auto hidden text-[10px] uppercase md:inline">soon</span>}
          </button>
        ))}
        <div className="mt-auto hidden px-2 text-[11px] text-violet-300/40 md:block">v{health.version} · local only</div>
      </nav>
      <main className="min-w-0 flex-1 overflow-y-auto">
        {error && <div className="p-3"><ErrorNote>{error}</ErrorNote></div>}
        {page === "chat" && <ChatPage profile={profile} llmOk={health.llm.ok} onProfileChange={patchProfile} />}
        {page === "personality" && <PersonalityPage profile={profile} onSave={saveProfile} />}
        {page === "memory" && <MemoryPage companion={profile.companion_name} />}
        {page === "voice" && <VoicePage profile={profile} onChange={patchProfile} />}
        {page === "avatar" && <AvatarPage profile={profile} onChange={patchProfile} />}
        {page === "models" && <ModelsPage profile={profile} onChange={patchProfile} />}
        {page === "privacy" && <PrivacyPage />}
        {page === "diagnostics" && <DiagnosticsPage />}
      </main>
    </div>
  );
}
