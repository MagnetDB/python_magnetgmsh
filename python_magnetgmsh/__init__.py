"""Top-level package for Python Magnet Gmsh."""

__author__ = """Christophe Trophime"""
__email__ = "christophe.trophime@lncmi.cnrs.fr"

# Import logging configuration for easy access
# from .logging_config import setup_logging, get_logger

# Version is read from package metadata (defined in pyproject.toml)
# This ensures a single source of truth for the version number
try:
    from importlib.metadata import PackageNotFoundError, version
except ImportError:
    # Fallback for Python < 3.8 (though we require 3.9+)
    from importlib_metadata import PackageNotFoundError, version

try:
    __version__ = version("python-magnetgmsh")
except PackageNotFoundError:
    # Package not installed (e.g., running from source without install)
    # This is expected during development before running `pip install -e .`
    __version__ = "0.0.0+unknown"

import python_magnetgeo

MIN_MAGNETGEO_VERSION = "1.0.0"
MAX_MAGNETGEO_VERSION = "2.0.0"


# While python_magnetgeo is nested as a git submodule (msite_to_assembly migration),
# `python -m python_magnetgmsh...` from the repo root can shadow the real editable
# install with an empty namespace package rooted at the submodule dir, triggering the
# RuntimeError below for a spurious reason. Run with `python -P` (or use the installed
# console scripts) to avoid this; the testsuite*.sh scripts expose this via `-P`.
def check_magnetgeo_compatibility():
    """Verify that the installed python_magnetgeo version is compatible.

    Raises
    ------
    RuntimeError
        If :mod:`python_magnetgeo` is not installed (imported as an empty
        namespace package), if the installed version is outside the
        supported range ``[MIN_MAGNETGEO_VERSION, MAX_MAGNETGEO_VERSION)``,
        or if its version cannot be determined.
    """
    print(f"Current python_magnetgeo version: {python_magnetgeo.__version__}")
        
    if (
        getattr(python_magnetgeo, "__spec__", None) is None
        or python_magnetgeo.__spec__.origin is None
    ):
        raise RuntimeError(
            "python_magnetgeo doesn't appear to be installed "
            "(imported as an empty namespace package) — "
            "run `pip install ./python_magnetgeo`."
        )

    try:
        from packaging import version

        current = version.parse(python_magnetgeo.__version__)
        min_ver = version.parse(MIN_MAGNETGEO_VERSION)
        max_ver = version.parse(MAX_MAGNETGEO_VERSION)
        print(f"Current python_magnetgeo version: {python_magnetgeo.__version__}")
        if not (min_ver <= current < max_ver):
            raise RuntimeError(
                f"python_magnetgmsh requires python_magnetgeo >={MIN_MAGNETGEO_VERSION},<{MAX_MAGNETGEO_VERSION} "
                f"but found {python_magnetgeo.__version__}"
            )
    except (ImportError, AttributeError):
        # packaging not available, or python_magnetgeo has no __version__
        if not hasattr(python_magnetgeo, "__version__"):
            raise RuntimeError("python_magnetgeo version cannot be determined")


# Call on import
check_magnetgeo_compatibility()
