import { useCallback, useEffect, useRef, useState } from "react";
import { Check, Cpu, Download, ExternalLink, RefreshCw, Trash2 } from "lucide-react";
import { api, formatBytes, type Progress } from "../../lib/api";
import type { CatalogModel, ModelsResponse } from "../../lib/types";
import { Badge, Button, Card, ErrorNote, ProgressBar } from "../../components/ui";

const compat: Record<CatalogModel["compatibility"], { label: string; tone: "green" | "amber" | "rose" }> = {
  ok: { label: "Runs smoothly", tone: "green" },
  slow: { label: "May be slow", tone: "amber" },
  too_big: { label: "Too big for this PC", tone: "rose" },
  no_disk: { label: "Not enough disk", tone: "rose" },
};

export function OllamaMissing({ error, onRetry }: { error: string | null; onRetry: () => void }) {
  return (
    <Card className="space-y-3 border-amber-400/20">
      <div className="font-medium text-amber-100">The local AI runtime (Ollama) is not running</div>
      <p className="text-sm text-violet-200/80">
        PROGGA runs its brain on your own computer with <b>Ollama</b> (free, open source, MIT). Install it once,
        then press Retry. Nothing is downloaded without your confirmation.
      </p>
      <ul className="list-disc space-y-1 pl-5 text-sm text-violet-200/80">
        <li>Windows: run <code className="text-fuchsia-200">winget install Ollama.Ollama</code> or download from ollama.com</li>
        <li>Linux: run <code className="text-fuchsia-200">curl -fsSL https://ollama.com/install.sh | sh</code></li>
      </ul>
      {error && <div className="text-xs text-violet-300/60">{error}</div>}
      <Button variant="outline" onClick={onRetry}>
        <RefreshCw size={16} /> Retry
      </Button>
    </Card>
  );
}

