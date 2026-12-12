import { useState } from "react";
import type { Profile } from "../../lib/types";
import { Button, Card, Field, Input, Select, Slider, TextArea } from "../../components/ui";
import { LANGUAGES, PERSONALITIES } from "../onboarding/Onboarding";

export function PersonalityPage({ profile, onSave }: { profile: Profile; onSave: (p: Profile) => Promise<void> }) {
  const [draft, setDraft] = useState(profile);
  const [saved, setSaved] = useState(false);
  const set = (p: Partial<Profile>) => {
    setSaved(false);
    setDraft((d) => ({ ...d, ...p }));
  };
  const dirty = JSON.stringify(draft) !== JSON.stringify(profile);

  return (
    <div className="mx-auto max-w-3xl space-y-5 p-6">
      <h1 className="font-display text-2xl font-semibold">Personality</h1>
      <Card className="grid gap-4 sm:grid-cols-2">
        <Field label="Your name">
          <Input value={draft.user_name} maxLength={60} onChange={(e) => set({ user_name: e.target.value })} />
        </Field>
        <Field label="Companion name">
          <Input value={draft.companion_name} maxLength={40} onChange={(e) => set({ companion_name: e.target.value })} />
        </Field>
        <Field label="Personality">
          <Select
            value={draft.personality}
            onChange={(v) => set({ personality: v as Profile["personality"] })}
            options={PERSONALITIES.map((p) => ({ value: p.id, label: `${p.label} — ${p.blurb}` }))}
          />
        </Field>
        <Field label="Language">
          <Select
            value={draft.language}
            onChange={(v) => set({ language: v as Profile["language"] })}
            options={LANGUAGES.map((l) => ({ value: l.id, label: l.label }))}
          />
        </Field>
        <Field label="Reply length">
          <Select
            value={draft.response_length}
            onChange={(v) => set({ response_length: v as Profile["response_length"] })}
            options={[
              { value: "short", label: "Short — like a real chat (fastest)" },
              { value: "medium", label: "Medium" },
              { value: "long", label: "Long and detailed" },
            ]}
          />
        </Field>
      </Card>
      {draft.personality === "custom" && (
        <Card>
          <Field label="Custom personality">
            <TextArea rows={4} maxLength={2000} value={draft.custom_personality} onChange={(e) => set({ custom_personality: e.target.value })} />
          </Field>
        </Card>
      )}
      <Card className="grid gap-5 sm:grid-cols-3">
        <Slider label="Affection" value={draft.affection} onChange={(v) => set({ affection: v })} left="Reserved" right="Loving" />
        <Slider label="Humor" value={draft.humor} onChange={(v) => set({ humor: v })} left="Serious" right="Playful" />
        <Slider label="Formality" value={draft.formality} onChange={(v) => set({ formality: v })} left="Casual" right="Formal" />
      </Card>
      <p className="text-xs text-violet-300/60">
        Whatever the personality, the companion always stays honest that it is an AI and never tries to make you
        depend on it.
      </p>
      <div className="flex items-center gap-3">
        <Button
          disabled={!dirty || !draft.user_name.trim() || !draft.companion_name.trim()}
          onClick={async () => {
            await onSave(draft);
            setSaved(true);
          }}
        >
          Save changes
        </Button>
        {saved && <span className="text-sm text-emerald-300">Saved</span>}
      </div>
    </div>
  );
}
