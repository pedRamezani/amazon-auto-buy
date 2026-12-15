# Configuration

Priority: arguments > `AUTOBUY_*` environment variables > `.env` > `config.toml` > defaults.

To add a setting:

1. Add a typed, validated field to `Settings` in `config.py`.
2. Add it to `config.example.toml`.
3. Add an argument in `__main__.py` only if users change it per run. Pass it on only when given, or it overrides the other sources.
4. Update the README table if it is a main option.

Never commit or quote values from `config.toml`, `.env` or `screenshots/`. They hold the user's purchases, name and address. Use placeholders in templates and tests.
