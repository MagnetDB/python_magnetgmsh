#!/usr/bin/env python3

"""2D axisymmetric CAD generation for a Ring (current lead connector between helices)."""
import gmsh
from python_magnetgeo.Ring import Ring

from ..mesh.bcs import create_bcs


def gmsh_ids(Ring: Ring, y: float, debug: bool = False) -> int:
    """Create the Gmsh CAD geometry for a ring.

    Parameters
    ----------
    Ring : python_magnetgeo.Ring.Ring
        Ring geometry to build.
    y : float
        Axial offset [mm] added to the ring's own ``z`` coordinates
        (used to position it relative to its neighboring helices).
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    int
        Gmsh surface tag of the ring.
    """

    _id = gmsh.model.occ.addRectangle(
        Ring.r[0], y + Ring.z[0], 0, Ring.r[-1] - Ring.r[0], Ring.z[-1] - Ring.z[0]
    )
    # print("gmsh/Ring:", _id, Ring.name, Ring.r, Ring.z)

    # need to account for changes
    gmsh.model.occ.synchronize()
    return _id


def gmsh_bcs(Ring: Ring, mname: str, hp: bool, y: float, id: int, debug: bool = False) -> dict:
    """Create physical groups for boundary conditions on a ring.

    Parameters
    ----------
    Ring : python_magnetgeo.Ring.Ring
        Ring geometry.
    mname : str
        Name for the ring's physical group; if empty, ``Ring.name`` is
        used instead.
    hp : bool
        If True, the ring is on the HP (top) side of its neighboring
        helices; if False, on the BP (bottom) side. Determines whether
        the ``HP`` or ``BP`` boundary condition is created.
    y : float
        Axial offset [mm], matching the value passed to :func:`gmsh_ids`.
    id : int
        Gmsh surface tag of the ring, as returned by :func:`gmsh_ids`.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    dict
        Mapping of physical group name (the ring itself, ``HP``/``BP``,
        ``R0n``, ``R1n``, ``CoolingSlits``) to its Gmsh physical tag.
    """
    prefix = ""
    if mname:
        prefix = f"{mname}_"

    defs = {}
    ps = gmsh.model.addPhysicalGroup(2, [id])
    if mname:
        gmsh.model.setPhysicalName(2, ps, mname)
        defs[f"{mname}"] = ps
    else:
        gmsh.model.setPhysicalName(2, ps, Ring.name)
        defs[f"{Ring.name}"] = ps

    # get BC (TODO review to keep on BP or HP)
    gmsh.option.setNumber("Geometry.OCCBoundsUseStl", 1)

    bcs_defs = {}
    if hp:
        bcs_defs[f"{prefix}HP"] = [
            Ring.r[0],
            (y + Ring.z[0]),
            Ring.r[-1],
            (y + Ring.z[0]),
        ]
        bcs_defs[f"{prefix}R0n"] = [
            Ring.r[0],
            (y + Ring.z[0]),
            Ring.r[0],
            (y + Ring.z[1]),
        ]

        bcs_defs[f"{prefix}R1n"] = [
            Ring.r[-1],
            (y + Ring.z[0]),
            Ring.r[-1],
            (y + Ring.z[1]),
        ]

        # TODO cooling
        bcs_defs[f"{prefix}CoolingSlits"] = [
            Ring.r[1],
            (y + Ring.z[0]),
            Ring.r[2],
            (y + Ring.z[-1]),
        ]
    else:
        bcs_defs[f"{prefix}BP"] = [
            Ring.r[0],
            (y + Ring.z[1]),
            Ring.r[-1],
            (y + Ring.z[1]),
        ]

        bcs_defs[f"{prefix}R0n"] = [
            Ring.r[0],
            (y + Ring.z[0]),
            Ring.r[0],
            (y + Ring.z[1]),
        ]

        bcs_defs[f"{prefix}R1n"] = [
            Ring.r[-1],
            (y + Ring.z[0]),
            Ring.r[-1],
            (y + Ring.z[1]),
        ]

        # TODO cooling
        bcs_defs[f"{prefix}CoolingSlits"] = [
            Ring.r[1],
            (y + Ring.z[0]),
            Ring.r[2],
            (y + Ring.z[-1]),
        ]

    for key, value in bcs_defs.items():
        defs[key] = create_bcs(key, value, 1)

    return defs
