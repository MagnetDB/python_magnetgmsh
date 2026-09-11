"""
Deprecated: use python_magnetgmsh.axi.Assembly instead.
"""

import warnings

from . import Assembly as _assembly

_DEPRECATION_MSG = (
    "python_magnetgmsh.axi.MSite is deprecated, use python_magnetgmsh.axi.Assembly instead."
)


def gmsh_box(Assembly, debug: bool = False) -> list:
    """Deprecated: use :func:`python_magnetgmsh.axi.Assembly.gmsh_box` instead."""
    warnings.warn(_DEPRECATION_MSG, DeprecationWarning, stacklevel=2)
    return _assembly.gmsh_box(Assembly, debug)


def gmsh_ids(Assembly, AirData: tuple, thickslit: bool = False, debug: bool = False) -> tuple:
    """Deprecated: use :func:`python_magnetgmsh.axi.Assembly.gmsh_ids` instead."""
    warnings.warn(_DEPRECATION_MSG, DeprecationWarning, stacklevel=2)
    return _assembly.gmsh_ids(Assembly, AirData, thickslit, debug)


def gmsh_bcs(
    Assembly,
    mname: str,
    ids: tuple,
    thickslit: bool = False,
    debug: bool = False,
) -> dict:
    """Deprecated: use :func:`python_magnetgmsh.axi.Assembly.gmsh_bcs` instead."""
    warnings.warn(_DEPRECATION_MSG, DeprecationWarning, stacklevel=2)
    return _assembly.gmsh_bcs(Assembly, mname, ids, thickslit, debug)
