"""2D axisymmetric CAD generation for a Assembly (multi-magnet measurement site).

Dispatches each magnet in the Assembly to its own ``.axi`` module (Insert,
Bitter, Bitters, Supra or Supras) via :data:`import_dict`, then optionally
wraps the whole geometry in a surrounding air domain.
"""

import gmsh

from python_magnetgeo import Bitter, Bitters, Insert, Supra, Supras

from ..logging_config import get_logger
from ..mesh.bcs import create_bcs
from ..utils.lists import flatten

logger = get_logger(__name__)

import_dict = {
    Insert: ".axi.Insert",
    Bitter: ".axi.Bitter",
    Bitters: ".axi.Bitters",
    Supra: ".axi.Supra",
    Supras: ".axi.Supras",
}


def gmsh_box(Assembly, debug: bool = False) -> list:
    """Get the cooling-channel bounding boxes for every magnet in the Assembly.

    Parameters
    ----------
    Assembly : python_magnetgeo.Assembly.Assembly
        Assembly geometry whose magnets' channel boxes are collected.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    list
        One entry per magnet in ``Assembly.magnets``, each the result of
        that magnet's own ``gmsh_box()`` (a list of
        ``(bounding_box, characteristic_length)`` pairs).
    """
    print(f"gmsh_box: Assembly={Assembly.name}")
    from importlib import import_module

    boxes = []

    for magnet in Assembly.magnets:
        MyMagnet = import_module(import_dict[type(magnet)], package="python_magnetgmsh")
        box = MyMagnet.gmsh_box(magnet, debug)
        boxes.append(box)

    return boxes


def gmsh_ids(Assembly, AirData: tuple, thickslit: bool = False, debug: bool = False) -> tuple:
    """Create the Gmsh CAD geometry for every magnet in the Assembly.

    Dispatches each magnet to its own ``.axi`` module to build its 2D
    geometry, then optionally fragments the whole assembly with a
    surrounding air rectangle.

    Parameters
    ----------
    Assembly : python_magnetgeo.Assembly.Assembly
        Assembly geometry to build.
    AirData : tuple of float
        ``(infty_Rratio, infty_Zratio)`` air domain ratios; pass an empty
        tuple to skip air domain generation.
    thickslit : bool, optional
        Model cooling slits with actual thickness rather than zero-width
        cuts.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    tuple
        ``(gmsh_ids, Air_data)``: ``gmsh_ids`` is a list of each magnet's
        own ``gmsh_ids()`` result; ``Air_data`` is
        ``(air_tag, dr_air, z0_air, dz_air)`` if an air domain was
        created, else an empty tuple.

    Raises
    ------
    TypeError
        If a magnet's geometry IDs are not returned as a tuple while
        building the air domain fragment list.
    """
    from importlib import import_module

    print(f"gmsh_ids: Assembly={Assembly.name}")

    gmsh_ids = []

    for magnet in Assembly.magnets:
        # print(f"assembly/gmsh/{mname} (dict/list)")
        MyMagnet = import_module(import_dict[type(magnet)], package="python_magnetgmsh")
        ids = MyMagnet.gmsh_ids(magnet, (), thickslit, debug)
        gmsh_ids.append(ids)
        # print(f"ids[{mname}]: {ids} (type={type(ids)})")

    # Now create air
    Air_data = ()
    if AirData:
        ([_r_min, r_max], [z_min, z_max]) = Assembly.boundingBox()
        r0_air = 0
        dr_air = r_max * AirData[0]
        z0_air = z_min * AirData[1]
        dz_air = abs(z_max - z_min) * AirData[1]
        A_id = gmsh.model.occ.addRectangle(r0_air, z0_air, 0, dr_air, dz_air)

        flat_list = []
        if debug:
            print("list:", gmsh_ids)
            print("flat_list:", len(gmsh_ids))
        for magnet, sublist in zip(Assembly.magnets, gmsh_ids):
            # print(f"sublist: {sublist}")
            if not isinstance(sublist, tuple):
                raise TypeError(
                    f"python_magnetgeo/gmsh: flat_list: expect a tuple got a {type(sublist)}"
                )
            # sublist[0]: surface ids. sublist[1]: Rings (surfaces) for an Insert,
            # but crack curves (dim 1) for Bitter(s) with thin cooling slits and
            # the empty Air_data for Supras: fragment the Insert Rings only.
            flat_list += flatten(sublist[0])
            if isinstance(magnet, Insert):
                flat_list += flatten(sublist[1])
            """
            for elem in flatten(sublist[0]) + flatten(sublist[1]):
                # print("elem:", elem, type(elem))
                if isinstance(elem, list):
                    for item in elem:
                        # print("item:", item, type(item))
                        if isinstance(item, list):
                            flat_list += flatten(item)
                        elif isinstance(item, int):
                            flat_list.append(item)
                elif isinstance(elem, int):
                    flat_list.append(elem)
            """

        if debug:
            print(f"flat_list={flat_list}")

        _ov, _ovv = gmsh.model.occ.fragment([(2, A_id)], [(2, j) for j in flat_list])
        gmsh.model.occ.synchronize()

        Air_data = (A_id, dr_air, z0_air, dz_air)

    return (gmsh_ids, Air_data)


def gmsh_bcs(
    Assembly,
    mname: str,
    ids: tuple,
    thickslit: bool = False,
    debug: bool = False,
) -> dict:
    """Create physical groups for boundary conditions on the Assembly geometry.

    Delegates to each magnet's own ``gmsh_bcs()`` and merges the results,
    then adds ``ZAxis``/``Infty`` boundary conditions for the air domain
    if present.

    Parameters
    ----------
    Assembly : python_magnetgeo.Assembly.Assembly
        Assembly geometry whose boundary conditions are created.
    mname : str
        Name prefix (currently unused; kept for interface consistency
        with the other ``.axi`` modules).
    ids : tuple
        ``(gmsh_ids, Air_data)`` as returned by :func:`gmsh_ids`.
    thickslit : bool, optional
        Model cooling slits with actual thickness rather than zero-width
        cuts.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    dict
        Mapping of boundary condition / physical group name to its Gmsh
        physical tag.
    """
    from importlib import import_module

    print(f"gmsh_ids: Assembly={Assembly.name}")

    (gmsh_ids, Air_data) = ids
    # print("Assembly/gmsh_bcs:", ids)

    defs = {}
    bcs_defs = {}

    for j, magnet in enumerate(Assembly.magnets):
        MyMagnet = import_module(import_dict[type(magnet)], package="python_magnetgmsh")
        tdefs = MyMagnet.gmsh_bcs(magnet, f"{magnet.name}", gmsh_ids[j], thickslit, debug)
        defs.update(tdefs)

    # TODO: add screens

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
