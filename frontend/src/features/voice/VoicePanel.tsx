import { useCallback, useEffect, useRef, useState } from "react";
import { Download, Play, Square } from "lucide-react";
import { api, formatBytes, type Progress } from "../../lib/api";
import { SpeechQueue } from "../../lib/speech";
import type { Profile, VoiceCatalog } from "../../lib/types";
import { Badge, Button, Card, ErrorNote, Field, ProgressBar, Select, Toggle } from "../../components/ui";

const SAMPLE = {
  en: "Hey, I'm so happy you're here. How was your day?",
  bn: "হাই! তোমাকে দেখে খুব ভালো লাগছে। আজকে তোমার দিনটা কেমন গেল?",
};

export function VoicePanel({ profile, onChange }: { profile: Profile; onChange: (p: Partial<Profile>) => void }) {
  const [catalog, setCatalog] = useState<VoiceCatalog | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirmKokoro, setConfirmKokoro] = useState(false);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [previewing, setPreviewing] = useState<string | null>(null);
  const prefsRef = useRef({ voiceEn: profile.voice_en, voiceBn: profile.voice_bn });
  prefsRef.current = { voiceEn: profile.voice_en, voiceBn: profile.voice_bn };
  const queueRef = useRef<SpeechQueue | null>(null);

  const load = useCallback(async () => {
    try {
      setCatalog(await api.voiceCatalog());
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load, profile.online_voice_allowed]);

  useEffect(() => () => queueRef.current?.stop(), []);

  const preview = (lang: "en" | "bn") => {
    queueRef.current?.stop();
    const q = new SpeechQueue(() => prefsRef.current);
    queueRef.current = q;
    q.onSpeakingChange((on) => {
      setPreviewing(on ? lang : null);
      if (!on && q.lastError) setError(`Voice fell back to browser speech: ${q.lastError}`);
    });
    setError(null);
    q.enqueue(SAMPLE[lang]);
  };

  const installKokoro = async () => {
    setConfirmKokoro(false);
    setError(null);
    try {
      let failed: string | null = null;
      await api.installKokoro((ev) => {
        if (ev.type === "error") failed = ev.message ?? "Download failed";
        setProgress(ev);
      });
      if (failed) throw new Error(failed);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setProgress(null);
      void load();
    }
  };

  if (!catalog) return error ? <ErrorNote>{error}</ErrorNote> : <div className="text-sm text-violet-300/70">Loading voices…</div>;

  const kokoro = catalog.engines.find((e) => e.id === "kokoro")!;
  const edge = catalog.engines.find((e) => e.id === "edge")!;

  const optionsFor = (lang: "en" | "bn") => [
    { value: "auto", label: `Automatic (best available: ${catalog.best[lang]})` },
    ...[kokoro, edge].flatMap((eng) =>
      eng.voices
        .filter((v) => v.language === lang)
        .map((v) => ({
          value: v.id,
          label: `${v.label}${v.online ? " · online" : " · offline"}${eng.ready ? "" : " (not installed)"}`,
          disabled: !eng.ready,
        })),
    ),
    { value: "browser", label: "System / browser voice" },
  ];

  return (
    <div className="space-y-4">
      <ErrorNote>{error}</ErrorNote>
      <Card className="space-y-3">
        <div className="flex items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 font-medium">
              Kokoro offline voice <Badge tone={kokoro.ready ? "green" : "amber"}>{kokoro.ready ? "Installed" : "Not installed"}</Badge>
            </div>
            <p className="mt-1 text-xs text-violet-300/70">
              Natural, fast English female voices that run fully on your PC (Kokoro-82M, Apache-2.0). Includes an
              experimental offline Bangla voice.
            </p>
            {!kokoro.ready && kokoro.reason && <p className="mt-1 text-xs text-amber-200/80">{kokoro.reason}</p>}
          </div>
          {!kokoro.ready && kokoro.package && !progress && (
            <Button variant="outline" onClick={() => setConfirmKokoro(true)}>
              <Download size={16} /> Install
            </Button>
          )}
        </div>
        {confirmKokoro && (
          <div className="space-y-2 rounded-xl bg-white/5 p-3 text-xs text-violet-200">
            Download about 115 MB from Hugging Face (Kokoro-82M v1.0, 8-bit ONNX)? Each file's SHA-256 is checked
            against a hash pinned in PROGGA's code. License: Apache-2.0 (voices file: MIT).
            <div className="flex gap-2">
              <Button onClick={() => void installKokoro()}>Yes, download</Button>
              <Button variant="ghost" onClick={() => setConfirmKokoro(false)}>
                Cancel
              </Button>
            </div>
          </div>
        )}
        {progress && progress.type === "progress" && (
          <ProgressBar
            value={progress.total ? (progress.completed ?? 0) / progress.total : null}
            label={`${progress.file}: ${progress.status} ${progress.total ? `${formatBytes(progress.completed)} / ${formatBytes(progress.total)}` : ""}`}
          />
        )}
      </Card>

      <Card className="space-y-3">
        <Toggle
          checked={profile.online_voice_allowed}
          onChange={(v) => onChange({ online_voice_allowed: v })}
          label="Allow online neural voices"
          description={
            <>
              Most natural Bangla voices (e.g. Nabanita). When on, the text being spoken is sent to Microsoft's
              Edge read-aloud service over the Internet. Off by default.{" "}
              {edge.reason && profile.online_voice_allowed && <span className="text-amber-200/80">{edge.reason}</span>}
            </>
          }
        />
      </Card>

      <div className="grid gap-4 md:grid-cols-2">
        {(["en", "bn"] as const).map((lang) => (
          <Card key={lang} className="space-y-3">
            <Field label={lang === "en" ? "English voice" : "Bangla voice (বাংলা)"}>
              <Select
                ariaLabel={lang === "en" ? "English voice" : "Bangla voice"}
                value={lang === "en" ? profile.voice_en : profile.voice_bn}
                onChange={(v) => onChange(lang === "en" ? { voice_en: v } : { voice_bn: v })}
                options={optionsFor(lang)}
              />
            </Field>
            <Button variant="outline" onClick={() => (previewing === lang ? queueRef.current?.stop() : preview(lang))}>
              {previewing === lang ? <><Square size={14} /> Stop</> : <><Play size={14} /> Preview</>}
            </Button>
          </Card>
        ))}
      </div>
      <Toggle
        checked={profile.voice_enabled}
        onChange={(v) => onChange({ voice_enabled: v })}
        label="Speak replies aloud"
        description="You can also mute any time from the chat screen."
      />
    </div>
  );
}
