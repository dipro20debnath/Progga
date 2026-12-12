import { useState } from "react";
import { Database, Download, ShieldCheck, Trash2 } from "lucide-react";
import { api } from "../../lib/api";
import { Button, Card, ErrorNote } from "../../components/ui";

export function PrivacyPage() {
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const run = async (fn: () => Promise<string>) => {
    setError(null);
    setMsg(null);
    try {
      setMsg(await fn());
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-5 p-6">
      <h1 className="font-display text-2xl font-semibold">Privacy &amp; data</h1>
      <Card className="space-y-2">
        <div className="flex items-center gap-2 font-medium">
          <ShieldCheck size={18} className="text-emerald-300" /> How PROGGA handles your data
        </div>
        <ul className="list-disc space-y-1 pl-5 text-sm text-violet-200/80">
          <li>Chats, memories and settings are stored in a local SQLite database in your data folder.</li>
          <li>The AI model runs on your computer through Ollama. Messages never leave your PC.</li>
          <li>The app server only listens on 127.0.0.1 and rejects requests from other websites.</li>
          <li>No telemetry or analytics. Network is only used for downloads you confirm, and for online voices if you enable them.</li>
        </ul>
      </Card>
      <ErrorNote>{error}</ErrorNote>
      {msg && <div className="text-sm text-emerald-300">{msg}</div>}
      <div className="grid gap-3 sm:grid-cols-3">
        <Card className="space-y-3">
          <div className="font-medium">Export everything</div>
          <p className="text-xs text-violet-300/70">Download your profile, memories and conversations as JSON.</p>
          <a
            href="/api/data/export"
            download
            className="inline-flex items-center gap-2 rounded-xl border border-white/12 px-4 py-2 text-sm font-medium text-violet-100 hover:bg-white/6"
          >
            <Download size={16} /> Export
          </a>
        </Card>
        <Card className="space-y-3">
          <div className="font-medium">Back up database</div>
          <p className="text-xs text-violet-300/70">Saves a full copy into the backups folder.</p>
          <Button variant="outline" onClick={() => void run(async () => `Backup saved to ${(await api.backup()).path}`)}>
            <Database size={16} /> Back up
          </Button>
        </Card>
        <Card className="space-y-3">
          <div className="font-medium">Forget all memories</div>
          <p className="text-xs text-violet-300/70">Deletes every saved memory. Conversations are kept.</p>
          <Button
            variant="danger"
            onClick={() =>
              window.confirm("Delete ALL memories permanently? This cannot be undone.") &&
              void run(async () => `Deleted ${(await api.deleteAllMemories()).deleted} memories.`)
            }
          >
            <Trash2 size={16} /> Delete
          </Button>
        </Card>
      </div>
    </div>
  );
}
