"""2D axisymmetric CAD generation for a single Bitter plate.

Builds the Gmsh geometry for a Bitter (resistive magnet) plate, including
its cooling slits (as thin cuts or, with ``thickslit``, as fully meshed
annular regions) and physical groups for boundary conditions.
"""

import re

import gmsh
from python_magnetgeo.Bitter import Bitter

from ..logging_config import get_logger
from ..mesh.bcs import create_bcs
from ..utils.lists import flatten

logger = get_logger(__name__)


def gmsh_box(Bitter: Bitter, debug: bool = False) -> list:
    """Get the bounding box and mesh size for each cooling slit.

    Parameters
    ----------
    Bitter : python_magnetgeo.Bitter.Bitter
        Bitter plate geometry.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    list
        One ``(bounding_box, half_width)`` pair per cooling slit, where
        ``bounding_box`` is ``[xmin, z0, 0, xmax, z1, 0]`` [mm] and
        ``half_width`` [mm] is half the slit's equivalent thickness.
        Empty list if ``Bitter.coolingslits`` is ``None``.
    """

    if Bitter.coolingslits is None:
        return []

    z0 = Bitter.z[1]
    z1 = Bitter.z[0]
    boxes = []
    for i, slit in enumerate(Bitter.coolingslits):
        x = float(slit.r)
        eps = Bitter.equivalent_eps(i)
        xmin = x - eps / 2.0
        xmax = x + eps / 2.0
        boxes.append(([xmin, z0, 0, xmax, z1, 0], eps / 2.0))

    print("gmsh_box(Bitter):")
    for box in boxes:
        print(box)
    return boxes


