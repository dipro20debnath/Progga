import { useCallback, useEffect, useState } from "react";
import { Check, Pencil, Plus, Trash2, X } from "lucide-react";
import { api } from "../../lib/api";
import type { Memory } from "../../lib/types";
import { Badge, Button, Card, ErrorNote, Input, Select } from "../../components/ui";

const CATEGORIES: { value: Memory["category"]; label: string }[] = [
  { value: "profile", label: "About me" },
  { value: "preference", label: "Preference" },
  { value: "fact", label: "Important fact" },
  { value: "project", label: "Project" },
  { value: "routine", label: "Routine" },
  { value: "other", label: "Other" },
];

export function MemoryPage({ companion }: { companion: string }) {
  const [items, setItems] = useState<Memory[]>([]);
  const [category, setCategory] = useState<Memory["category"]>("fact");
  const [content, setContent] = useState("");
  const [editing, setEditing] = useState<{ id: number; category: Memory["category"]; content: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setItems((await api.memories()).memories);
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const add = async () => {
    if (!content.trim()) return;
    await api.addMemory(category, content.trim());
    setContent("");
    void load();
  };

  const saveEdit = async () => {
    if (!editing) return;
    await api.updateMemory(editing.id, editing.category, editing.content);
    setEditing(null);
    void load();
  };

  const remove = async (id: number) => {
    await api.deleteMemory(id);
    void load();
  };

  return (
    <div className="mx-auto max-w-3xl space-y-5 p-6">
      <div>
        <h1 className="font-display text-2xl font-semibold">Memory</h1>
        <p className="mt-1 text-sm text-violet-300/70">
          Things {companion} remembers about you. Only what you save here is remembered — nothing is stored
          secretly. The most relevant memories are given to {companion} with each message.
        </p>
      </div>
      <ErrorNote>{error}</ErrorNote>
      <Card className="flex flex-col gap-2 sm:flex-row">
        <div className="sm:w-44">
          <Select ariaLabel="Category" value={category} onChange={(v) => setCategory(v as Memory["category"])} options={CATEGORIES} />
        </div>
        <Input
          value={content}
          maxLength={1000}
          placeholder="e.g. My exam is on 15 January / আমি চা খুব পছন্দ করি"
          onChange={(e) => setContent(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && void add()}
        />
        <Button onClick={() => void add()} disabled={!content.trim()}>
          <Plus size={16} /> Save
        </Button>
      </Card>

      <div className="space-y-2">
        {items.map((m) =>
          editing?.id === m.id ? (
            <Card key={m.id} className="flex flex-col gap-2 sm:flex-row">
              <div className="sm:w-44">
                <Select
                  ariaLabel="Category"
                  value={editing.category}
                  onChange={(v) => setEditing({ ...editing, category: v as Memory["category"] })}
                  options={CATEGORIES}
                />
              </div>
              <Input value={editing.content} onChange={(e) => setEditing({ ...editing, content: e.target.value })} />
              <Button aria-label="Save memory" onClick={() => void saveEdit()}>
                <Check size={16} />
              </Button>
              <Button aria-label="Cancel edit" variant="ghost" onClick={() => setEditing(null)}>
                <X size={16} />
              </Button>
            </Card>
          ) : (
            <Card key={m.id} className="flex items-center gap-3 py-3">
              <Badge>{CATEGORIES.find((c) => c.value === m.category)?.label ?? m.category}</Badge>
              <div className="flex-1 text-sm">{m.content}</div>
              <Button aria-label="Edit memory" variant="ghost" onClick={() => setEditing({ id: m.id, category: m.category, content: m.content })}>
                <Pencil size={15} />
              </Button>
              <Button aria-label="Delete memory" variant="ghost" onClick={() => void remove(m.id)}>
                <Trash2 size={15} />
              </Button>
            </Card>
          ),
        )}
        {!items.length && <div className="text-sm text-violet-300/50">No memories yet.</div>}
      </div>
    </div>
  );
}
