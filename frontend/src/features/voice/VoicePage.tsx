import { useCallback, useEffect, useState } from "react";
import { Download, Mic } from "lucide-react";
import { api } from "../../lib/api";
import type { Profile, STTStatus } from "../../lib/types";
import { Badge, Button, Card, ErrorNote, ProgressBar } from "../../components/ui";
import { VoicePanel } from "./VoicePanel";

export function VoicePage({ profile, onChange }: { profile: Profile; onChange: (p: Partial<Profile>) => void }) {
  const [stt, setStt] = useState<STTStatus | null>(null);
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setStt((await api.voiceCatalog()).stt);
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const install = async () => {
    setConfirm(false);
    setBusy(true);
    setError(null);
    try {
      await api.installStt();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
      void load();
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-5 p-6">
      <h1 className="font-display text-2xl font-semibold">Voice</h1>
      <VoicePanel profile={profile} onChange={onChange} />

      <Card className="space-y-3">
        <div className="flex items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 font-medium">
              <Mic size={16} /> Speech recognition (talk to {profile.companion_name})
              {stt && <Badge tone={stt.ready ? "green" : "amber"}>{stt.ready ? "Ready" : "Not installed"}</Badge>}
            </div>
            <p className="mt-1 text-xs text-violet-300/70">
              faster-whisper ({stt?.model ?? "small"}) with Silero voice-activity detection, fully offline. Understands
              Bangla and English.
            </p>
            {stt?.reason && <p className="mt-1 text-xs text-amber-200/80">{stt.reason}</p>}
          </div>
          {stt && !stt.ready && stt.package && !busy && (
            <Button variant="outline" onClick={() => setConfirm(true)}>
              <Download size={16} /> Install
            </Button>
          )}
        </div>
        {confirm && (
          <div className="space-y-2 rounded-xl bg-white/5 p-3 text-xs text-violet-200">
            Download the Whisper "{stt?.model}" model (~465 MB, MIT license) from Hugging Face (Systran/faster-whisper)?
            <div className="flex gap-2">
              <Button onClick={() => void install()}>Yes, download</Button>
              <Button variant="ghost" onClick={() => setConfirm(false)}>
                Cancel
              </Button>
            </div>
          </div>
        )}
        {busy && <ProgressBar value={null} label="Downloading speech model… this can take a few minutes." />}
        <ErrorNote>{error}</ErrorNote>
      </Card>
    </div>
  );
}
