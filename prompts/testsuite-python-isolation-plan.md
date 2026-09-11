# Plan: `-P` opt-in flag for testsuite scripts

## Goal

Add `-P` as an opt-in command-line flag to `testsuite.sh`, `testsuite2D.sh`,
and `testsuite-xao.sh` (mirroring the existing `--debug` flag pattern), so
users can choose to pass Python's `-P` isolation flag to the
`python -m python_magnetgmsh.*` invocations instead of it being forced on.

## Files affected

- `testsuite.sh` (edit)
- `testsuite2D.sh` (edit)
- `testsuite-xao.sh` (edit)
- `python_magnetgmsh/__init__.py` (edit) — short comment only

## Approach

1. Add `PYFLAGS=""` next to the existing `DEBUG=""` declaration in each
   script.
   → verify: variable present, unused-var warning disappears once the
   invocation lines are updated (step 4).

2. Add a new case arm in each script's argument-parsing `while`/`case` loop:
   ```
   -P)
       PYFLAGS="-P"
       shift
       ;;
   ```
   placed before the catch-all arm (`*)`) in `testsuite.sh`/`testsuite2D.sh`;
   grouped with `--debug)`/`-h|--help)` in `testsuite-xao.sh`, consistent
   with its existing option style (no positional catch-all there).
   → verify: `-P` is accepted without falling into "Unknown option"
   (`testsuite-xao.sh`) or being treated as `TestWD` (the other two).

3. Add a line to each script's `-h|--help` usage text documenting `-P`:
   `-P            Run python with -P (isolate cwd from sys.path; needed if
   python -m fails to find python_magnetgeo from the repo root)`.
   → verify: `bash <script>.sh -h` lists the new line.

4. Update every `python -m python_magnetgmsh...` invocation line to
   `python ${PYFLAGS} -m python_magnetgmsh...` (left unquoted so an empty
   `PYFLAGS` vanishes cleanly): 4 lines in `testsuite.sh`, 2 in
   `testsuite2D.sh`, 2 in `testsuite-xao.sh`.
   → verify: `grep -n 'python -m python_magnetgmsh' testsuite*.sh
   testsuite-xao.sh` returns zero matches (all converted).

5. In `python_magnetgmsh/__init__.py`, add a short comment above
   `check_magnetgeo_compatibility()` explaining the shadowing issue and
   pointing at `-P` / the testsuite scripts' flag.
   → verify: comment reads correctly in context, no logic changed.

## Assumptions

- Flag name is literally `-P` (matching Python's own flag) with no long-form
  alias, consistent with how `-h`/`--help` is the only other short flag
  currently present.
- `-P` takes no argument (boolean-style, like `--debug`).
- Since it's opt-in and off by default, the actual test run in CI/normal use
  is unaffected unless someone passes `-P`.

## Findings backing this plan

Diagnosed live in this environment (venv `magnetgmsh-env`, Python 3.13):

- `python -m python_magnetgmsh.cli ...` run from the `python_magnetgmsh`
  repo root raised `RuntimeError: python_magnetgeo doesn't appear to be
  installed (imported as an empty namespace package)`, even though
  `pip show python-magnetgeo` confirmed a correct editable install (version
  1.0.1, from the nested `python_magnetgeo` git submodule).
- Root cause: `python -m` prepends cwd (`''`) to `sys.path`. The repo root
  contains the `python_magnetgeo/` submodule checkout, which has no
  `__init__.py` at its own root (correct — the real package lives one level
  deeper, at `python_magnetgeo/python_magnetgeo/`). Python's `PathFinder`
  treats that bare directory as a PEP 420 namespace-package portion for the
  name `python_magnetgeo`. Since `PathFinder` is queried before pip's PEP
  660 editable-install meta-path finder in `sys.meta_path`, the namespace
  resolution wins first — `import python_magnetgeo` silently resolves to an
  empty namespace package rooted at the submodule checkout dir instead of
  the real installed package.
- `check_magnetgeo_compatibility()` in `python_magnetgmsh/__init__.py` is
  correctly detecting this broken import; it is not itself buggy, and
  loosening its check (e.g. to use `importlib.metadata.version()` instead
  of `__spec__.origin`) would only defer the failure to a more confusing
  `AttributeError` later when real `python_magnetgeo` classes are used.
- Confirmed workarounds, both verified from the same repo-root cwd:
  `python -P -m python_magnetgmsh.cli ...` (`-P` suppresses the
  cwd-prepend), and the installed console script `python_magnetgmsh --help`
  (doesn't add cwd to `sys.path` at all).
- This is a local-layout artifact of the nested submodule (see
  `.gitmodules`: `python_magnetgeo` pinned to branch `msite_to_assembly`,
  matching this repo's own branch — an intentional, temporary cross-repo
  migration coupling). The whole issue goes away once the submodule is
  un-nested after the migration lands; see this session's notes on
  post-migration cleanup steps for the follow-up checklist (merge both
  `msite_to_assembly` branches, deintegrate the submodule, switch to a
  released `python_magnetgeo` dependency, and revert the `-P` flag calls).
