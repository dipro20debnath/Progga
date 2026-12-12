import type { Profile } from "../../lib/types";
import { ModelPicker } from "./ModelPicker";

export function ModelsPage({ profile, onChange }: { profile: Profile; onChange: (p: Partial<Profile>) => void }) {
  return (
    <div className="mx-auto max-w-5xl space-y-5 p-6">
      <div>
        <h1 className="font-display text-2xl font-semibold">AI models</h1>
        <p className="mt-1 text-sm text-violet-300/70">
          The brain runs locally through Ollama. Every model listed here was reviewed for license. Downloads only
          start after you confirm.
        </p>
      </div>
      <ModelPicker selected={profile.model} onSelect={(id) => id !== profile.model && onChange({ model: id })} />
    </div>
  );
}
