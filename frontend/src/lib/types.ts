export type PersonalityId = "girlfriend" | "best_friend" | "assistant" | "professional" | "custom";
export type LanguageMode = "bn" | "en" | "auto";

export interface Profile {
  user_name: string;
  companion_name: string;
  personality: PersonalityId;
  custom_personality: string;
  language: LanguageMode;
  response_length: "short" | "medium" | "long";
  affection: number;
  humor: number;
  formality: number;
  model: string | null;
  voice_enabled: boolean;
  voice_en: string;
  voice_bn: string;
  online_voice_allowed: boolean;
  avatar: string | null;
}

export const DEFAULT_PROFILE: Profile = {
  user_name: "",
  companion_name: "Progga",
  personality: "girlfriend",
  custom_personality: "",
  language: "auto",
  response_length: "short",
  affection: 3,
  humor: 3,
  formality: 1,
  model: null,
  voice_enabled: true,
  voice_en: "auto",
  voice_bn: "auto",
  online_voice_allowed: false,
  avatar: null,
};

export interface Health {
  ok: boolean;
  version: string;
  onboarded: boolean;
  llm: { provider: string; ok: boolean; version: string | null; error: string | null };
}

export interface GPU { name: string; vram_gb: number | null; vendor: string }
export interface Hardware {
  os: string;
  cpu: string;
  cpu_cores: number;
  cpu_threads: number;
  ram_gb: number;
  ram_available_gb: number;
  disk_free_gb: number;
  gpus: GPU[];
  best_vram_gb: number;
}

export interface CatalogModel {
  id: string;
  label: string;
  profile: string;
  download_gb: number;
  min_ram_gb: number;
  license: string;
  license_url: string;
  languages_note: string;
  description: string;
  installed: boolean;
  recommended: boolean;
  compatibility: "ok" | "slow" | "too_big" | "no_disk";
}

export interface ModelsResponse {
  runtime: { provider: string; ok: boolean; version: string | null; error: string | null };
  catalog: CatalogModel[];
  installed: { name: string; size_bytes: number; parameter_size: string | null }[];
  recommended: string;
  reason: string;
  selected: string | null;
}

export interface Voice {
  id: string;
  label: string;
  language: "en" | "bn";
  gender: string;
  engine: string;
  online: boolean;
  experimental: boolean;
  note: string;
}

export interface VoiceEngine {
  id: "piper" | "kokoro" | "edge" | "browser";
  online: boolean | null;
  ready: boolean;
  package?: boolean;
  reason: string | null;
  note?: string;
  voices: Voice[];
}

export interface STTStatus {
  ready: boolean;
  package: boolean;
  files: boolean;
  model: string;
  reason: string | null;
}

export interface VoiceCatalog {
  engines: VoiceEngine[];
  best: { en: string; bn: string };
  stt: STTStatus;
}

export interface Conversation {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface Message {
  id?: number;
  role: "user" | "assistant";
  content: string;
  pending?: boolean;
  error?: boolean;
}

export interface Memory {
  id: number;
  category: "profile" | "preference" | "fact" | "project" | "routine" | "other";
  content: string;
  source: string;
  created_at: string;
  updated_at: string;
}

export type ChatEvent =
  | { type: "start"; conversation_id: number; model: string }
  | { type: "delta"; text: string }
  | { type: "done"; message_id: number | null; model: string }
  | { type: "error"; code: string; message: string };

export type AvatarMood = "idle" | "listening" | "thinking" | "speaking";
