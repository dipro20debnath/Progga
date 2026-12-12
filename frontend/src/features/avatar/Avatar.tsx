import { lazy, Suspense, useCallback, useState } from "react";
import type { AvatarMood } from "../../lib/types";
import { AuraAvatar } from "./AuraAvatar";

// three.js is large: only load it when a VRM avatar is actually selected.
const VrmAvatar = lazy(() => import("./VrmAvatar").then((m) => ({ default: m.VrmAvatar })));

export function Avatar({ avatar, mood, name }: { avatar: string | null; mood: AvatarMood; name: string }) {
  const [failed, setFailed] = useState<string | null>(null);
  const onError = useCallback((msg: string) => setFailed(msg), []);

  if (!avatar || failed) {
    return (
      <div className="relative h-full w-full">
        <AuraAvatar mood={mood} name={name} />
        {failed && <div className="absolute bottom-3 left-0 right-0 text-center text-xs text-amber-200/80">{failed} Showing the 2D companion.</div>}
      </div>
    );
  }
  return (
    <Suspense fallback={<AuraAvatar mood={mood} name={name} />}>
      <div className="relative h-full w-full">
        <VrmAvatar url={`/api/avatars/file/${encodeURIComponent(avatar)}`} mood={mood} onError={onError} />
        <div className="pointer-events-none absolute bottom-4 left-0 right-0 text-center">
          <div className="font-display text-xl font-semibold text-violet-50 drop-shadow">{name}</div>
          <div className="text-[11px] uppercase tracking-[0.25em] text-violet-300/80">{mood === "idle" ? "here for you" : mood}</div>
        </div>
      </div>
    </Suspense>
  );
}
