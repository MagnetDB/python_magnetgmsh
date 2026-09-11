# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Minimal pytest test suite covering pure-logic modules.
- GitHub Actions CI workflow running the test suite.
- GitHub Actions workflow building the Sphinx documentation and deploying it
  to GitHub Pages.
- `[tool.ruff]` configuration in `pyproject.toml`.

### Changed

- Renamed `MSite` to `Assembly` throughout the codebase.
- Fixed ruff lint errors across the codebase.

[Unreleased]: https://github.com/Trophime/python_magnetgmsh/compare/main...msite_to_assembly
