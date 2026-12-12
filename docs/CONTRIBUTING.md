# Contributing

Thanks for helping PROGGA! Please read [CLAUDE.md](../CLAUDE.md) first — the rules apply to humans and AI agents.

1. Fork, create a branch, keep changes focused.
2. Backend: `python -m pytest backend/tests -q` and `ruff check backend` must pass.
3. Frontend: `npm run typecheck`, `npm test`, `npm run build` must pass.
4. Add tests for new behaviour. Never mark a feature done in docs without tests.
5. New model, voice or asset? Add it to `THIRD_PARTY_NOTICES.md` with its license and source.
6. Update `CHANGELOG.md`.

Bangla speakers are especially welcome: test sentences, pronunciation reports and prompt improvements make the
biggest difference.

By contributing you agree to the [Code of Conduct](../CODE_OF_CONDUCT.md).
