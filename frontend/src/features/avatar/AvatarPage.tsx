import { useCallback, useEffect, useState } from "react";
import { Check, Trash2, Upload } from "lucide-react";
import { api } from "../../lib/api";
import type { Profile } from "../../lib/types";
import { Button, Card, ErrorNote } from "../../components/ui";
import { Avatar } from "./Avatar";

export function AvatarPage({ profile, onChange }: { profile: Profile; onChange: (p: Partial<Profile>) => void }) {
  const [items, setItems] = useState<{ name: string; size_mb: number }[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  const load = useCallback(async () => {
    try {
      setItems((await api.avatars()).avatars);
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const upload = async (file: File | undefined) => {
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const r = await api.uploadAvatar(file);
      await load();
      onChange({ avatar: r.name });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setUploading(false);
    }
  };

  const remove = async (name: string) => {
    if (!window.confirm(`Delete ${name} from your data folder?`)) return;
    await api.deleteAvatar(name);
    if (profile.avatar === name) onChange({ avatar: null });
    void load();
  };

  return (
    <div className="grid h-full min-h-0 gap-6 p-6 lg:grid-cols-[1fr_420px]">
      <div className="space-y-5 overflow-y-auto">
        <div>
          <h1 className="font-display text-2xl font-semibold">Avatar</h1>
          <p className="mt-1 text-sm text-violet-300/70">
            Import any 3D <b>VRM</b> character you have the right to use — make your own for free in VRoid Studio,
            or download a CC0 model (see docs/AVATARS.md). PROGGA does not bundle any character.
          </p>
        </div>
        <ErrorNote>{error}</ErrorNote>
        <Card className="space-y-3">
          <label className="inline-flex">
            <input type="file" accept=".vrm" className="hidden" onChange={(e) => void upload(e.target.files?.[0])} />
            <span className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-gradient-to-r from-violet-500 to-fuchsia-500 px-4 py-2 text-sm font-medium text-white">
              <Upload size={16} /> {uploading ? "Importing…" : "Import .vrm file"}
            </span>
          </label>
          <p className="text-xs text-violet-300/60">Max 80 MB. The file is copied into your private data folder.</p>
        </Card>
        <div className="space-y-2">
          <AvatarRow name="2D companion (built in)" selected={!profile.avatar} onSelect={() => onChange({ avatar: null })} />
          {items.map((a) => (
            <AvatarRow
              key={a.name}
              name={`${a.name} · ${a.size_mb} MB`}
              selected={profile.avatar === a.name}
              onSelect={() => onChange({ avatar: a.name })}
              onDelete={() => void remove(a.name)}
            />
          ))}
        </div>
      </div>
      <Card className="relative min-h-[420px] overflow-hidden p-0">
        <Avatar avatar={profile.avatar} mood="idle" name={profile.companion_name} />
      </Card>
    </div>
  );
}

function AvatarRow({ name, selected, onSelect, onDelete }: { name: string; selected: boolean; onSelect: () => void; onDelete?: () => void }) {
  return (
    <Card className={`flex items-center gap-3 py-3 ${selected ? "ring-2 ring-fuchsia-400/60" : ""}`}>
      <div className="flex-1 text-sm">{name}</div>
      <Button variant={selected ? "primary" : "outline"} onClick={onSelect}>
        {selected ? <><Check size={16} /> In use</> : "Use"}
      </Button>
      {onDelete && (
        <Button variant="ghost" aria-label={`Delete ${name}`} onClick={onDelete}>
          <Trash2 size={15} />
        </Button>
      )}
    </Card>
  );
}
