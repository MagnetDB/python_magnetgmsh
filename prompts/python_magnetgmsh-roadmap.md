# python_magnetgmsh — Assessment & Roadmap to Level 3

Generated from `prompts/package-assessment-prompt.md`, cross-checked against the
live repository state on 2026-09-11 (branch `msite_to_assembly`).

## Updated assessment

The original `prompts/python_magnetgmsh-assessment.yaml` is mostly accurate but
had drifted in a few places:

- **Maintenance is more active than recorded**: commits exist from today
  (2026-09-11), February 2026, and November 2025 — not "3 months ago." The repo
  is currently mid-refactor on `msite_to_assembly` (renaming `MSite` →
  `Assembly`), with ~30 modified files uncommitted in the working tree.
- **Lint tooling has silently drifted**: `pyproject.toml` still declares
  `flake8` as the dev linter, but recent work uses `ruff` (commit
  `e9b370a fix ruff errors`, `.ruff_cache/` present) with no `[tool.ruff]`
  section committed anywhere. Declared tooling and actual practice disagree.
- **Confirmed as originally stated**: `tests/` is empty (0 files), no
  `.github/` directory (no CI at all), no local `docs/` build directory, no
  `CHANGELOG`, and `testsuite.sh` hardcodes `TestWD="/data/geometries"` with
  `set -euo pipefail` commented out.

```yaml
package: python_magnetgmsh
overall_readiness:
  score: 2   # unchanged — CI/test gap is still the binding constraint
  blocker: >
    No CI and no pytest suite; the only regression check is shell scripts
    hardcoded to an external dataset (/data/geometries) unavailable to
    contributors or CI runners.
maintenance:
  active: true
  last_commit_approx: "today"   # corrected from "3 months ago"
  bus_factor: solo-heavy (Christophe Trophime ~72% of commits)
readability:
  notes: >
    Declared tooling (flake8) no longer matches actual practice (ruff).
    No [tool.ruff] config committed despite active ruff usage.
```

## Roadmap to level 3 ("usable with caveats")

Level 3 in the scoring rubric requires *installable + functional, with gaps in
tests or docs* — it does not require a stable API or full CI maturity. The
current score (2) is held back specifically by the missing test suite and CI,
so the roadmap targets those first; documentation and API stability already
clear the level-3 bar.

**Assumption**: the branch is mid-refactor (`msite_to_assembly`). Phase 1
implementation should wait until the `Assembly` rename is committed/merged, so
tests and CI aren't written against a moving API surface.

### Phase 1 — close the CI/test gap (the stated blocker)

1. Add a `[tool.ruff]` section to `pyproject.toml` and drop the stale `flake8`
   dev dependency → verify: `ruff check .` runs clean against an explicit
   config instead of implicit defaults.
2. Write a minimal pytest suite for pure-logic modules that don't need Gmsh or
   `/data/geometries` — candidates: `rotate.py`, `argparse_utils.py`,
   `cfg.py`, `utils/files.py` → verify: `pytest` collects and passes ≥10
   tests; `coverage_estimate` moves from *none* to *low*.
3. Add a GitHub Actions workflow (`.github/workflows/ci.yml`) running ruff,
   mypy, pytest, and `pip install .` on a Python 3.13 matrix → verify:
   workflow goes green on a pushed branch/PR.

### Phase 2 — raise coverage without the external dataset

4. Check a small fixture geometry into `tests/fixtures/` (there's already a
   stray `box.xao` at the repo root that could be relocated there) and add
   tests exercising XAO parsing / mesh-group building against it → verify:
   `coverage_estimate` reaches *medium*.
5. Fix `testsuite.sh` / `testsuite-xao.sh` / `testsuite2D.sh`: uncomment
   `set -euo pipefail`, make the dataset path a required argument with a clear
   error instead of a silent default → verify: scripts fail loudly and
   immediately when `/data/geometries` is absent.

### Phase 3 — polish (pushes toward level 4, not required for level 3)

6. Wire the `docs` extra into CI to build the Sphinx docs and confirm/fix the
   ReadTheDocs link.
7. Add a `CHANGELOG.md` and cut a tagged release once the `Assembly` rename
   lands on `main`.
