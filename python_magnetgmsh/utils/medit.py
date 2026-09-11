"""Load Medit ``.mesh`` marker files and expose named Gmsh physical groups.

Medit (INRIA) ``.mesh`` files tag each element with an integer ``Ref``.
This module reads a companion text file mapping those integer markers to
human-readable names and applies them as Gmsh physical group names.
"""

import gmsh

from ..logging_config import get_logger

logger = get_logger(__name__)


def parse_medit_markers(filename: str) -> tuple[dict[int, str], dict[int, str]]:
    """Parse a Medit marker correspondence file.

    Each line has the form ``<code> <marker> = <name>``, where ``code`` is
    ``C`` for a volume (Tetrahedra ``Ref``) marker or ``F`` for a surface
    (Triangles ``Ref``) marker, e.g.::

        C 1  =  HL-37_H1.mesh
        F 1  =  R1_BP

    A trailing ``.mesh`` suffix on ``C`` names is stripped.

    Parameters
    ----------
    filename : str
        Path to the marker correspondence text file.

    Returns
    -------
    tuple[dict[int, str], dict[int, str]]
        ``(volume_names, surface_names)`` mapping each integer marker to
        its name.
    """
    volume_names: dict[int, str] = {}
    surface_names: dict[int, str] = {}

    with open(filename, "r") as f:
        for lineno, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue

            if "=" not in line:
                logger.warning(f"{filename}:{lineno}: skipping malformed line: {line!r}")
                continue

            left, _, name = line.partition("=")
            name = name.strip()
            tokens = left.split()
            if len(tokens) != 2:
                logger.warning(f"{filename}:{lineno}: skipping malformed line: {line!r}")
                continue

            code, marker_str = tokens
            code = code.upper()
            try:
                marker = int(marker_str)
            except ValueError:
                logger.warning(f"{filename}:{lineno}: invalid marker in line: {line!r}")
                continue

            if code == "C":
                volume_names[marker] = name.removesuffix(".mesh")
            elif code == "F":
                surface_names[marker] = name
            else:
                logger.warning(f"{filename}:{lineno}: unrecognized code {code!r}, skipping")

    return (volume_names, surface_names)


def apply_medit_physical_names(
    volume_names: dict[int, str],
    surface_names: dict[int, str],
    debug: bool = False,
) -> None:
    """Create named Gmsh physical groups for a loaded Medit mesh.

    Meant to be called after :func:`gmsh.open` on a Medit ``.mesh`` file,
    where each discrete entity's tag equals its Medit ``Ref`` marker.
    Creates one physical group per entity, reusing the entity tag as the
    physical tag, and names it from ``volume_names`` (dim 3) or
    ``surface_names`` (dim 2) when a match exists; entities with no
    matching marker are left unnamed.

    Parameters
    ----------
    volume_names : dict[int, str]
        Mapping from volume (dim 3) marker to name.
    surface_names : dict[int, str]
        Mapping from surface (dim 2) marker to name.
    debug : bool, optional
        Enable verbose per-entity logging, by default False.

    Returns
    -------
    None
    """
    names_by_dim = {3: volume_names, 2: surface_names}

    for dim, tag in gmsh.model.getEntities():
        gmsh.model.addPhysicalGroup(dim, [tag], tag)
        name = names_by_dim.get(dim, {}).get(tag)
        if name:
            gmsh.model.setPhysicalName(dim, tag, name)
            if debug:
                logger.debug(f"Named physical group (dim={dim}, tag={tag}): {name}")
        else:
            logger.warning(f"No name found for marker (dim={dim}, tag={tag}); leaving unnamed")
