import { useEffect, useRef, useState } from "react";
import { speechLevel } from "../../lib/speech";
import type { AvatarMood } from "../../lib/types";

/**
 * Lightweight 2D companion used when no VRM avatar is imported or WebGL is unavailable.
 * Eyes blink, the mouth follows real speech loudness, and the aura reacts to listening / thinking.
 */
export function AuraAvatar({ mood, name }: { mood: AvatarMood; name: string }) {
  const mouthRef = useRef<SVGPathElement>(null);
  const [blink, setBlink] = useState(false);

  useEffect(() => {
    let raf = 0;
    const tick = () => {
      const level = speechLevel.get();
      const open = 2 + level * 14;
      mouthRef.current?.setAttribute("d", `M84 128 Q100 ${128 + open} 116 128 Q100 ${131 + open * 0.3} 84 128`);
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);

  useEffect(() => {
    let t: ReturnType<typeof setTimeout>;
    const loop = () => {
      t = setTimeout(() => {
        setBlink(true);
        setTimeout(() => setBlink(false), 140);
        loop();
      }, 2500 + Math.random() * 3000);
    };
    loop();
    return () => clearTimeout(t);
  }, []);

  const ring =
    mood === "listening"
      ? "from-sky-400/50 to-fuchsia-500/50"
      : mood === "thinking"
        ? "from-amber-300/40 to-violet-500/50"
        : mood === "speaking"
          ? "from-fuchsia-400/60 to-violet-500/60"
          : "from-violet-500/35 to-fuchsia-500/35";

  const eyeY = mood === "thinking" ? 88 : 92;

  return (
    <div className="relative flex h-full w-full flex-col items-center justify-center" aria-label={`${name} avatar, ${mood}`}>
      <div className={`absolute h-72 w-72 rounded-full bg-gradient-to-br ${ring} blur-3xl animate-breathe`} />
      <div className="relative animate-float">
        <svg viewBox="0 0 200 200" className="h-64 w-64 drop-shadow-[0_0_40px_rgba(192,132,252,0.45)]">
          <defs>
            <radialGradient id="face" cx="38%" cy="32%" r="80%">
              <stop offset="0" stopColor="#fdf4ff" />
              <stop offset="0.35" stopColor="#e9d5ff" />
              <stop offset="0.75" stopColor="#a855f7" />
              <stop offset="1" stopColor="#4c1d95" />
            </radialGradient>
            <radialGradient id="blush" cx="50%" cy="50%" r="50%">
              <stop offset="0" stopColor="#f472b6" stopOpacity="0.55" />
              <stop offset="1" stopColor="#f472b6" stopOpacity="0" />
            </radialGradient>
          </defs>
          <circle cx="100" cy="100" r="86" fill="url(#face)" />
          <g className="origin-center animate-spin-slow" opacity="0.35">
            <circle cx="100" cy="100" r="94" fill="none" stroke="#f0abfc" strokeWidth="1" strokeDasharray="2 10" />
          </g>
          <ellipse cx="62" cy="116" rx="16" ry="9" fill="url(#blush)" />
          <ellipse cx="138" cy="116" rx="16" ry="9" fill="url(#blush)" />
          {blink ? (
            <>
              <path d={`M64 ${eyeY} q12 4 24 0`} stroke="#2e1065" strokeWidth="4" strokeLinecap="round" fill="none" />
              <path d={`M112 ${eyeY} q12 4 24 0`} stroke="#2e1065" strokeWidth="4" strokeLinecap="round" fill="none" />
            </>
          ) : (
            <>
              <ellipse cx="76" cy={eyeY} rx="9" ry="12" fill="#2e1065" />
              <ellipse cx="124" cy={eyeY} rx="9" ry="12" fill="#2e1065" />
              <circle cx="79" cy={eyeY - 4} r="3.2" fill="#fff" />
              <circle cx="127" cy={eyeY - 4} r="3.2" fill="#fff" />
            </>
          )}
          <path ref={mouthRef} d="M84 128 Q100 130 116 128" stroke="#831843" strokeWidth="3.5" fill="#be185d" strokeLinejoin="round" />
        </svg>
      </div>
      <div className="relative mt-6 text-center">
        <div className="font-display text-2xl font-semibold tracking-wide text-violet-50">{name}</div>
        <div className="mt-1 text-xs uppercase tracking-[0.25em] text-violet-300/70">
          {mood === "idle" ? "here for you" : mood}
        </div>
      </div>
    </div>
  );
}
