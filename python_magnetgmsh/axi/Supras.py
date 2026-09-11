# encoding: UTF-8

"""2D axisymmetric CAD generation for a Supras collection (stack of Supra coils)."""

from python_magnetgeo.Supra import Supra
from python_magnetgeo.Supras import Supras

from ..logging_config import get_logger
from ..utils.lists import flatten

logger = get_logger(__name__)

import_dict = {Supra: ".axi.Supra"}


def gmsh_box(Supras: Supras, debug: bool = False) -> list:
    """Get the bounding boxes for every coil in the collection.

    Parameters
    ----------
    Supras : python_magnetgeo.Supras.Supras
        Collection of Supra coil geometries.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    list
        One entry per coil in ``Supras.magnets``, each the result of
        that coil's own :func:`~python_magnetgmsh.axi.Supra.gmsh_box`.
    """
    logger.debug("Creating bounding boxes for Supras")
    from importlib import import_module

    boxes = []

    for magnet in Supras.magnets:
        MyMagnet = import_module(import_dict[type(magnet)], package="python_magnetgmsh")
        box = MyMagnet.gmsh_box(magnet, debug)
        logger.debug(f"Supras {magnet.name} bounding box: {box}")
        boxes.append(box)

    return boxes


def gmsh_ids(Supras: Supras, AirData: tuple, thickslit: bool = False, debug: bool = False) -> tuple:
    """Create the Gmsh CAD geometry for every coil in the collection.

    Parameters
    ----------
    Supras : python_magnetgeo.Supras.Supras
        Collection of Supra coil geometries to build.
    AirData : tuple of float
        ``(infty_Rratio, infty_Zratio)`` air domain ratios; pass an empty
        tuple to skip air domain generation.
    thickslit : bool, optional
        Unused in this function; kept for interface consistency with the
        other ``.axi`` modules.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    tuple
        ``(gmsh_ids, (), Air_data)``: ``gmsh_ids`` is the list of each
        coil's own ``gmsh_ids()`` result; ``Air_data`` is
        ``(air_tag, dr_air, z0_air, dz_air)`` if an air domain was
        created, else an empty tuple.

    Raises
    ------
    TypeError
        If a coil's geometry IDs are not returned as a tuple while
        building the air domain fragment list.
    """
    from importlib import import_module

    import gmsh

    gmsh_ids = []

    for magnet in Supras.magnets:
        MyMagnet = import_module(import_dict[type(magnet)], package="python_magnetgmsh")
        ids = MyMagnet.gmsh_ids(magnet, (), thickslit, debug)
        gmsh_ids.append(ids)

    # Now create air
    Air_data = ()
    if AirData:
        ([r_min, r_max], [z_min, z_max]) = Supras.boundingBox()
        r0_air = 0
        dr_air = abs(r_min - r_max) * AirData[0]
        z0_air = z_min * AirData[1]
        dz_air = abs(z_max - z_min) * AirData[1]
        A_id = gmsh.model.occ.addRectangle(r0_air, z0_air, 0, dr_air, dz_air)

        flat_list = []
        # print("list:", gmsh_ids)
        # print("flat_list:", len(gmsh_ids))
        for sublist in gmsh_ids:
            if not isinstance(sublist, tuple):
                raise TypeError(
                    f"python_magnetgeo/gmsh: flat_list: expect a tuple got a {type(sublist)}"
                )
            if isinstance(sublist[0], list):
                flat_list += flatten(sublist[0])
            else:
                flat_list.append(sublist[0])

            """    
            for elem in sublist:
                # print("elem:", elem, type(elem))
                if isinstance(elem, list):
                    for item in elem:
                        # print("item:", elem, type(item))
                        if isinstance(item, list):
                            flat_list += flatten(item)
                        elif isinstance(item, int):
                            flat_list.append(item)
            """

        _ov, _ovv = gmsh.model.occ.fragment([(2, A_id)], [(2, j) for j in flat_list])
        gmsh.model.occ.synchronize()
        Air_data = (A_id, dr_air, z0_air, dz_air)

    return (gmsh_ids, (), Air_data)


def gmsh_bcs(Supras, mname: str, ids: tuple, thickslit: bool = False, debug: bool = False) -> dict:
    """Create physical groups for boundary conditions on the Supras collection.

    Delegates to each coil's own ``gmsh_bcs()`` and merges the results.

    Parameters
    ----------
    Supras : python_magnetgeo.Supras.Supras
        Collection of Supra coil geometries.
    mname : str
        Unused directly here (each coil's boundary condition names are
        prefixed with ``Supras.name`` instead); kept for interface
        consistency with the other ``.axi`` modules.
    ids : tuple
        ``(gmsh_ids, (), Air_data)`` as returned by :func:`gmsh_ids`.
    thickslit : bool, optional
        Unused in this function; kept for interface consistency with the
        other ``.axi`` modules.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    dict
        Mapping of boundary condition / physical group name to its Gmsh
        physical tag.
    """
    from importlib import import_module

    logger.debug(f"Creating boundary conditions for Supras: {Supras.name}")
    (gmsh_ids, _gmsh_bc_ids, _Air_data) = ids
    # logger.debug("Supras/gmsh_bcs:", ids)

    defs = {}

    for i, magnet in enumerate(Supras.magnets):
        # print(f"Supras/gmsh/{mname} (dict/list)")
        # print(f"gmsh_ids[{key}]: {gmsh_ids[i]}")
        MyMagnet = import_module(import_dict[type(magnet)], package="python_magnetgmsh")
        tdefs = MyMagnet.gmsh_bcs(
            magnet, f"{Supras.name}_{magnet.name}", gmsh_ids[i], thickslit, debug
        )
        defs.update(tdefs)

    return defs
