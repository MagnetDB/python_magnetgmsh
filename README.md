# Python Magnet Gmsh

<!--
[![PyPI version](https://img.shields.io/pypi/v/python_magnetgmsh.svg)](https://pypi.python.org/pypi/python_magnetgmsh)
[![Build Status](https://img.shields.io/travis/MagnetDB/python_magnetgmsh.svg)](https://travis-ci.com/MagnetDB/python_magnetgmsh)
[![Documentation Status](https://github.com/MagnetDB/python_magnetgmsh/actions/workflows/docs.yml/badge.svg)](https://magnetdb.github.io/python_magnetgmsh/)
[![Updates](https://pyup.io/repos/github/MagnetDB/python_magnetgmsh/shield.svg)](https://pyup.io/repos/github/MagnetDB/python_magnetgmsh/)
-->

Python Magnet Gmsh provides tools to create CAD and mesh files using Gmsh for high-field magnet geometries.

- **Free software**: MIT license
- **Documentation**: https://magnetdb.github.io/python_magnetgmsh/

## Version 0.1.0 - Breaking Changes

**This release introduces breaking changes.** See [API Breaking Changes](#api-breaking-changes) section below.

## Features

- **Gmsh CAD/Mesh Generation** - Create CAD and mesh files from magnetgeo YAML configurations
- **XAO Format Support** - Convert Salome XAO files to Gmsh mesh format
- **2D Sector Meshes** - Generate specialized 2D meshes for Bitter sectors
- **Mesh Transformation** - Rotate meshes around arbitrary axes
- **Command-line Tools** - Easy-to-use CLI interface
- **Type Safety** - Full type annotations for better IDE support

## Requirements

- **Python**: 3.13 or higher
- **python_magnetgeo**: 1.0.0 or higher (< 2.0.0)
- **Gmsh**: 4.13.1 or higher
- **PyYAML**: 6.0 or higher
- **NumPy**: 1.24.0 or higher

## Installation

### Using pip

```bash
pip install python_magnetgmsh
```

### Development Installation

```bash
# Clone the repository
git clone https://github.com/MagnetDB/python_magnetgmsh.git
cd python_magnetgmsh

# Create virtual environment
python -m venv --system-site-packages magnetgmsh-env
source ./magnetgmsh-env/bin/activate  # On Windows: magnetgmsh-env\Scripts\activate

# Install in development mode
pip install -e .
```

### Using Latest Gmsh Development Version

```bash
pip install -i https://gmsh.info/python-packages-dev --force-reinstall --no-cache-dir gmsh
```

## Containers

Three container recipes are provided, all based on `python:3.13-slim-trixie` (Debian 13) and using [uv](https://docs.astral.sh/uv/) for installation:

| Recipe | Purpose |
|---|---|
| [docker/Dockerfile](docker/Dockerfile) | Docker image with `python_magnetgmsh` installed, OpenGL support |
| [singularity/singularity.def](singularity/singularity.def) | Singularity/Apptainer image with `python_magnetgmsh` installed |
| [.devcontainer/](.devcontainer/) | VS Code development container, OpenGL support |

The Docker and Singularity images install `python_magnetgmsh` from GitHub into a virtual env in `/opt/magnetgmsh` (on the `PATH`). `python_magnetgeo` is installed from the git source declared in `[tool.uv.sources]` in `pyproject.toml`. Both recipes take the same build arguments:

| Argument | Default |
|---|---|
| `PYTHON_VERSION` | `3.13` |
| `UV_VERSION` | `0.13.5` |
| `MAGNETGMSH_REPO` | `https://github.com/MagnetDB/python_magnetgmsh.git` |
| `MAGNETGMSH_BRANCH` | `msite_to_assembly` |

### Docker

```bash
# Build (the recipe copies no files, any build context works)
docker build -t magnetgmsh -f docker/Dockerfile docker
docker build --build-arg MAGNETGMSH_BRANCH=main -t magnetgmsh -f docker/Dockerfile docker

# Run on files in the current directory
docker run --rm -v $PWD:/data magnetgmsh python_magnetgmsh ...
```

To use the gmsh GUI (`--show`), forward the X11 display and choose how OpenGL is rendered:

```bash
X11="-e DISPLAY -e XAUTHORITY=/tmp/.xauth -v $XAUTHORITY:/tmp/.xauth:ro -v /tmp/.X11-unix:/tmp/.X11-unix"

# NVIDIA GPU (requires the NVIDIA container toolkit)
docker run --rm -it $X11 --gpus all magnetgmsh ...
# NVIDIA GPU on a hybrid laptop (display on the integrated GPU)
docker run --rm -it $X11 --gpus all \
    -e __NV_PRIME_RENDER_OFFLOAD=1 -e __GLX_VENDOR_LIBRARY_NAME=nvidia magnetgmsh ...
# Intel/AMD GPU
docker run --rm -it $X11 --device /dev/dri magnetgmsh ...
# No GPU (software rendering)
docker run --rm -it $X11 -e LIBGL_ALWAYS_SOFTWARE=1 magnetgmsh ...
```

Check which renderer is used with `glxinfo -B` (package `mesa-utils`).

### Singularity / Apptainer

```bash
sudo singularity build magnetgmsh.sif singularity/singularity.def
sudo singularity build --build-arg MAGNETGMSH_BRANCH=main magnetgmsh.sif singularity/singularity.def

singularity run  magnetgmsh.sif --help        # runs python_magnetgmsh
singularity exec magnetgmsh.sif python_xao2gmsh --help
singularity shell magnetgmsh.sif
singularity test magnetgmsh.sif
```

Singularity shares the host display, `/dev` (so `/dev/dri`) and environment by default. To use the gmsh GUI (`--show`):

```bash
# bind the X11 authorization cookie when it is outside $HOME and /tmp (e.g. /run/user/... on GNOME)
B="-B $XAUTHORITY"

# NVIDIA GPU: --nv binds the host NVIDIA driver libraries
singularity exec $B --nv magnetgmsh.sif python_magnetgmsh ...
# NVIDIA GPU on a hybrid laptop (display on the integrated GPU)
__GLX_VENDOR_LIBRARY_NAME=nvidia singularity exec $B --nv magnetgmsh.sif python_magnetgmsh ...
# NVIDIA GPU, libraries set up by nvidia-container-cli (NVIDIA Container Toolkit)
NVIDIA_DRIVER_CAPABILITIES=graphics,utility singularity exec $B --nv --nvccli magnetgmsh.sif python_magnetgmsh ...
# Intel/AMD GPU
singularity exec $B magnetgmsh.sif python_magnetgmsh ...
# No GPU (software rendering)
LIBGL_ALWAYS_SOFTWARE=1 singularity exec $B magnetgmsh.sif python_magnetgmsh ...
```

### VS Code Dev Container

Open the repository in VS Code and run **Dev Containers: Reopen in Container**. On creation, `python_magnetgmsh` and the `python_magnetgeo` submodule are installed in editable mode, with the `dev` and `docs` extras, in the uv virtual env `~/.venv` (active by default).

- The NVIDIA GPU is used when the NVIDIA container toolkit is installed (`hostRequirements.gpu: optional`), otherwise Mesa on `/dev/dri` (Intel/AMD).
- The X11 display is forwarded, so the gmsh GUI works from the container.
- `../python_magnetsetup/data` is mounted on `/data`: this directory must exist on the host.

To reinstall after changing dependencies:

```bash
uv pip install -e '.[dev,docs]' && uv pip install -e ./python_magnetgeo
```

### Things to Know

**All containers**

- The Docker and Singularity images install `python_magnetgmsh` from GitHub: they contain what is pushed on the selected branch, not your local changes.
- The `python_magnetgeo` submodule uses an ssh url (`git@github.com:...`). The recipes rewrite it to https during the build so it can be fetched anonymously.

**OpenGL**

- With Docker, always pass `--device /dev/dri` or `-e LIBGL_ALWAYS_SOFTWARE=1` when the display is forwarded. Otherwise Mesa tries the host GPU driver without access to the GPU and hangs instead of falling back to software rendering. The dev container always passes `/dev/dri`.
- On hybrid laptops (NVIDIA PRIME), the X server runs on the integrated GPU and selects Mesa:
  - Docker: `--gpus all` alone renders on the NVIDIA GPU through Mesa's Vulkan layer (zink). Set `__NV_PRIME_RENDER_OFFLOAD=1` and `__GLX_VENDOR_LIBRARY_NAME=nvidia` to use the NVIDIA OpenGL driver.
  - Singularity: `--nv` alone renders on the integrated GPU. Set `__GLX_VENDOR_LIBRARY_NAME=nvidia` to use the NVIDIA GPU.
  - Dev container: `__GLX_VENDOR_LIBRARY_NAME=nvidia` is set automatically when the NVIDIA driver is present, for processes started from a bash shell.

  On a desktop where the display is connected to the NVIDIA GPU, `--gpus all` (Docker) or `--nv` (Singularity) is enough.
- If `singularity exec --nv` warns `could not retrieve ld cache: ... /usr/sbin/ldconfig.real: no such file` and `Could not find any nv libraries on this host!`, the host `singularity.conf` points to an `ldconfig` that does not exist (e.g. SingularityCE package on Ubuntu 26.04). An administrator must set `ldconfig path = /usr/sbin/ldconfig` in `/etc/singularity/singularity.conf`, or switch to `--nvccli` (see below).
- `--nvccli` makes Singularity use `nvidia-container-cli` from the NVIDIA Container Toolkit, as Docker does with `--gpus all`, instead of its own library list (`nvliblist.conf`) and the host `ldconfig` cache:
  - It requires the NVIDIA Container Toolkit on the host and its path in `/etc/singularity/singularity.conf`, otherwise Singularity fails with `path to "nvidia-container-cli" not set in singularity.conf`. To also make `--nv` use it by default:

    ```
    nvidia-container-cli path = /usr/bin/nvidia-container-cli
    use nvidia-container-cli = yes
    ```
  - Only the libraries for the capabilities in `NVIDIA_DRIVER_CAPABILITIES` are added. OpenGL needs `graphics`: set `NVIDIA_DRIVER_CAPABILITIES=graphics,utility` on the command line, since `nvidia-container-cli` runs before the container environment is set up.
  - The container must be writable: Singularity adds a temporary writable overlay (`--writable-tmpfs`) for a read-only SIF image. Check the Singularity documentation for restrictions in setuid installations.
  - On hybrid laptops, `__GLX_VENDOR_LIBRARY_NAME=nvidia` is still needed.
  - Not tested yet with this image.
- Non-NVIDIA GPUs are supported through the Mesa drivers of the image (Mesa 25.0.7), not the host's driver:

  | GPU | Mesa driver |
  |---|---|
  | Intel | `i915`, `crocus`, `iris` |
  | AMD | `r300`, `r600`, `radeonsi` |
  | NVIDIA without the NVIDIA driver | `nouveau` |
  | Virtual machines | `virtio_gpu`, `vmwgfx` |
  | No GPU | `swrast` (llvmpipe) |

  GPUs more recent than this Mesa version may not be supported; use `LIBGL_ALWAYS_SOFTWARE=1` in that case.
- Without the NVIDIA container toolkit (Docker) or `--nv` (Singularity), an NVIDIA GPU can still be used through `/dev/dri` with the `nouveau` driver (slower), provided the host uses `nouveau` rather than the NVIDIA proprietary driver.
- EGL (`eglinfo`) does not work in the Docker containers. gmsh uses GLX for its GUI and image export, so it is not affected.

**Dev container**

- Linux hosts only: it needs `/dev/dri` and the X11 socket.
- The X11 authorization cookie (`$XAUTHORITY`) is mounted when the container is created. On GNOME its file name changes at each login: run **Dev Containers: Rebuild Container** after logging in again.
- Do not use `uv sync`: it replaces the editable `python_magnetgeo` submodule with its git source.
- From the repository root, the `python_magnetgeo/` submodule directory shadows the installed package. Run modules with `python -P -m python_magnetgmsh.cli ...` or use the installed commands.

## Quick Start

### Method 1: Using Command-Line Tools

After installation, you can use the convenient command-line tools:

```bash
# Generate mesh from YAML configuration
python_magnetgmsh test.yaml --wd /data/geometries --mesh --show

# Convert XAO to Gmsh mesh
python_xao2gmsh test-Axi.xao --geo test.yaml --wd /data/geometries mesh --group CoolingChannels
```

### Method 2: Using Python Module Interface

```bash
# Create mesh from magnetgeo YAML file (Axisymmetric)
python -m python_magnetgmsh.cli --wd /data/geometries test.yaml --thickslit --mesh --lc --show

# Create 2D mesh for Bitter sector
python -m python_magnetgmsh.m2d.Bitter2D --wd /data/geometries M9_Bi.yaml --mesh --lc 20 --show

# Convert Salome XAO to Gmsh mesh
python -m python_magnetgmsh.xao2msh --wd /data/geometries test-Axi.xao --geo test.yaml mesh --group CoolingChannels

# Rotate a mesh around X-axis
python -m python_magnetgmsh.rotate HL-31_H1.msh --wd /data/meshes --rotate 45
```

### CLI Options

**Main CLI (`python_magnetgmsh.cli`)**:
- `--wd`: Set working directory
- `--air`: Activate air generation with ratios `infty_Rratio infty_Zratio`
- `--thickslit`: Model thick cooling slits
- `--mesh`: Activate mesh generation
- `--algo2d`: Select 2D mesh algorithm (Delaunay, MeshAdapt, etc.)
- `--scaling`: Scale to meters (default unit is mm)
- `--lc`: Load mesh size from file
- `--show`: Display Gmsh GUI
- `--verbose`: Enable verbose output
- `--debug`: Enable debug mode

**XAO to Mesh Converter (`python_magnetgmsh.xao2msh`)**:
- `--geo`: YAML geometry configuration file
- `--wd`: Working directory
- `mesh`: Generate mesh from XAO
- `--group`: Specify physical group name

**Mesh Rotation (`python_magnetgmsh.rotate`)**:
- `--wd`: Working directory
- `--rotate`: Rotation angle in degrees (around X-axis)
- `--show`: Display result in Gmsh GUI

## Usage Examples

### Example 1: Basic Mesh Generation

```bash
# Generate CAD and mesh from YAML
python_magnetgmsh M9_Bitters.yaml --wd /data/geometries --mesh --show
```

### Example 2: Mesh with Air Domain

```bash
# Generate mesh with surrounding air domain
python_magnetgmsh test.yaml --wd /data/geometries --thickslit --air 10 6 --mesh
```

### Example 3: XAO Conversion

```bash
# Convert Salome XAO file to Gmsh mesh with physical groups
python_xao2gmsh M9_HLtest-Axi.xao --geo M9_HLtest.yaml --wd /data/cad mesh --group CoolingChannels
```

### Example 4: Mesh Transformation

```bash
# Rotate mesh 45 degrees around X-axis
python -m python_magnetgmsh.rotate HL-31_H1.msh --wd /data/meshes --rotate 45
# Output: HL-31_H1-rotate-45.0deg.msh
```

## Supported Geometry Types

The following geometry types from `python_magnetgeo` are supported:

| Type | Description |
|------|-------------|
| `Insert` | Complete magnet insert assembly |
| `Helix` | Helical coil geometry |
| `Bitter` | Single Bitter plate |
| `Bitters` | Multiple Bitter plates |
| `Supra` | Superconducting coil |
| `Supras` | Multiple superconducting coils |
| `Assembly` | Measurement site configuration |

## API Breaking Changes

### Version 0.1.0 Changes

This version introduces several breaking changes related to `python_magnetgeo` 1.0.0 dependency:

#### 1. Strict Dependency Version

**Breaking Change**: `python_magnetgeo` version must be >= 1.0.0 and < 2.0.0

```python
# The package now requires:
python-magnetgeo>=1.0.0,<2.0.0
```

**Impact**: Package will fail to import if `python_magnetgeo` is outside this range.

**Migration**:
```bash
pip install "python-magnetgeo>=1.0.0,<2.0.0"
```

#### 2. Python Version Requirement

**Breaking Change**: Minimum Python version increased to 3.9

**Migration**: Upgrade to Python 3.9 or higher

#### 3. Geometry Loading Function Return Types

**Breaking Change**: All geometry loading functions now return `GeometryLoadResult` objects

```python
# Old code (no longer works):
solid_names, channels, isolants = Bitter_Gmsh(...)

# New code:
result = Bitter_Gmsh(...)
solid_names = result.solid_names
channels = result.channels
isolants = result.isolants
```

**Affected Functions**:
- `Bitter_Gmsh()`
- `Supra_Gmsh()`
- `Helix_Gmsh()`
- `Insert_Gmsh()`
- `Bitters_Gmsh()`
- `Supras_Gmsh()`
- `Magnet_Gmsh()`
- `Assembly_Gmsh()`

#### 4. Error Handling Required

**Breaking Change**: `ValidationError` from `python_magnetgeo` must be handled

```python
from python_magnetgeo.validation import ValidationError

try:
    result = Insert_Gmsh(mname, cad, gname, is2D, verbose)
except ValidationError as e:
    print(f"Validation error: {e}")
    # Handle error appropriately
```

#### 5. Unsupported Geometry Types

**Breaking Change**: Unsupported geometry types now raise `ValueError`

```python
# Will raise ValueError if geometry type not in:
# Bitter, Bitters, Supra, Supras, Helix, Insert, Assembly
```

**Migration**: Ensure your geometry types are supported or handle the exception.

#### 6. `MSite` renamed to `Assembly`

**Deprecated** (not yet removed): `python_magnetgeo`'s `MSite` class was renamed to `Assembly`.
`python_magnetgmsh.cfg.MSite_Gmsh()` and the `python_magnetgmsh.axi.MSite` module still work but
emit a `DeprecationWarning` and forward to `Assembly_Gmsh()` / `python_magnetgmsh.axi.Assembly`.
They will be removed in a future major version.

```python
# Deprecated:
from python_magnetgmsh.cfg import MSite_Gmsh

# Use instead:
from python_magnetgmsh.cfg import Assembly_Gmsh
```

**Migration**: Replace `MSite_Gmsh` with `Assembly_Gmsh` and `python_magnetgmsh.axi.MSite` imports
with `python_magnetgmsh.axi.Assembly`.

### Migration Checklist

- [ ] Upgrade `python_magnetgeo` to 1.0.0 or higher
- [ ] Upgrade Python to 3.9 or higher
- [ ] Update code to use `GeometryLoadResult` objects
- [ ] Add `try/except` blocks for `ValidationError`
- [ ] Handle `ValueError` for unsupported geometry types
- [ ] Replace deprecated `MSite_Gmsh()` / `axi.MSite` with `Assembly_Gmsh()` / `axi.Assembly`
- [ ] Test all mesh generation workflows

### Quick Migration Example

```python
# Before (v0.0.x):
from python_magnetgmsh.cfg import Bitter_Gmsh

solid_names, channels, isolants = Bitter_Gmsh(name, bitter, gname, is2D)

# After (v0.1.0):
from python_magnetgmsh.cfg import Bitter_Gmsh
from python_magnetgeo.validation import ValidationError

try:
    result = Bitter_Gmsh(name, bitter, gname, is2D, verbose=False)
    solid_names = result.solid_names
    channels = result.channels
    isolants = result.isolants
except ValidationError as e:
    print(f"Invalid geometry: {e}")
except ValueError as e:
    print(f"Unsupported geometry type: {e}")
```

## Known Limitations

> [!CAUTION]
> The `--group` and `--hide` options are not yet implemented in `python_magnetgmsh.cli`

### TODO Items

The following features are planned for future releases:

- [ ] yaml file for MeshData to be derived from magnetgeo
- [ ] MeshData store a dict of surface with associated lc
- [ ] Add an order for Meshing, Use lc from dict to set mesh carac on box not using surface id (in case lc different from surface)
- [ ] Add option to load mesh carac from yaml file
- [ ] Make algo2d, algo3d choices enum
- [ ] Add Screens support to Assembly
- [ ] Fix mesh generation in CLI (Axi only)
- [ ] Fix 3D mesh in XAO format
- [ ] Create proper boundary conditions for Supra structures
- [x] Create Docker/Singularity image
- [ ] Use Gmsh loading XAO feature starting from gmsh 4.14

## Development

### Setting Up Development Environment

```bash
# Clone repository
git clone https://github.com/MagnetDB/python_magnetgmsh.git
cd python_magnetgmsh

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install development dependencies
pip install -e ".[dev]"
```

### Running Tests

```bash
# Run test suite
pytest

# Run with coverage
pytest --cov=python_magnetgmsh --cov-report=html

# View coverage report
open htmlcov/index.html
```

### Code Quality

The `dev` extra installs [ruff](https://docs.astral.sh/ruff/) (linter), [ty](https://docs.astral.sh/ty/) (type checker) and [bandit](https://bandit.readthedocs.io/) (security linter). Their settings are in `pyproject.toml` (`[tool.ruff]`, `[tool.ty]`, `[tool.bandit]`). Run them from the repository root:

```bash
# Format code with Black (line length 100)
black python_magnetgmsh

# Lint (add --fix to apply the safe fixes)
ruff check .

# Type checking
ty check

# Security checks
bandit -c pyproject.toml -r python_magnetgmsh
```

Notes:

- **ruff** only lints: Black is still the formatter. The rules are listed in `[tool.ruff.lint]`; the `python_magnetgeo` submodule is excluded.
- **ty** must run in the project virtual env, since it resolves imports of `gmsh`, `python_magnetgeo`, etc. from the installed packages. `[tool.ty.environment]` searches the `python_magnetgeo/` submodule first, otherwise the submodule directory at the repository root shadows the installed package. ty still reports type errors in the current code, so it does not block commits or CI yet.
- **bandit** scans `python_magnetgmsh` only (tests, submodule, `build` and `docs` are excluded). Use exceptions rather than `assert` for runtime checks: asserts are removed when Python runs with `-O` (bandit `B101`). To silence a reviewed finding, add `# nosec B<id>` on the line.

#### Pre-commit hooks

[.pre-commit-config.yaml](.pre-commit-config.yaml) runs ruff and bandit on each commit; ty is in the `manual` stage:

```bash
pre-commit install                                  # enable the hooks
pre-commit run --all-files                          # ruff + bandit on all files
pre-commit run ty --hook-stage manual --all-files   # ty (uses the active virtual env)
```

#### Continuous Integration

The `lint` job of [.github/workflows/ci.yml](.github/workflows/ci.yml) runs ruff and bandit (failures break the build) and ty (informational, `continue-on-error`).

In the dev container, the VS Code `ruff` and `ty` extensions are installed.

### Running Test Suites

```bash
# Run main test suite (Axi CAD + mesh generation)
./testsuite.sh

# Run 2D Bitter test suite
./testsuite2D.sh

# Run XAO test suite
./testsuite-xao.sh
```

If `python -m` fails to find `python_magnetgeo` when run from the repo root
(can happen when `python_magnetgeo` is checked out as a nested git
submodule, shadowing the installed package), pass `-P` to isolate `cwd` from
`sys.path`:

```bash
./testsuite.sh -P
```

Run any script with `-h`/`--help` for the full list of options.

### Contribution Guidelines

We welcome contributions! Please follow these guidelines:

- **Code Style**: Follow PEP 8, use Black formatter (line length 100), make `ruff check` and `bandit` pass (see [Code Quality](#code-quality))
- **Type Hints**: Add type annotations to all functions
- **Documentation**: Write docstrings for all public methods
- **Testing**: Maintain test coverage above 80%
- **Commits**: Use clear, descriptive commit messages
- **Pull Requests**: Include description of changes and link related issues

### Reporting Issues

When reporting issues, please include:

- Python version (`python --version`)
- `python_magnetgmsh` version
- `python_magnetgeo` version
- Gmsh version
- Minimal reproducible example
- Full error traceback
- YAML configuration file (if applicable)
- Operating system

## Documentation

Full documentation is available at: https://magnetdb.github.io/python_magnetgmsh/

### Documentation Contents

- **User Guide**: Getting started, tutorials, examples
- **API Reference**: Complete function and class documentation
- **CLI Reference**: Command-line tool usage
- **Migration Guide**: Upgrading from older versions
- **Developer Guide**: Contributing, architecture, testing

## Credits

This package was created with [Cookiecutter](https://github.com/audreyr/cookiecutter) and the [audreyr/cookiecutter-pypackage](https://github.com/audreyr/cookiecutter-pypackage) project template.

### Authors

- **Christophe Trophime** - Lead Developer - <christophe.trophime@lncmi.cnrs.fr>
- **Romain Vallet** - Contributor - <romain.vallet@lncmi.cnrs.fr>
- **Jeremie Muzet** - Contributor - <jeremie.muzet@lncmi.cnrs.fr>

### Acknowledgments

- LNCMI (Laboratoire National des Champs Magnétiques Intenses)
- CNRS (Centre National de la Recherche Scientifique)
- Gmsh development team

## Related Projects

- **python_magnetgeo**: Magnet geometry definitions and YAML configuration
- **hifimagnet.salome**: Salome integration for CAD/mesh generation
- **feelpp**: Finite element library for electromagnetics simulation

## Support

## TODOs

- [ ] finish 3D mesh implementation
- [ ] use mesh_dict to improve 3D mesh

### Getting Help

- **Documentation**: https://magnetdb.github.io/python_magnetgmsh/
- **GitHub Issues**: https://github.com/MagnetDB/python_magnetgmsh/issues
- **Email**: christophe.trophime@lncmi.cnrs.fr

### Professional Support

For professional support, custom development, or consulting services, please contact LNCMI.

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Citation

If you use python_magnetgmsh in your research, please cite:

```bibtex
@software{python_magnetgmsh,
  author = {Trophime, Christophe and Vallet, Romain and Muzet, Jeremie},
  title = {Python Magnet Gmsh},
  version = {0.1.0},
  year = {2025},
  url = {https://github.com/MagnetDB/python_magnetgmsh}
}
```

---

**Version 0.1.0** | Released: 2025 | Requires: python_magnetgeo >= 1.0.0