def gmsh_ids(Bitter: Bitter, AirData: tuple, thickslit: bool = False, debug: bool = False) -> tuple:
    """Create the Gmsh CAD geometry for a Bitter plate.

    Builds one rectangle per axial section (HP end, turn sections, BP
    end), then cuts or fragments in the cooling slits, and optionally
    wraps the result in a surrounding air rectangle.

    Parameters
    ----------
    Bitter : python_magnetgeo.Bitter.Bitter
        Bitter plate geometry to build.
    AirData : tuple of float
        ``(infty_Rratio, infty_Zratio)`` air domain ratios; pass an empty
        tuple to skip air domain generation.
    thickslit : bool, optional
        If True, model cooling slits as fully meshed annular regions cut
        out of the conductor; if False, model them as zero-width crack
        lines (fragmented in, not cut out).
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    tuple
        ``(gmsh_ids, gmsh_cracks, Air_data)``: ``gmsh_ids`` is the list
        of conductor surface tags (or, with cooling slits, a list of tag
        lists per fragment), ``gmsh_cracks`` is the list of crack/slit
        curve tags (empty when ``thickslit`` is True), and ``Air_data``
        is ``(air_tag, dr_air, z0_air, dz_air)`` if an air domain was
        created, else an empty tuple.
    """
    print(f"gmsh_ids: Bitter={Bitter.name}, thickslit={thickslit}")

    gmsh_ids = []
    gmsh_cracks = []

    coolingslit = False
    if Bitter.coolingslits is not None:
        coolingslit = True

    x = Bitter.r[0]
    dr = Bitter.r[1] - Bitter.r[0]
    y = -Bitter.modelaxi.h
    # print("y=", y)
    tol = 1e-10

    # HP
    if abs(y - Bitter.z[0]) >= tol:
        _id = gmsh.model.occ.addRectangle(x, Bitter.z[0], 0, dr, abs(y - Bitter.z[0]))
        gmsh_ids.append(_id)

    # Sections
    for i, (n, pitch) in enumerate(zip(Bitter.modelaxi.turns, Bitter.modelaxi.pitch)):
        dz = n * pitch
        _id = gmsh.model.occ.addRectangle(x, y, 0, dr, dz)
        gmsh_ids.append(_id)
        y += dz
        # print("(n=", n, " pitch=", pitch, ")dz=", dz, " gmsh_ids=", gmsh_ids, " y=", y)

    # BP
    if abs(y - Bitter.z[1]) >= tol:
        # print("abs(y - Bitter.z[1])=", abs(y - Bitter.z[1]))
        _id = gmsh.model.occ.addRectangle(x, y, 0, dr, abs(y - Bitter.z[1]))
        gmsh_ids.append(_id)
    gmsh.model.occ.synchronize()

    # Cooling Channels
    if coolingslit:
        m = None
        ngmsh_ids = []
        ngmsh_cracks = []
        # slit surfaces, removed from the conductor ids below: thickslit only
        gmsh_slits = []

        if not thickslit:
            for i, slit in enumerate(Bitter.coolingslits):
                x = float(slit.r)
                pt1 = gmsh.model.occ.addPoint(x, Bitter.z[0], 0)
                pt2 = gmsh.model.occ.addPoint(x, Bitter.z[1], 0)
                _id = gmsh.model.occ.addLine(pt1, pt2)
                gmsh_cracks.append(_id)

            domain = [(2, i) for i in gmsh_ids]
            cuts = [(1, i) for i in gmsh_cracks]
            _o, m = gmsh.model.occ.fragment(domain, cuts)
            gmsh.model.occ.synchronize()

        else:
            gmsh_tierod = []

            for i, slit in enumerate(Bitter.coolingslits):
                # eps: thickness of annular ring equivalent to n * coolingslit surface
                x = slit.r
                eps = Bitter.equivalent_eps(i)
                print(f"slit[{i}]: eps={eps}")

                _id = gmsh.model.occ.addRectangle(
                    x - eps / 2.0, Bitter.z[0], 0, eps, abs(Bitter.z[1] - Bitter.z[0])
                )
                gmsh_slits.append(_id)
            print(f"gmsh_slits {len(gmsh_slits)}=", gmsh_slits)

            _o, m = gmsh.model.occ.cut(
                [(2, _id) for _id in gmsh_ids],
                [(2, _id) for _id in gmsh_slits + gmsh_tierod],
                removeObject=True,
                removeTool=True,
            )
            gmsh.model.occ.synchronize()

        for j, entries in enumerate(m):
            _ids = []
            _cracks = []
            for dim, tag in entries:
                if dim == 2:
                    _ids.append(tag)
                if dim == 1:
                    _cracks.append(tag)
            if _ids and _ids not in [[_id] for _id in gmsh_slits]:
                ngmsh_ids.append(_ids)
            if _cracks:
                ngmsh_cracks.append(_cracks)

        # print(f'Bitter/gmsh_bcs: ngmsh_ids={ngmsh_ids}, ngmsh_cracks: {ngmsh_cracks}')
        gmsh_ids = ngmsh_ids
        gmsh_cracks = ngmsh_cracks
        # print(f'Bitter/gmsh_id: gmsh_ids={gmsh_ids}, gmsh_cracks: {gmsh_cracks}')

    if debug:
        print(f"gmsh_ids: {gmsh_ids}, gmsh_cracks: {gmsh_cracks}")

    # Now create air
    Air_data = ()
    if AirData:
        from .Air import gmsh_air

        (r0_air, z0_air, dr_air, dz_air) = gmsh_air(Bitter, AirData)
        _id = gmsh.model.occ.addRectangle(r0_air, z0_air, 0, dr_air, dz_air)

        _ov, _ovv = gmsh.model.occ.fragment([(2, _id)], [(2, i) for i in flatten(gmsh_ids)])
        gmsh.model.occ.synchronize()
        Air_data = (_id, dr_air, z0_air, dz_air)

    print("total gmsh_ids=", gmsh_ids, len(gmsh_ids))
    return (gmsh_ids, gmsh_cracks, Air_data)