export function ModelPicker({
  selected,
  onSelect,
  compact = false,
}: {
  selected: string | null;
  onSelect: (id: string) => void;
  compact?: boolean;
}) {
  const [data, setData] = useState<ModelsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirming, setConfirming] = useState<CatalogModel | null>(null);
  const [pulling, setPulling] = useState<{ id: string; progress: Progress | null } | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      setData(await api.models());
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);

  useEffect(() => {
    void load();
    return () => abortRef.current?.abort();
  }, [load]);

  // Auto-select the recommended model if it is already installed and nothing is chosen.
  useEffect(() => {
    if (!data || selected) return;
    const rec = data.catalog.find((m) => m.recommended && m.installed) ?? data.catalog.find((m) => m.installed);
    if (rec) onSelect(rec.id);
  }, [data, selected, onSelect]);

  const pull = async (m: CatalogModel) => {
    setConfirming(null);
    setError(null);
    const ac = new AbortController();
    abortRef.current = ac;
    setPulling({ id: m.id, progress: null });
    try {
      let failed: string | null = null;
      await api.pullModel(
        m.id,
        (ev) => {
          if (ev.type === "error") failed = ev.message ?? "Download failed";
          else setPulling({ id: m.id, progress: ev });
        },
        ac.signal,
      );
      if (failed) throw new Error(failed);
      onSelect(m.id);
    } catch (e) {
      if ((e as Error).name !== "AbortError") setError((e as Error).message);
    } finally {
      setPulling(null);
      void load();
    }
  };

  const remove = async (m: CatalogModel) => {
    if (!window.confirm(`Delete ${m.id} from this computer? You can download it again later.`)) return;
    try {
      await api.deleteModel(m.id);
      await load();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  if (!data) return error ? <ErrorNote>{error}</ErrorNote> : <div className="text-sm text-violet-300/70">Checking your computer…</div>;
  if (!data.runtime.ok) return <OllamaMissing error={data.runtime.error} onRetry={load} />;

  const extraInstalled = data.installed.filter((i) => !data.catalog.some((c) => c.id === i.name));

  return (
    <div className="space-y-3">
      <div className="flex items-start gap-2 text-sm text-violet-200/80">
        <Cpu size={16} className="mt-0.5 shrink-0 text-fuchsia-300" />
        <span>
          Recommended: <b className="text-violet-50">{data.recommended}</b> — {data.reason}
        </span>
      </div>
      <ErrorNote>{error}</ErrorNote>
      <div className={`grid gap-3 ${compact ? "" : "md:grid-cols-2"}`}>
        {data.catalog.map((m) => {
          const isSel = selected === m.id;
          const c = compat[m.compatibility];
          const isPulling = pulling?.id === m.id;
          const p = isPulling ? pulling?.progress : null;
          const frac = p?.total ? (p.completed ?? 0) / p.total : null;
          return (
            <div
              key={m.id}
              className={`glass rounded-2xl p-4 transition ${isSel ? "ring-2 ring-fuchsia-400/70" : ""}`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="font-medium text-violet-50">{m.label}</div>
                  <div className="mt-0.5 text-xs text-violet-300/70">{m.description}</div>
                </div>
                <div className="flex shrink-0 flex-col items-end gap-1">
                  {m.recommended && <Badge>Recommended</Badge>}
                  <Badge tone={c.tone}>{c.label}</Badge>
                </div>
              </div>
              <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-violet-300/70">
                <span>Download {m.download_gb} GB</span>
                <span>RAM {m.min_ram_gb} GB+</span>
                <a href={m.license_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:text-violet-100">
                  {m.license} <ExternalLink size={11} />
                </a>
              </div>
              {isPulling && (
                <div className="mt-3">
                  <ProgressBar
                    value={frac}
                    label={`${p?.status ?? "starting"}${p?.total ? ` — ${formatBytes(p.completed)} / ${formatBytes(p.total)}` : ""}`}
                  />
                </div>
              )}
              {confirming?.id === m.id && (
                <div className="mt-3 space-y-2 rounded-xl bg-white/5 p-3 text-xs text-violet-200">
                  <div>
                    Download <b>{m.download_gb} GB</b> from the Ollama registry (ollama.com) to this computer? License:{" "}
                    {m.license}. Ollama verifies every file's SHA-256 digest.
                  </div>
                  <div className="flex gap-2">
                    <Button onClick={() => void pull(m)}>Yes, download</Button>
                    <Button variant="ghost" onClick={() => setConfirming(null)}>
                      Cancel
                    </Button>
                  </div>
                </div>
              )}
              <div className="mt-3 flex gap-2">
                {m.installed ? (
                  <>
                    <Button variant={isSel ? "primary" : "outline"} onClick={() => onSelect(m.id)}>
                      {isSel ? <><Check size={16} /> Selected</> : "Use this"}
                    </Button>
                    {!compact && (
                      <Button variant="ghost" aria-label={`Delete ${m.id}`} onClick={() => void remove(m)}>
                        <Trash2 size={16} />
                      </Button>
                    )}
                  </>
                ) : isPulling ? (
                  <Button variant="ghost" onClick={() => abortRef.current?.abort()}>
                    Cancel download
                  </Button>
                ) : (
                  <Button
                    variant="outline"
                    disabled={!!pulling || m.compatibility === "no_disk"}
                    onClick={() => setConfirming(m)}
                  >
                    <Download size={16} /> Download
                  </Button>
                )}
              </div>
            </div>
          );
        })}
      </div>
      {extraInstalled.length > 0 && (
        <Card className="space-y-2">
          <div className="text-sm font-medium">Other models already in Ollama</div>
          <p className="text-xs text-violet-300/70">
            Not reviewed by PROGGA: check the license and Bangla quality yourself.
          </p>
          <div className="flex flex-wrap gap-2">
            {extraInstalled.map((m) => (
              <Button key={m.name} variant={selected === m.name ? "primary" : "outline"} onClick={() => onSelect(m.name)}>
                {m.name} <span className="text-xs opacity-70">{formatBytes(m.size_bytes)}</span>
              </Button>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
