"""2D axisymmetric CAD generation for a Screen (electromagnetic/thermal shield)."""
import gmsh
from python_magnetgeo.Screen import Screen

from ..mesh.bcs import create_bcs


def gmsh_box(Screen: Screen, debug: bool = False) -> list:
    """Get the bounding box of the screen.

    Parameters
    ----------
    Screen : python_magnetgeo.Screen.Screen
        Screen geometry.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    list
        Single-element list containing ``[r_min, z_min, r_max, z_max]``
        [mm].
    """

    boxes = []
    boxes.append([Screen.r[0], Screen.z[0], Screen.r[1], Screen.z[1]])
    return boxes


def gmsh_ids(Screen: Screen, AirData: tuple, debug: bool = False) -> tuple:
    """Create the Gmsh CAD geometry for a screen.

    Parameters
    ----------
    Screen : python_magnetgeo.Screen.Screen
        Screen geometry to build.
    AirData : tuple of float
        ``(infty_Rratio, infty_Zratio)`` air domain ratios; pass an empty
        tuple to skip air domain generation.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    tuple
        ``(screen_tag, air_info)``: ``screen_tag`` is the Gmsh surface
        tag of the screen; ``air_info`` is
        ``(air_tag, dr_air, z0_air, dz_air)`` if an air domain was
        created, else ``None``.
    """

    _id = gmsh.model.occ.addRectangle(
        Screen.r[0],
        Screen.z[0],
        0,
        Screen.r[1] - Screen.r[0],
        Screen.z[1] - Screen.z[0],
    )

    # Now create air
    if AirData:
        r0_air = 0
        dr_air = Screen.r[1] * AirData[0]
        z0_air = Screen.z[0] * AirData[1]
        dz_air = (Screen.z[1] - Screen.z[0]) * AirData[1]
        A_id = gmsh.model.occ.addRectangle(r0_air, z0_air, 0, dr_air, dz_air)

        _ov, _ovv = gmsh.model.occ.fragment([(2, A_id)], [(2, _id)])
        # need to account for changes
        gmsh.model.occ.synchronize()
        return (_id, (A_id, dr_air, z0_air, dz_air))

    # need to account for changes
    gmsh.model.occ.synchronize()
    return (_id, None)


def gmsh_bcs(Screen: Screen, ids: tuple, debug: bool = False) -> dict:
    """Create physical groups for boundary conditions on a screen.

    Parameters
    ----------
    Screen : python_magnetgeo.Screen.Screen
        Screen geometry.
    ids : tuple
        ``(screen_tag, Air_data)`` as returned by :func:`gmsh_ids`.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    dict
        Mapping of physical group name (``<name>_S``, ``<name>_HP``,
        ``<name>_BP``, ``<name>_Rint``, ``<name>_Rext``, and
        ``Air``/``ZAxis``/``Infty`` if an air domain is present) to its
        Gmsh physical tag.
    """

    defs = {}

    (id, Air_data) = ids

    # set physical name
    ps = gmsh.model.addPhysicalGroup(2, [id])
    gmsh.model.setPhysicalName(2, ps, f"{Screen.name}_S")
    defs[f"{Screen.name}_S"] = ps

    # get BC ids
    gmsh.option.setNumber("Geometry.OCCBoundsUseStl", 1)

    bcs_defs: dict[str, list[float] | list[list[float]]] = {
        f"{Screen.name}_HP": [Screen.r[0], Screen.z[0], Screen.r[-1], Screen.z[0]],
        f"{Screen.name}_BP": [Screen.r[0], Screen.z[-1], Screen.r[-1], Screen.z[-1]],
        f"{Screen.name}_Rint": [Screen.r[0], Screen.z[0], Screen.r[0], Screen.z[1]],
        f"{Screen.name}_Rext": [Screen.r[1], Screen.z[0], Screen.r[1], Screen.z[1]],
    }

    # Air
    if Air_data:
        (Air_id, dr_air, z0_air, dz_air) = Air_data

        ps = gmsh.model.addPhysicalGroup(2, [Air_id])
        gmsh.model.setPhysicalName(2, ps, "Air")
        defs["Air"] = ps
        # TODO: Axis, Inf
        gmsh.option.setNumber("Geometry.OCCBoundsUseStl", 1)

        bcs_defs["ZAxis"] = [0, z0_air, 0, z0_air + dz_air]
        bcs_defs["Infty"] = [
            [0, z0_air, dr_air, z0_air],
            [dr_air, z0_air, dr_air, z0_air + dz_air],
            [0, z0_air + dz_air, dr_air, z0_air + dz_air],
        ]

    for key, value in bcs_defs.items():
        defs[key] = create_bcs(key, value, 1)

    return defs