def gmsh_bcs(
    Bitter: Bitter,
    mname: str,
    ids: tuple,
    thickslit: bool = False,
    debug: bool = False,
) -> dict:
    """Create physical groups for boundary conditions on a Bitter plate.

    Parameters
    ----------
    Bitter : python_magnetgeo.Bitter.Bitter
        Bitter plate geometry.
    mname : str
        Name prefix for boundary condition names.
    ids : tuple
        ``(gmsh_ids, gmsh_cracks, Air_data)`` as returned by
        :func:`gmsh_ids`.
    thickslit : bool, optional
        Whether cooling slits were modeled with thickness (must match
        the value passed to :func:`gmsh_ids`).
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    dict
        Mapping of boundary condition / physical group name (conductor
        regions, ``HP``, ``BP``, ``Slit<i>``, and ``Air``/``ZAxis``/
        ``Infty`` if an air domain is present) to its Gmsh physical tag.

    Raises
    ------
    ValueError
        If the number of flattened conductor ids does not match the
        number of physical names from ``Bitter.get_names()``.
    """

    defs = {}
    (B_ids, Cracks_ids, Air_data) = ids
    print(
        f"gmsh_bcs: Bitter={Bitter.name}, mname={mname}, thickslit={thickslit}, Air_data={Air_data}"
    )

    psnames = Bitter.get_names(mname, is2D=True, verbose=debug)
    print(f"Bitter: psnames={psnames} ({len(psnames)}), B_ids={len(flatten(B_ids))}")
    print(f"Bitter: B_ids={B_ids}))")
    if len(flatten(B_ids)) != len(psnames):
        raise ValueError(
            f"Bitter/gmsh_bcs {Bitter.name}: trouble with psnames"
            f" (expected {len(psnames)} got {len(flatten(B_ids))})"
        )
    print(f"Bitter: mname={mname}, psnames={psnames}")
    prefix = ""
    if mname:
        prefix = f"{mname}_"

    # set physical name
    if not psnames:
        psnames.append(f"{mname}_B0_S0")

    num = 0
    for i, id in enumerate(B_ids):
        if isinstance(id, int):
            ps = gmsh.model.addPhysicalGroup(2, [id])
        else:
            ps = gmsh.model.addPhysicalGroup(2, id)

        print(f"i={i}, id={id}, num={num}, {psnames[num]}", flush=True)
        psname = re.sub(r"_S\d+", "", psnames[num])
        print(
            f"Bitter[{i}]: id={id}, mname={mname}, psnames[{num}]={psnames[num]}, psname={psname} / {len(B_ids)}",
            flush=True,
        )
        gmsh.model.setPhysicalName(2, ps, psname)
        defs[psname] = ps

        if isinstance(id, int):
            num += 1
        else:
            num += len(id)

    # get BC ids
    gmsh.option.setNumber("Geometry.OCCBoundsUseStl", 1)

    bcs_defs: dict[str, list[float] | list[list[float]]] = {
        f"{prefix}HP": [Bitter.r[0], Bitter.z[0], Bitter.r[-1], Bitter.z[0]],
        f"{prefix}BP": [Bitter.r[0], Bitter.z[-1], Bitter.r[-1], Bitter.z[-1]],
    }

    n_slits = 0
    if Bitter.coolingslits is not None:
        n_slits = len(Bitter.coolingslits)

    bcs_defs[f"{prefix}Slit0"] = [Bitter.r[0], Bitter.z[0], Bitter.r[0], Bitter.z[1]]

    # Cooling Channels
    if Bitter.coolingslits is not None:
        print(f"Cracks_ids={Cracks_ids}")
        if len(Cracks_ids) > 0:
            for i, id in enumerate(Cracks_ids):
                print(f"Slit{i+1}: {id}")
                if isinstance(id, int):
                    ps = gmsh.model.addPhysicalGroup(1, [id])
                else:
                    ps = gmsh.model.addPhysicalGroup(1, id)
                psname = f"{prefix}Slit{i+1}"
                gmsh.model.setPhysicalName(1, ps, psname)
                defs[psname] = ps
        else:
            for i, slit in enumerate(Bitter.coolingslits):
                x = slit.r
                eps = Bitter.equivalent_eps(i)

                # Add Slit on both side
                # if i != 0:
                #    sname = f"{prefix}Slit{i+1}"
                #    bcs_defs[sname] = [
                #        [x - eps / 2.0, Bitter.z[0], x + eps / 2.0, Bitter.z[1]]
                #    ]
                #    print(f"add {sname} to bcs_defs", flush=True)
                # else:
                sname = f"{prefix}Slit{i+1}"
                bcs_defs[sname] = [
                    [x - eps / 2.0, Bitter.z[0], x, Bitter.z[1]],
                    [x, Bitter.z[0], x + eps / 2.0, Bitter.z[1]],
                ]
                print(f"add {sname} to bcs_defs", flush=True)

    bcs_defs[f"{prefix}Slit{n_slits+1}"] = [
        Bitter.r[1],
        Bitter.z[0],
        Bitter.r[1],
        Bitter.z[1],
    ]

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

    for key, values in bcs_defs.items():
        print(f"create_bcs({key}, values={values})", flush=True)
        defs[key] = create_bcs(key, values, 1)

    return defs
