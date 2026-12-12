/**
 * Speech output pipeline.
 *
 * - SentenceSplitter turns a token stream into speakable sentences as soon as each one completes, so the
 *   companion starts talking while the model is still writing (low perceived latency).
 * - SpeechQueue fetches audio for each sentence (prefetching the next while the current one plays) and
 *   plays them in order through Web Audio. An AnalyserNode exposes the live loudness for lip sync.
 * - When the selected voice is "browser" (or the backend voice is not ready) it falls back to the
 *   Web Speech API, which is real OS/browser speech synthesis.
 */
import { api, ApiError } from "./api";

const BN = /[ঀ-৿]/;

export function detectLanguage(text: string): "bn" | "en" {
  const letters = [...text].filter((c) => /\p{L}/u.test(c));
  if (!letters.length) return "en";
  const bn = letters.filter((c) => BN.test(c)).length;
  return bn / letters.length >= 0.3 ? "bn" : "en";
}

/** Remove markdown, code and emoji so TTS reads naturally. */
export function cleanForSpeech(text: string): string {
  return text
    .replace(/```[\s\S]*?```/g, " ")
    .replace(/`([^`]*)`/g, "$1")
    .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
    .replace(/[*_#>~|]+/g, "")
    .replace(/\p{Extended_Pictographic}|️/gu, "")
    .replace(/\s+/g, " ")
    .trim();
}

/** Accumulates streamed text and emits complete sentences (English + Bangla "।" punctuation). */
export class SentenceSplitter {
  private buffer = "";
  private started = false;
  constructor(
    private minLength = 12,
    private firstClauseMin = 24,
  ) {}

  push(delta: string): string[] {
    this.buffer += delta;
    const out: string[] = [];
    const re = /[.!?।]+["')\]]?\s+|\n+/g;
    let last = 0;
    let m: RegExpExecArray | null;
    while ((m = re.exec(this.buffer)) !== null) {
      const end = m.index + m[0].length;
      const candidate = this.buffer.slice(last, end).trim();
      if (candidate.length >= this.minLength || m[0].includes("\n")) {
        if (candidate) out.push(candidate);
        last = end;
      }
    }
    this.buffer = this.buffer.slice(last);
    // Fast start: until the first chunk is out, a long opening clause may be cut at a comma so the voice
    // starts sooner. Later text is kept whole for natural rhythm.
    if (!this.started && !out.length) {
      const comma = /[,;:]\s/g;
      let cm: RegExpExecArray | null;
      while ((cm = comma.exec(this.buffer)) !== null) {
        if (cm.index >= this.firstClauseMin) {
          const end = cm.index + cm[0].length;
          out.push(this.buffer.slice(0, end).trim());
          this.buffer = this.buffer.slice(end);
          break;
        }
      }
    }
    if (out.length) this.started = true;
    return out;
  }

  flush(): string[] {
    const rest = this.buffer.trim();
    this.buffer = "";
    return rest ? [rest] : [];
  }
}

export interface VoicePrefs {
  voiceEn: string;
  voiceBn: string;
  speed?: number;
}

type Item = { text: string; audio: Promise<Blob | null> };

class Level {
  private analyser: AnalyserNode | null = null;
  private data = new Uint8Array(256);
  private fallbackUntil = 0;

  attach(a: AnalyserNode | null) {
    this.analyser = a;
  }
  /** Browser speech has no audio tap: animate a plausible mouth movement while it is speaking. */
  simulateUntil(t: number) {
    this.fallbackUntil = t;
  }
  get(): number {
    if (this.analyser) {
      this.analyser.getByteTimeDomainData(this.data);
      let sum = 0;
      for (const v of this.data) sum += (v - 128) ** 2;
      return Math.min(1, Math.sqrt(sum / this.data.length) / 40);
    }
    if (performance.now() < this.fallbackUntil) {
      return 0.35 + 0.35 * Math.abs(Math.sin(performance.now() / 90));
    }
    return 0;
  }
}

/** Global live loudness 0..1 used by the avatar for lip sync. */
export const speechLevel = new Level();

export class SpeechQueue {
  private queue: Item[] = [];
  private playing = false;
  private ctx: AudioContext | null = null;
  private source: AudioBufferSourceNode | null = null;
  private aborter = new AbortController();
  private fetchChain: Promise<void> = Promise.resolve();
  private speakingListeners = new Set<(on: boolean) => void>();
  public lastError: string | null = null;

  constructor(private prefs: () => VoicePrefs) {}

  onSpeakingChange(fn: (on: boolean) => void): () => void {
    this.speakingListeners.add(fn);
    return () => this.speakingListeners.delete(fn);
  }

  private emit(on: boolean) {
    for (const fn of this.speakingListeners) fn(on);
  }

  private voiceFor(text: string): string {
    const p = this.prefs();
    return detectLanguage(text) === "bn" ? p.voiceBn : p.voiceEn;
  }

  enqueue(raw: string) {
    const text = cleanForSpeech(raw);
    if (!text) return;
    const voice = this.voiceFor(text);
    const signal = this.aborter.signal;
    // Requests are chained: sentence n+1 is synthesised right after sentence n (while n plays), never in
    // parallel with it. On a CPU this gets the first sentence out fastest and keeps the order.
    const prev = this.fetchChain;
    const audio: Promise<Blob | null> =
      voice === "browser"
        ? Promise.resolve(null)
        : prev.then(() =>
            signal.aborted
              ? null
              : api.tts(text, voice === "auto" ? null : voice, signal).catch((e: unknown) => {
                  if (e instanceof ApiError) this.lastError = e.message;
                  return null; // fall back to browser speech for this sentence
                }),
          );
    this.fetchChain = audio.then(() => undefined);
    this.queue.push({ text, audio });
    if (!this.playing) void this.run();
  }

  stop() {
    this.aborter.abort();
    this.aborter = new AbortController();
    this.fetchChain = Promise.resolve();
    this.queue = [];
    try {
      this.source?.stop();
    } catch {
      /* already stopped */
    }
    this.source = null;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    speechLevel.simulateUntil(0);
    if (this.playing) {
      this.playing = false;
      this.emit(false);
    }
  }

  get isPlaying() {
    return this.playing;
  }

  private async run() {
    this.playing = true;
    this.emit(true);
    const token = this.aborter.signal;
    while (this.queue.length && !token.aborted) {
      const item = this.queue.shift()!;
      const blob = await item.audio;
      if (token.aborted) break;
      if (blob) await this.playBlob(blob, token);
      else await this.speakBrowser(item.text, token);
    }
    if (!token.aborted) {
      this.playing = false;
      this.emit(false);
    }
  }

  private ensureCtx(): AudioContext {
    if (!this.ctx) this.ctx = new AudioContext();
    if (this.ctx.state === "suspended") void this.ctx.resume();
    return this.ctx;
  }

  private async playBlob(blob: Blob, token: AbortSignal) {
    const ctx = this.ensureCtx();
    const buffer = await ctx.decodeAudioData(await blob.arrayBuffer());
    if (token.aborted) return;
    const src = ctx.createBufferSource();
    src.buffer = buffer;
    src.playbackRate.value = this.prefs().speed ?? 1;
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 512;
    src.connect(analyser);
    analyser.connect(ctx.destination);
    speechLevel.attach(analyser);
    this.source = src;
    await new Promise<void>((resolve) => {
      src.onended = () => resolve();
      token.addEventListener("abort", () => resolve(), { once: true });
      src.start();
    });
    speechLevel.attach(null);
    this.source = null;
  }

  private speakBrowser(text: string, token: AbortSignal): Promise<void> {
    if (!("speechSynthesis" in window)) return Promise.resolve();
    return new Promise((resolve) => {
      const u = new SpeechSynthesisUtterance(text);
      const lang = detectLanguage(text);
      u.lang = lang === "bn" ? "bn-BD" : "en-US";
      const voices = window.speechSynthesis.getVoices().filter((v) => v.lang.startsWith(lang));
      const female = voices.find((v) => /female|nabanita|tanishaa|aria|jenny|zira|ava|emma|samantha/i.test(v.name));
      if (female ?? voices[0]) u.voice = (female ?? voices[0])!;
      u.rate = this.prefs().speed ?? 1;
      u.pitch = 1.05;
      const done = () => {
        speechLevel.simulateUntil(0);
        resolve();
      };
      u.onstart = () => speechLevel.simulateUntil(performance.now() + 60_000);
      u.onend = done;
      u.onerror = done;
      token.addEventListener("abort", done, { once: true });
      window.speechSynthesis.speak(u);
    });
  }
}
