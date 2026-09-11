"""2D axisymmetric CAD generation for a Supra (superconducting coil).

If ``Supra.struct`` is unset, the coil is built as a single rectangle
(``DetailLevel.NONE``). Otherwise, generation is delegated to
:mod:`~python_magnetgmsh.axi.SupraStructure`, which resolves the detail
level down to double-pancakes, pancakes, or individual HTS tapes.
"""

import gmsh
from python_magnetgeo.enums import DetailLevel
from python_magnetgeo.Supra import Supra
from python_magnetgeo.SupraStructure import HTSInsert

from ..logging_config import get_logger
from ..mesh.bcs import create_bcs
from .SupraStructure import insert_bcs, insert_ids

logger = get_logger(__name__)


def gmsh_box(Supra: Supra, debug: bool = False) -> list:
    """Get the bounding box of the coil, when built at ``DetailLevel.NONE``.

    Parameters
    ----------
    Supra : python_magnetgeo.Supra.Supra
        Superconducting coil geometry.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    list
        Single-element list containing ``[r_min, z_min, r_max, z_max]``
        [mm] if ``Supra.detail`` is ``DetailLevel.NONE``, else an empty
        list.
    """

    boxes = []
    if Supra.detail == DetailLevel.NONE:
        boxes.append([Supra.r[0], Supra.z[0], Supra.r[1], Supra.z[1]])
    return boxes


def gmsh_ids(Supra: Supra, AirData: tuple, Thickslit: bool = False, debug: bool = False):
    """Create the Gmsh CAD geometry for a Supra coil.

    If ``Supra.struct`` is unset, builds a single rectangle (optionally
    wrapped in an air domain). Otherwise, loads the coil's
    :class:`~python_magnetgeo.SupraStructure.HTSInsert` structure and
    delegates to
    :func:`~python_magnetgmsh.axi.SupraStructure.insert_ids`.

    Parameters
    ----------
    Supra : python_magnetgeo.Supra.Supra
        Superconducting coil geometry to build.
    AirData : tuple of float
        ``(infty_Rratio, infty_Zratio)`` air domain ratios; pass an empty
        tuple to skip air domain generation. Only used when
        ``Supra.struct`` is unset; otherwise forwarded as-is to
        ``insert_ids``.
    Thickslit : bool, optional
        Unused in this function; kept for interface consistency with the
        other ``.axi`` modules.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    tuple
        ``(coil_tag, Air_data)`` when ``Supra.struct`` is unset, where
        ``Air_data`` is ``(air_tag, dr_air, z0_air, dz_air)`` if an air
        domain was created, else an empty tuple; otherwise the structure
        returned by ``insert_ids`` (shape depends on ``Supra.detail``).
    """
    print(f"gmsh_ids: Supra={Supra.name}")

    # TODO: how to specify detail level to actually connect gmsh with struct data
    # print(f"Supra/gmsh_ids: Supra={Supra}")

    if not Supra.struct:
        _id = gmsh.model.occ.addRectangle(
            Supra.r[0], Supra.z[0], 0, Supra.r[1] - Supra.r[0], Supra.z[1] - Supra.z[0]
        )

        # Now create air
        Air_data = ()
        if AirData:
            from .Air import gmsh_air

            (r0_air, z0_air, dr_air, dz_air) = gmsh_air(Supra, AirData)
            A_id = gmsh.model.occ.addRectangle(r0_air, z0_air, 0, dr_air, dz_air)

            _ov, _ovv = gmsh.model.occ.fragment([(2, A_id)], [(2, _id)])
            # need to account for changes
            gmsh.model.occ.synchronize()
            Air_data = (A_id, dr_air, z0_air, dz_air)

        return (_id, Air_data)
    else:
        # load struct
        hts = HTSInsert.fromcfg(Supra.struct)

        # call gmsh for struct
        gmsh_ids = insert_ids(hts, Supra.detail, AirData, debug)
        # need to account for changes

        return gmsh_ids


def gmsh_bcs(
    Supra: Supra, mname: str, ids: tuple, thickslit: bool = False, debug: bool = False
) -> dict:
    """Create physical groups for boundary conditions on a Supra coil.

    Parameters
    ----------
    Supra : python_magnetgeo.Supra.Supra
        Superconducting coil geometry.
    mname : str
        Name prefix for physical group names.
    ids : tuple
        Result of :func:`gmsh_ids` for this coil (shape depends on
        whether ``Supra.struct`` is set).
    thickslit : bool, optional
        Unused in this function; kept for interface consistency with the
        other ``.axi`` modules.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    dict
        Mapping of physical group name to its Gmsh physical tag. When
        ``Supra.struct`` is unset: the coil itself, ``HP``, ``BP``,
        ``Rint``, ``Rext``, and ``Air``/``ZAxis``/``Infty`` if an air
        domain is present. Otherwise, delegated to
        :func:`~python_magnetgmsh.axi.SupraStructure.insert_bcs`.
    """
    print(f"gmsh_bcs: Supra={Supra.name}")

    defs = {}
    bcs_defs = {}

    prefix = ""
    if mname:
        prefix = f"{mname}_"

    # print(f"Supra: name={Supra.name}, struct={Supra.struct}")
    if not Supra.struct:
        (id, Air_data) = ids

        # set physical name
        psname = f"{prefix[0:len(prefix)-1]}"
        ps = gmsh.model.addPhysicalGroup(2, [id])
        gmsh.model.setPhysicalName(2, ps, psname)
        defs[psname] = ps
        # print(f"{Supra.name}: {id}")

        # get BC ids
        gmsh.option.setNumber("Geometry.OCCBoundsUseStl", 1)

        bcs_defs[f"{prefix}HP"] = [Supra.r[0], Supra.z[0], Supra.r[-1], Supra.z[0]]
        bcs_defs[f"{prefix}BP"] = [
            Supra.r[0],
            (Supra.z[-1]),
            Supra.r[-1],
            (Supra.z[-1]),
        ]
        bcs_defs[f"{prefix}Rint"] = [Supra.r[0], Supra.z[0], Supra.r[0], Supra.z[1]]
        bcs_defs[f"{prefix}Rext"] = [Supra.r[1], Supra.z[0], Supra.r[1], Supra.z[1]]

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

    else:
        # load struct
        nougat = HTSInsert.fromcfg(Supra.struct)

        # call gmsh for struct
        defs = insert_bcs(nougat, mname, Supra.detail, ids, debug)

    for key, value in bcs_defs.items():
        defs[key] = create_bcs(key, value, 1)

    return defs
