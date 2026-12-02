# encoding: UTF-8

"""2D axisymmetric CAD generation for a Bitters collection (stack of Bitter plates)."""

from importlib import import_module

from python_magnetgeo.Bitter import Bitter
from python_magnetgeo.Bitters import Bitters

from ..logging_config import get_logger
from ..mesh.bcs import create_bcs
from ..utils.lists import flatten

logger = get_logger(__name__)

import_dict = {Bitter: ".axi.Bitter"}


def gmsh_box(Bitters: Bitters, debug: bool = False) -> list:
    """Get the cooling-slit bounding boxes for every plate in the collection.

    Parameters
    ----------
    Bitters : python_magnetgeo.Bitters.Bitters
        Collection of Bitter plate geometries.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    list
        One entry per plate in ``Bitters.magnets``, each the result of
        that plate's own :func:`~python_magnetgmsh.axi.Bitter.gmsh_box`.
    """
    from importlib import import_module

    boxes = []
    for i, magnet in enumerate(Bitters.magnets):
        MyMagnet = import_module(import_dict[type(magnet)], package="python_magnetgmsh")
        box = MyMagnet.gmsh_box(magnet, debug)
        boxes.append(box)
    return boxes


def gmsh_ids(
    Bitters: Bitters, AirData: tuple, thickslit: bool = False, debug: bool = False
) -> tuple:
    """Create the Gmsh CAD geometry for every plate in the collection.

    Builds each plate's geometry via its own ``gmsh_ids()``, then
    optionally fragments the whole stack with a surrounding air
    rectangle.

    Parameters
    ----------
    Bitters : python_magnetgeo.Bitters.Bitters
        Collection of Bitter plate geometries to build.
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
        ``(gmsh_ids, crack_ids, Air_data)``: per-plate lists of
        conductor ids and crack ids (as returned by each plate's
        ``gmsh_ids()``), and ``Air_data`` as
        ``(air_tag, dr_air, z0_air, dz_air)`` if an air domain was
        created, else an empty tuple.
    """
    import gmsh

    print(f"gmsh_ids: Bitters={Bitters.name}, thickslit={thickslit}")
    gmsh_ids = []
    crack_ids = []

    for magnet in Bitters.magnets:
        print(f"Bitters/gmsh_ids: magnet={magnet.name}")
        MyMagnet = import_module(import_dict[type(magnet)], package="python_magnetgmsh")
        # no air per magnet: the air box of the whole stack is built below
        ids = MyMagnet.gmsh_ids(magnet, (), thickslit, debug)
        gmsh_ids.append(ids[0])
        crack_ids.append(ids[1])
        if debug:
            print(f"Bitters/gmsh_ids: magnet={magnet.name} ids={ids}")

    if debug:
        print(f"Bitters/gmsh_ids: gmsh_ids={gmsh_ids}")
        print(f"Bitters/gmsh_ids: cracks: {crack_ids}")

    # Now create air
    Air_data = ()
    if AirData:
        ([_r_min, r_max], [z_min, z_max]) = Bitters.boundingBox()
        r0_air = 0
        dr_air = r_max * AirData[0]
        z0_air = z_min * AirData[1]
        dz_air = abs(z_max - z_min) * AirData[1]
        A_id = gmsh.model.occ.addRectangle(r0_air, z0_air, 0, dr_air, dz_air)

        flat_list = flatten(gmsh_ids)
        print(f"flat_list: {flat_list}")

        _ov, _ovv = gmsh.model.occ.fragment([(2, A_id)], [(2, j) for j in flat_list])
        """
        print(f'Air fragment map: A_id={A_id}')
        print("fragment produced surfaces:")
        for e in ov:
            print(e)
        # ovv contains the parent-child relationships for all the input entities:
        print("before/after fragment relations:")
        for e in zip([(2, A_id)] + [(2, j) for j in flat_list], ovv):
            print("parent " + str(e[0]) + " -> child " + str(e[1]))
        """

        gmsh.model.occ.synchronize()
        Air_data = (A_id, dr_air, z0_air, dz_air)

    return (gmsh_ids, crack_ids, Air_data)


def gmsh_bcs(
    Bitters,
    mname: str,
    ids: tuple,
    thickslit: bool = False,
    debug: bool = False,
) -> dict:
    """Create physical groups for boundary conditions on the Bitters collection.

    Delegates to each plate's own ``gmsh_bcs()`` and merges the results,
    then adds ``Air``/``ZAxis``/``Infty`` boundary conditions if an air
    domain is present.

    Parameters
    ----------
    Bitters : python_magnetgeo.Bitters.Bitters
        Collection of Bitter plate geometries.
    mname : str
        Name prefix for boundary condition names.
    ids : tuple
        ``(gmsh_ids, crack_ids, Air_data)`` as returned by
        :func:`gmsh_ids`.
    thickslit : bool, optional
        Whether cooling slits were modeled with thickness (must match
        the value passed to :func:`gmsh_ids`).
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    dict
        Mapping of boundary condition / physical group name to its Gmsh
        physical tag.
    """
    import gmsh

    print(f"gmsh_bcs: Bitters={Bitters.name}, mname={mname}, thickslit={thickslit}")
    (gmsh_ids, crack_ids, Air_data) = ids
    # print("Bitters/gmsh_bcs:", ids)

    prefix = ""
    if mname:
        prefix = f"{mname}_"

    defs = {}
    bcs_defs = {}

    for i, magnet in enumerate(Bitters.magnets):
        print(f"Bitters/gmsh/{magnet.name} Bitter[{i}]: {gmsh_ids[i]}")
        _ids = (gmsh_ids[i], crack_ids[i], ())
        MyMagnet = import_module(import_dict[type(magnet)], package="python_magnetgmsh")
        tdefs = MyMagnet.gmsh_bcs(magnet, f"{prefix}{magnet.name}", _ids, thickslit, debug)
        defs.update(tdefs)

    print(f"Bitters: defs={defs.keys()}")

    # Air
    if Air_data:
        if debug:
            print(f"Air_data={Air_data}")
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

    gmsh.model.occ.synchronize()

    return defs
