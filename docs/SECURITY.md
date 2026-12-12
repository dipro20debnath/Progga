# Security

## Reporting

Please report vulnerabilities privately via GitHub Security Advisories ("Report a vulnerability"), not public issues.

## Threat model (v0.1)

| Threat | Mitigation |
|---|---|
| Other devices on the network | Server binds to `127.0.0.1` only. |
| Malicious website in the user's browser calling the local API (CSRF) | Origin allow-list; mutations must use JSON / audio / octet-stream bodies (never CORS "simple" types), forcing a preflight that foreign origins fail. |
| DNS rebinding | `Host` header must be `127.0.0.1` or `localhost`. |
| Path traversal via avatar names | Filenames sanitised; served files must equal the sanitised name inside the avatars dir. |
| Tampered voice-model downloads | Fetched from a pinned Hugging Face commit and checked against a SHA-256 hash pinned in PROGGA's code; size is capped; a mismatch deletes the file. |
| Tampered LLM downloads | Ollama verifies each layer's SHA-256 digest. Only models from the reviewed registry can be pulled from the UI. |
| Private data in Git | `.gitignore` excludes data dirs, databases, models, audio, `.env`. |
| Data leaving the PC | No telemetry. Network only for user-confirmed downloads and opt-in online voices (clearly labelled). |
| Prompt injection → actions | v0.1 has no tools/plugins; model output is never executed. Plugins (M7) will require explicit permission scopes and confirmation for destructive actions. |

## Before adding desktop automation (M7)

A dedicated threat model is required first (scopes, confirmation UX, sandboxing, audit log).
