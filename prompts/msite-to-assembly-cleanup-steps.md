# Post-migration cleanup: un-nest the `python_magnetgeo` submodule

Checklist for once the `msite_to_assembly` migration lands (both repos'
`msite_to_assembly` branches merged to main). Today, `python_magnetgeo` is
nested inside this repo as a git submodule pinned to its own
`msite_to_assembly` branch (see `.gitmodules`) — an intentional, temporary
cross-repo coupling for the duration of the migration (see
`prompts/testsuite-python-isolation-plan.md` for the shadowing bug this
nesting currently causes with `python -m`, worked around via the `-P` flag).

## Steps

1. In `python_magnetgeo`: merge `msite_to_assembly` into main, cut a release
   (version bump + tag, publish). Check `python_magnetgeo/BREAKING_CHANGES.md`
   — it's substantial (~35KB as of 2026-09-11), so the Assembly rename may be
   a breaking change requiring a `2.x` bump under semver.
2. In `python_magnetgmsh`: merge this repo's own `msite_to_assembly` branch
   into main.
3. Deintegrate the submodule: `git submodule deinit -f python_magnetgeo`,
   `git rm python_magnetgeo`, remove leftover `.git/modules/python_magnetgeo`,
   drop the `[submodule "python_magnetgeo"]` block from `.gitmodules`, commit.
4. Switch the dependency from the local editable submodule path to the
   released package (`pip install python-magnetgeo>=<new-version>` in
   `pyproject.toml`), reinstall the env.
5. Check `check_magnetgeo_compatibility()` in `python_magnetgmsh/__init__.py`
   — if step 1 bumped to `2.x`, `MAX_MAGNETGEO_VERSION = "2.0.0"` (currently
   an exclusive upper bound) needs raising or the CLI will refuse to start.
6. Revert the `-P` flag workaround added to `testsuite.sh`, `testsuite2D.sh`,
   `testsuite-xao.sh` — once `python_magnetgeo` is no longer nested inside
   this repo, the shadowing disappears and plain `python -m` works again.
   Harmless to keep, but no longer necessary.
