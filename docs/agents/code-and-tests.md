# Code and tests

- mypy runs in strict mode on `src` and `tests`. Annotate everything, including tests and fixtures.
- Catch `PlaywrightError`, not `Exception`, so real bugs surface.
- Tests never open a browser or contact Amazon. Mock `Locator` with `create_autospec`.
- `conftest.py` runs each test in an empty directory without `AUTOBUY_*` variables. Keep it that way, so tests never load a real config.
- Test page text in German and English, with prices in both number formats.
