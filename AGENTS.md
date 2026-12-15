# AGENTS.md

A Playwright bot that watches an Amazon.de deal and buys it once the price drops below a limit.

**This can spend real money.** Never run it without `--dry-run`: the local `config.toml` may be set to buy for real.

- Package manager: `uv`
- Lint, format and typecheck: `make check`
- Test: `make test`

Read what your task touches:

- [Purchase safety](docs/agents/purchase-safety.md): before changing checkout, limits or the watch loop
- [Architecture](docs/agents/architecture.md): modules and Amazon page quirks
- [Configuration](docs/agents/configuration.md): adding or changing a setting
- [Code and tests](docs/agents/code-and-tests.md): typing and testing conventions
