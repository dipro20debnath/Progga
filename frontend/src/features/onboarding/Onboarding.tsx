import { useCallback, useEffect, useState } from "react";
import { ArrowLeft, ArrowRight, Heart, Sparkles } from "lucide-react";
import { api } from "../../lib/api";
import { DEFAULT_PROFILE, type Hardware, type LanguageMode, type PersonalityId, type Profile } from "../../lib/types";
import { Button, Card, ErrorNote, Field, Input, TextArea } from "../../components/ui";
import { AuraAvatar } from "../avatar/AuraAvatar";
import { ModelPicker } from "../models/ModelPicker";
import { VoicePanel } from "../voice/VoicePanel";

export const PERSONALITIES: { id: PersonalityId; label: string; blurb: string }[] = [
  { id: "girlfriend", label: "Girlfriend-style", blurb: "Warm, caring, affectionate and playful." },
  { id: "best_friend", label: "Best Friend", blurb: "Casual, funny and always on your side." },
  { id: "assistant", label: "Personal Assistant", blurb: "Organized and productive." },
  { id: "professional", label: "Professional", blurb: "Concise and formal." },
  { id: "custom", label: "Custom", blurb: "Describe the personality yourself." },
];

export const LANGUAGES: { id: LanguageMode; label: string }[] = [
  { id: "auto", label: "Automatic (বাংলা + English)" },
  { id: "bn", label: "বাংলা (Bangla)" },
  { id: "en", label: "English" },
];

const STEPS = ["Welcome", "Names", "Personality", "Brain", "Voice"] as const;

