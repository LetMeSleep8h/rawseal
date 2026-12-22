# Contributing to rawseal

Thank you for your interest in contributing to `rawseal`.

## Pick a first task

Start with one of the [good first issues nobody has opened a pull request for yet](https://github.com/javadzareei/rawseal/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22%20-linked%3Apr). Before opening a PR, check whether the issue already has a PR linked and comment to say what you plan to take on. A focused docs correction or a synthetic regression test is welcome. No real datasets, accounts, or API keys are needed.

## Development setup

`rawseal` targets Python 3.11+ on POSIX systems (Linux and macOS).

```bash
python -m pip install -e ".[dev]"
```

Run linting and the full test suite before opening a pull request:

```bash
ruff check .
python -m pytest -q
```

## Coding standards

- **English only**: all code, docstrings, comments, tests, documentation, and commit messages must be in English.
- **Minimal dependencies**: `zstandard` is the only runtime dependency; keep everything else in the Python standard library.
- **Type hints and docstrings**: every public function, method, and class should carry Python 3.11+ type annotations and a concise docstring.
- **Durability first**: filesystem mutations that affect archive invariants must preserve crash safety (`fsync`, atomic `os.replace`, and directory `fsync`).
- **Offline tests**: tests must not depend on network access or external services. Use `FakeClock` and `tmp_path` for deterministic, fast tests.
- **No private or provider-specific material**: keep all examples and fixtures completely synthetic.

## Pull requests

1. Keep changes focused and well-scoped.
2. Add unit and regression tests for every bug fix or new feature.
3. Update `README.md` or `docs/DESIGN.md` when behavior, CLI flags, or file formats change.
4. Ensure `ruff check .`, `python -m pytest -q`, and the README quickstart all pass cleanly.

## Changelog line

Please do not edit `CHANGELOG.md` in a pull request. Instead, fill in the
"Changelog line" section of the pull request description with one sentence
for users, or `none` for tests, CI and docs-only changes. The maintainer adds
these lines to `CHANGELOG.md` at release time, so pull requests merged on the
same day never conflict there.

## Recognition

Every merged pull request is credited in [CONTRIBUTORS.md](CONTRIBUTORS.md) and
in the release notes, and issue reports, reviews and discussion count as
contributions too. [GOVERNANCE.md](GOVERNANCE.md#recognition) has the details.

## Code of Conduct

Everyone who takes part in this project is expected to follow the [Code of Conduct](CODE_OF_CONDUCT.md).
