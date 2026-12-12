import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { api } from "../../lib/api";
import type { Hardware } from "../../lib/types";
import { Button, Card, ErrorNote } from "../../components/ui";

export function DiagnosticsPage() {
  const [diag, setDiag] = useState<Record<string, unknown> | null>(null);
  const [hw, setHw] = useState<{ hardware: Hardware; recommended_model: string; reason: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setError(null);
    try {
      const [d, h] = await Promise.all([api.diagnostics(), api.hardware()]);
      setDiag(d);
      setHw(h);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  return (
    <div className="mx-auto max-w-4xl space-y-5 p-6">
      <div className="flex items-center justify-between">
        <h1 className="font-display text-2xl font-semibold">System diagnostics</h1>
        <Button variant="outline" onClick={() => void load()}>
          <RefreshCw size={16} /> Refresh
        </Button>
      </div>
      <ErrorNote>{error}</ErrorNote>
      {hw && (
        <Card className="grid gap-3 text-sm sm:grid-cols-2">
          <Row k="CPU" v={`${hw.hardware.cpu} (${hw.hardware.cpu_cores} cores / ${hw.hardware.cpu_threads} threads)`} />
          <Row k="RAM" v={`${hw.hardware.ram_gb} GB (${hw.hardware.ram_available_gb} GB free)`} />
          <Row k="GPU" v={hw.hardware.gpus.map((g) => `${g.name}${g.vram_gb ? ` ${g.vram_gb} GB` : ""}`).join(", ") || "none"} />
          <Row k="Free disk (data drive)" v={`${hw.hardware.disk_free_gb} GB`} />
          <Row k="Recommended model" v={`${hw.recommended_model} — ${hw.reason}`} />
        </Card>
      )}
      {diag && (
        <Card>
          <pre className="scroll-thin max-h-[55vh] overflow-auto text-xs text-violet-200/80">{JSON.stringify(diag, null, 2)}</pre>
        </Card>
      )}
    </div>
  );
}

function Row({ k, v }: { k: string; v: string }) {
  return (
    <div>
      <div className="text-xs text-violet-300/60">{k}</div>
      <div className="text-violet-50">{v}</div>
    </div>
  );
}