export function Onboarding({ onDone }: { onDone: (p: Profile) => void }) {
  const [step, setStep] = useState(0);
  const [profile, setProfile] = useState<Profile>(DEFAULT_PROFILE);
  const [hw, setHw] = useState<Hardware | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.hardware().then((r) => setHw(r.hardware)).catch(() => setHw(null));
  }, []);

  const update = useCallback((p: Partial<Profile>) => setProfile((cur) => ({ ...cur, ...p })), []);
  const selectModel = useCallback((id: string) => update({ model: id }), [update]);

  const save = async (p: Profile) => {
    setSaving(true);
    setError(null);
    try {
      const r = await api.saveProfile(p);
      return r.profile;
    } catch (e) {
      setError((e as Error).message);
      return null;
    } finally {
      setSaving(false);
    }
  };

  // The voice step talks to the backend (previews, online toggle), so the profile is saved before it.
  const voiceChange = async (p: Partial<Profile>) => {
    const next = { ...profile, ...p };
    setProfile(next);
    await save(next);
  };

  const next = async () => {
    if (step === 3) {
      if (!(await save(profile))) return;
    }
    setStep((s) => Math.min(STEPS.length - 1, s + 1));
  };

  const finish = async () => {
    const saved = await save(profile);
    if (saved) onDone(saved);
  };

  const canNext = step !== 1 || (profile.user_name.trim() && profile.companion_name.trim());

  return (
    <div className="mx-auto flex min-h-full max-w-5xl flex-col px-6 py-8">
      <div className="mb-8 flex items-center gap-2" aria-label="Setup progress">
        {STEPS.map((s, i) => (
          <div key={s} className="flex flex-1 flex-col gap-1.5">
            <div className={`h-1 rounded-full ${i <= step ? "bg-gradient-to-r from-violet-400 to-fuchsia-400" : "bg-white/10"}`} />
            <span className={`text-[11px] ${i === step ? "text-violet-100" : "text-violet-300/50"}`}>{s}</span>
          </div>
        ))}
      </div>

      <div className="flex-1">
        {step === 0 && (
          <div className="grid items-center gap-8 md:grid-cols-2">
            <div className="h-96">
              <AuraAvatar mood="idle" name="PROGGA" />
            </div>
            <div className="space-y-5">
              <h1 className="font-display text-4xl font-semibold leading-tight text-violet-50">
                Hello! I&apos;m <span className="bg-gradient-to-r from-violet-300 to-fuchsia-300 bg-clip-text text-transparent">PROGGA</span>.
              </h1>
              <p className="text-lg text-violet-200/80">হ্যালো! আমি প্রজ্ঞা — তোমার নিজের AI সঙ্গী।</p>
              <p className="text-sm leading-relaxed text-violet-300/80">
                I live on your computer: your chats, memories and voice stay with you. I&apos;m an AI, and I&apos;ll
                always be honest about that. Let&apos;s set me up in a minute.
              </p>
              {hw && (
                <div className="text-xs text-violet-300/60">
                  Detected: {hw.cpu} · {hw.ram_gb} GB RAM · {hw.gpus.map((g) => g.name).join(", ") || "no GPU"} ·{" "}
                  {hw.disk_free_gb} GB free
                </div>
              )}
            </div>
          </div>
        )}

        {step === 1 && (
          <Card className="mx-auto max-w-xl space-y-5">
            <h2 className="font-display text-2xl font-semibold">What should I call you?</h2>
            <Field label="Your name" hint="Only stored on this computer.">
              <Input
                autoFocus
                value={profile.user_name}
                maxLength={60}
                placeholder="e.g. Rafi / রাফি"
                onChange={(e) => update({ user_name: e.target.value })}
              />
            </Field>
            <Field label="Your companion's name">
              <Input
                value={profile.companion_name}
                maxLength={40}
                onChange={(e) => update({ companion_name: e.target.value })}
              />
            </Field>
          </Card>
        )}

        {step === 2 && (
          <div className="space-y-6">
            <h2 className="font-display text-2xl font-semibold">How should {profile.companion_name || "I"} be with you?</h2>
            <div className="grid gap-3 md:grid-cols-3">
              {PERSONALITIES.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => update({ personality: p.id })}
                  className={`glass rounded-2xl p-4 text-left transition hover:bg-white/8 ${profile.personality === p.id ? "ring-2 ring-fuchsia-400/70" : ""}`}
                >
                  <div className="flex items-center gap-2 font-medium">
                    {p.id === "girlfriend" ? <Heart size={16} className="text-pink-300" /> : <Sparkles size={16} className="text-violet-300" />}
                    {p.label}
                  </div>
                  <div className="mt-1 text-xs text-violet-300/70">{p.blurb}</div>
                </button>
              ))}
            </div>
            {profile.personality === "custom" && (
              <Field label="Describe the personality">
                <TextArea
                  rows={3}
                  maxLength={2000}
                  value={profile.custom_personality}
                  placeholder="e.g. A calm, poetic friend who loves Rabindranath and tea."
                  onChange={(e) => update({ custom_personality: e.target.value })}
                />
              </Field>
            )}
            <div>
              <div className="mb-2 text-sm font-medium">Language</div>
              <div className="flex flex-wrap gap-2">
                {LANGUAGES.map((l) => (
                  <Button key={l.id} variant={profile.language === l.id ? "primary" : "outline"} onClick={() => update({ language: l.id })}>
                    {l.label}
                  </Button>
                ))}
              </div>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="space-y-4">
            <h2 className="font-display text-2xl font-semibold">Choose {profile.companion_name}&apos;s brain</h2>
            <p className="text-sm text-violet-300/80">
              Picked for your hardware. Smaller = faster replies. You can change this any time in Models.
            </p>
            <ModelPicker selected={profile.model} onSelect={selectModel} />
          </div>
        )}

        {step === 4 && (
          <div className="space-y-4">
            <h2 className="font-display text-2xl font-semibold">Choose {profile.companion_name}&apos;s voice</h2>
            <VoicePanel profile={profile} onChange={(p) => void voiceChange(p)} />
          </div>
        )}
      </div>

      <div className="mt-8 space-y-3">
        <ErrorNote>{error}</ErrorNote>
        <div className="flex items-center justify-between">
          <Button variant="ghost" onClick={() => setStep((s) => Math.max(0, s - 1))} disabled={step === 0}>
            <ArrowLeft size={16} /> Back
          </Button>
          {step < STEPS.length - 1 ? (
            <div className="flex items-center gap-3">
              {step === 3 && !profile.model && <span className="text-xs text-violet-300/70">You can pick a model later</span>}
              <Button onClick={() => void next()} disabled={!canNext || saving}>
                {step === 0 ? "Let's begin" : "Next"} <ArrowRight size={16} />
              </Button>
            </div>
          ) : (
            <Button onClick={() => void finish()} disabled={saving}>
              Start talking to {profile.companion_name} <Heart size={16} />
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
