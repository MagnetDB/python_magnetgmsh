# Plan: Medit `.mesh` + marker-name `.txt` → named Gmsh `.msh`

## Goal

Add a reusable helper that loads a Medit `.mesh` file plus a marker→name
`.txt` file (format `C <int> = <name>` / `F <int> = <name>`) and produces a
Gmsh `.msh` file where physical groups carry the string names instead of
bare integers, exposed both as an importable function and a CLI script.

## Files affected

- `python_magnetgmsh/utils/medit.py` (create) — `parse_medit_markers()` and
  `apply_medit_physical_names()`.
- `python_magnetgmsh/medit2msh.py` (create) — CLI `main()`, mirroring
  `xao2msh.py`'s structure.
- `pyproject.toml` (edit) — add console script
  `python_medit2gmsh = "python_magnetgmsh.medit2msh:main"`.
- `tests/test_medit.py` (create) — pytest covering the parser and the
  physical-group naming against a tiny synthetic `.mesh`/`.txt` pair.

## Approach

1. `parse_medit_markers(filename: str) -> tuple[dict[int, str], dict[int, str]]`
   in `utils/medit.py`: split each line on `=`, tokenize the left side into
   `(code, marker)`. `C` → volume dict (`.mesh` suffix stripped via
   `removesuffix`), `F` → surface dict (name kept as-is). Blank lines
   skipped; unrecognized codes logged as a warning and skipped.
   → verify: unit test with the sample lines produces the expected
   `{1: "HL-37_H1", ...}` / `{1: "R1_BP", ...}` dicts.

2. `apply_medit_physical_names(volume_names, surface_names, debug=False) -> None`
   in `utils/medit.py`: iterate `gmsh.model.getEntities()`; for each
   `(dim, tag)`, `addPhysicalGroup(dim, [tag], tag)`, then `setPhysicalName`
   if a matching name exists (`volume_names` for dim 3, `surface_names` for
   dim 2), else log a warning and leave it unnamed.
   → verify: unit test on a synthetic mesh (one tet Ref=7, one triangle
   Ref=5) asserts the physical names come back correctly, and an unmapped
   Ref doesn't crash.

3. `medit2msh.py:main()`: argparse with positional `mesh_file`, positional
   `marker_file`, optional `-o/--output` (default: `.mesh`→`.msh`), plus
   `add_common_args`, `add_wd_arg`, `add_show_arg`. Body: `setup_logging` →
   `gmsh.initialize()` → set verbosity per `--debug`/`--verbose` →
   `gmsh.open(mesh_file)` → `parse_medit_markers` →
   `apply_medit_physical_names` → `gmsh.write(output)` →
   `gmsh.fltk.run()` if `--show` → `gmsh.finalize()`.
   → verify: manual run against a synthetic fixture, inspect
   `$PhysicalNames` in output.

4. Register console script in `pyproject.toml`.
   → verify: `python_medit2gmsh --help` resolves after install.

5. Run `pytest tests/test_medit.py` plus full suite.
   → verify: all pass.

## Assumptions

- `C` = volume markers (Tetrahedra `Ref`, dim 3), `F` = surface markers
  (Triangles `Ref`, dim 2).
- `.mesh` suffix stripped only from `C`-type names; `F`-type names used
  verbatim.
- Unmapped markers become unnamed (numeric-only) physical groups with a
  logged warning, not an error.
- Line format tolerates arbitrary whitespace around `=` and between
  code/marker; unrecognized letter codes are logged and skipped rather
  than raising.
- Physical tag number reuses the entity's elementary tag (the original
  Ref value) for traceability.
- Output defaults to same basename with `.msh` extension unless `-o` is
  given.

## Findings backing this plan

Verified live with the project's gmsh 4.15.0:

- `gmsh.open()` on a Medit `.mesh` file creates one discrete entity per
  `(dimension, Ref)` pair, using the Ref value directly as the elementary
  tag — no physical groups are created automatically.
- `gmsh.model.addPhysicalGroup(dim, [tag], tag)` +
  `gmsh.model.setPhysicalName(dim, tag, name)` works cleanly even when the
  same integer is reused across dimensions (e.g. `C 1` and `F 1`), and
  `gmsh.write(...)` to a `.msh` file correctly emits a `$PhysicalNames`
  section with the string names.
