"""2D axisymmetric CAD generation for a detailed HTS insert structure.

Builds Gmsh geometry for a :class:`~python_magnetgeo.SupraStructure.HTSInsert`
at the requested :class:`~python_magnetgeo.enums.DetailLevel`, from a
single rectangle (``NONE``/``DBLPANCAKE``) down to individual tapes and
their surrounding mandrin/isolation regions (``PANCAKE``/``TAPE``).
"""

from __future__ import annotations

import gmsh
from python_magnetgeo.enums import DetailLevel
from python_magnetgeo.hts.dblpancake import dblpancake
from python_magnetgeo.hts.isolation import isolation
from python_magnetgeo.hts.pancake import pancake
from python_magnetgeo.hts.tape import tape
from python_magnetgeo.SupraStructure import HTSInsert

from ..logging_config import get_logger
from ..utils.lists import flatten

logger = get_logger(__name__)


def tape_ids(tape: tape, x0: float, y0: float, detail: DetailLevel) -> list:
    """Create the Gmsh geometry for a single HTS tape and its insulation.

    Parameters
    ----------
    tape : python_magnetgeo.hts.tape.tape
        Tape geometry (width ``w``, height ``h``, insulation thickness
        ``e``).
    x0 : float
        Radial coordinate [mm] of the tape's lower-left corner.
    y0 : float
        Axial coordinate [mm] of the tape's lower-left corner.
    detail : DetailLevel
        Unused in this function; kept for interface consistency with the
        other ``*_ids`` functions.

    Returns
    -------
    list of int
        ``[tape_tag, insulation_tag]`` Gmsh surface tags.
    """

    _tape = gmsh.model.occ.addRectangle(x0, y0, 0, tape.w, tape.h)
    _e = gmsh.model.occ.addRectangle(x0 + tape.w, y0, 0, tape.e, tape.h)

    return [_tape, _e]


def pancake_ids(pancake: pancake, x0: float, y0: float, detail: DetailLevel) -> int | list:
    """Create the Gmsh geometry for a pancake (mandrin plus wound tapes).

    Parameters
    ----------
    pancake : python_magnetgeo.hts.pancake.pancake
        Pancake geometry (``r0``, mandrin width, number of turns ``n``,
        and its ``tape``).
    x0 : float
        Radial coordinate [mm] of the pancake's lower-left corner.
    y0 : float
        Axial coordinate [mm] of the pancake's lower-left corner.
    detail : DetailLevel
        If ``DetailLevel.PANCAKE``, the pancake is built as a single
        rectangle; otherwise (``TAPE``) it is built turn-by-turn via
        :func:`tape_ids`.

    Returns
    -------
    int or list
        A single Gmsh surface tag when ``detail`` is
        ``DetailLevel.PANCAKE``; otherwise
        ``[mandrin_tag, [tape_ids, ...]]`` where each ``tape_ids`` is the
        ``[tape_tag, insulation_tag]`` pair from :func:`tape_ids`.
    """
    # print("gmsh/pancake")

    # TODO return either pancake as a whole or detailed
    if detail == DetailLevel.PANCAKE:
        _id = gmsh.model.occ.addRectangle(pancake.getR0(), y0, 0, pancake.getW(), pancake.getH())
        return _id
    else:
        _mandrin = gmsh.model.occ.addRectangle(
            pancake.r0 - pancake.mandrin, y0, 0, pancake.mandrin, pancake.getH()
        )
        # print("pancake/gmsh: create mandrin {_mandrin}")
        x0 = pancake.r0
        t_ids = []
        for i in range(pancake.n):
            tape_id = tape_ids(pancake.tape, x0, y0, detail)
            x0 = x0 + pancake.tape.getW()
            t_ids.append(tape_id)

        # gmsh.model.occ.synchronize()
        return [_mandrin, t_ids]


def isolation_ids(isolation: isolation, x0: float, y0: float, detail: str):
    """Create the Gmsh geometry for an isolation (inter-pancake insulation) layer.

    Parameters
    ----------
    isolation : python_magnetgeo.hts.isolation.isolation
        Isolation layer geometry (``r0``, width, height).
    x0 : float
        Radial coordinate [mm] of the isolation's lower-left corner.
    y0 : float
        Axial coordinate [mm] of the isolation's lower-left corner.
    detail : DetailLevel
        Unused in this function; kept for interface consistency with the
        other ``*_ids`` functions.

    Returns
    -------
    int
        Gmsh surface tag of the isolation region.
    """

    _id = gmsh.model.occ.addRectangle(isolation.r0, y0, 0, isolation.getW(), isolation.getH())
    return _id


def dblpancake_ids(dblpancake: dblpancake, x0: float, y0: float, detail: DetailLevel):
    """Create the Gmsh geometry for a double-pancake (two pancakes plus isolation).

    Parameters
    ----------
    dblpancake : python_magnetgeo.hts.dblpancake.dblpancake
        Double-pancake geometry, holding one ``pancake`` and one
        ``isolation`` layer between its two windings.
    x0 : float
        Radial coordinate [mm] of the double-pancake's lower-left corner.
    y0 : float
        Axial coordinate [mm] of the double-pancake's lower-left corner.
    detail : DetailLevel
        If ``DetailLevel.DBLPANCAKE``, built as a single rectangle;
        otherwise (``PANCAKE``/``TAPE``) built from two
        :func:`pancake_ids` calls separated by an
        :func:`isolation_ids` layer.

    Returns
    -------
    int or list
        A single Gmsh surface tag when ``detail`` is
        ``DetailLevel.DBLPANCAKE``; otherwise
        ``[[pancake0_ids, pancake1_ids], isolation_tag]``.
    """

    if detail == DetailLevel.DBLPANCAKE:
        _id = gmsh.model.occ.addRectangle(
            dblpancake.getR0(), y0, 0, dblpancake.getW(), dblpancake.getH()
        )
        return _id
    else:
        p_ids = []

        _id = pancake_ids(dblpancake.pancake, x0, y0, detail)
        p_ids.append(_id)

        y0 += dblpancake.pancake.getH()
        _isolation_id = isolation_ids(dblpancake.isolation, x0, y0, detail)

        y0 += dblpancake.isolation.getH()
        _id = pancake_ids(dblpancake.pancake, x0, y0, detail)
        p_ids.append(_id)

        # gmsh.model.occ.synchronize()
        return [p_ids, _isolation_id]


def insert_ids(HTSInsert: HTSInsert, detail: DetailLevel, AirData: tuple = (), debug: bool = False):
    """Create the Gmsh CAD geometry for an HTS insert at a given detail level.

    At ``DetailLevel.NONE``, builds a single rectangle. Otherwise builds
    each double-pancake and inter-pancake isolation via
    :func:`dblpancake_ids`/:func:`isolation_ids`, then fragments
    neighboring double-pancakes with their isolation layers so the mesh
    is conformal across region boundaries. In both cases, optionally
    wraps the result in a surrounding air rectangle.

    Parameters
    ----------
    HTSInsert : python_magnetgeo.SupraStructure.HTSInsert
        HTS insert geometry (``r0``, ``r1``, ``z0``, list of
        ``dblpancakes`` and ``isolations``).
    detail : DetailLevel
        Level of geometric detail to build.
    AirData : tuple of float, optional
        ``(infty_Rratio, infty_Zratio)`` air domain ratios; pass an empty
        tuple (the default) to skip air domain generation.
    debug : bool, optional
        Enable verbose fragment-progress output.

    Returns
    -------
    tuple
        ``(id, Air_data)`` at ``DetailLevel.NONE``, where ``id`` is the
        single Gmsh surface tag; ``([dp_ids, i_ids], Air_data)``
        otherwise, where ``dp_ids``/``i_ids`` are the lists of
        double-pancake/isolation ids from :func:`dblpancake_ids`/
        :func:`isolation_ids`. ``Air_data`` is
        ``(air_tag, dr_air, z0_air, dz_air)`` if an air domain was
        created, else an empty tuple.
    """
    print(f"insert_ids: HTSInsert={HTSInsert}, detail={detail}")

    x0 = HTSInsert.r0
    y0 = HTSInsert.z0 - HTSInsert.getH() / 2.0
    n_dp = len(HTSInsert.dblpancakes)

    if detail == DetailLevel.NONE:
        id = gmsh.model.occ.addRectangle(
            HTSInsert.r0, y0, 0, (HTSInsert.r1 - HTSInsert.r0), HTSInsert.getH()
        )

        # Now create air
        Air_data = ()
        if AirData:
            r0_air = 0
            dr_air = (HTSInsert.r1 - HTSInsert.r0) * AirData[0]
            z0_air = y0 * AirData[1]
            dz_air = (2 * abs(y0)) * AirData[1]

            A_id = gmsh.model.occ.addRectangle(r0_air, z0_air, 0, dr_air, dz_air)
            _ov, _ovv = gmsh.model.occ.fragment([(2, A_id)], [(2, id)])
            gmsh.model.occ.synchronize()

            Air_data = (A_id, dr_air, z0_air, dz_air)

        return (id, Air_data)

    else:
        dp_ids = []
        i_ids = []

        for i, dp in enumerate(HTSInsert.dblpancakes):
            dp_id = dblpancake_ids(dp, x0, y0, detail)
            dp_ids.append(dp_id)
            y0 += dp.getH()
            if i != n_dp - 1:
                _id = isolation_ids(HTSInsert.isolations[i], x0, y0, detail)
                y0 += HTSInsert.isolations[i].getH()
                i_ids.append(_id)

        # for i,ids in enumerate(i_ids):
        #    print(f"i_ids[{i}]={ids}")

        # Perform BooleanFragment
        # print(f"Create BooleanFragments (detail={detail})")
        for j, dp in enumerate(dp_ids):
            print(f"HTSInsert gmsh: dp[{j}]")
            if isinstance(dp, list):
                for p in dp:
                    if debug:
                        print(f"HTSInsert gmsh: dp[{j}] type(p)={type(p)}")
                    if isinstance(p, list):
                        if debug:
                            print(
                                f"HTSInsert gmsh: dp[{j}] len(p)={len(p)}, type(p[0])={type(p[0])}, len(p)={len(p)}, dp[-1]={dp[-1]}"
                            )
                        if len(p) == 2 and isinstance(p[0], int):
                            # detail == pancake
                            # print(
                            #    f"HTSInsert gmsh: dp[{j}] len(p)={len(p)}, p={p}, i_ids={len(i_ids)}"
                            # )

                            if j >= 1:
                                _ov, _ovv = gmsh.model.occ.fragment([(2, p[0])], [(2, i_ids[j - 1])])
                                gmsh.model.occ.synchronize()
                            if j < n_dp - 1:
                                _ov, _ovv = gmsh.model.occ.fragment([(2, p[1])], [(2, i_ids[j])])
                                gmsh.model.occ.synchronize()
                            _ov, _ovv = gmsh.model.occ.fragment([(2, dp[-1])], [(2, p[0]), (2, p[1])])
                            gmsh.model.occ.synchronize()

                        else:
                            # detail == tape
                            # p = [ mandrin, [[SC, duromag], [SC, duromag], ...] ]
                            if debug:
                                print(
                                    f"HTSInsert gmsh: dp[{j}] len(p)={len(p)}, type(p[0])={type(p[0])}"
                                )
                            flat_p0 = flatten(p[0])
                            # print(f"flatten p0: {len(flat_p0)}")
                            flat_p1 = flatten(p[1])
                            # print(f"flatten p1: {len(flat_p1)}")
                            start = 0
                            end = len(flat_p0)
                            step = 10
                            if j >= 1:
                                for k in range(start, end, step):
                                    x = k
                                    # print(
                                    #     f"ids/chunk[j={j}, x={x}, x+step={x+step}]: flat_p0"
                                    # )
                                    _ov, _ovv = gmsh.model.occ.fragment(
                                        [(2, i_ids[j - 1])],
                                        [(2, tag) for tag in flat_p0[x : x + step]],
                                    )
                                    gmsh.model.occ.synchronize()

                            start = 0
                            end = len(flat_p1)
                            step = 10
                            if j < n_dp - 1:
                                for k in range(start, end, step):
                                    x = k
                                    # print(
                                    #     f"ids/chunk[j={j}, x={x}, x+step={x+step}]: flat_p1"
                                    # )
                                    _ov, _ovv = gmsh.model.occ.fragment(
                                        [(2, i_ids[j])],
                                        [(2, tag) for tag in flat_p1[x : x + step]],
                                    )
                                    gmsh.model.occ.synchronize()
                            for k in range(start, end, step):
                                x = k
                                # print(
                                #     f"dp/chunk[j={j}, x={x}, x+step={x+step}]: flat_p1"
                                # )
                                _ov, _ovv = gmsh.model.occ.fragment(
                                    [(2, dp[-1])],
                                    [(2, tag) for tag in flat_p1]
                                    + [(2, tag) for tag in flat_p1[x : x + step]],
                                )
                                gmsh.model.occ.synchronize()

            else:
                # detail == dblpancake
                if j >= 1:
                    _ov, _ovv = gmsh.model.occ.fragment([(2, dp)], [(2, i_ids[j - 1])])
                    gmsh.model.occ.synchronize()
                if j < n_dp - 1:
                    _ov, _ovv = gmsh.model.occ.fragment([(2, dp)], [(2, i_ids[j])])
                    gmsh.model.occ.synchronize()

        # Now create air
        Air_data = ()
        if AirData:
            print("HTSInsert gmsh: create air")
            y0 = HTSInsert.z0 - HTSInsert.getH() / 2.0  # need to force y0 to init value
            r0_air = 0
            dr_air = HTSInsert.r1 * AirData[0]
            z0_air = y0 * AirData[1]
            dz_air = (2 * abs(y0)) * AirData[1]
            _id = gmsh.model.occ.addRectangle(r0_air, z0_air, 0, dr_air, dz_air)

            # TODO fragment _id with dp_ids, i_ids
            for j, i_dp in enumerate(i_ids):
                _ov, _ovv = gmsh.model.occ.fragment([(2, _id)], [(2, i_dp)])
                gmsh.model.occ.synchronize()

            for j, dp in enumerate(dp_ids):
                # dp = [ [p0, p1], isolation ]
                print(f"HTSInsert with Air: dp[{j}] detail={detail}")
                if isinstance(dp, list):
                    # detail == pancake|tape
                    print(f"HTSInsert with Air: dp[{j}] len={len(dp)}")
                    flat_dp = flatten(dp)
                    start = 0
                    end = len(flat_dp)
                    step = 10
                    for k in range(start, end, step):
                        x = k
                        print(f"chunk[j={j}, x={x}, x+step={x+step}]: flat_dp")
                        _ov, _ovv = gmsh.model.occ.fragment(
                            [(2, _id)], [(2, tag) for tag in flat_dp[x : x + step]]
                        )
                        gmsh.model.occ.synchronize()
                else:
                    # detail == dblpancake
                    print(f"HTSInsert with Air: dp[{j}] dp={dp}")
                    _ov, _ovv = gmsh.model.occ.fragment([(2, _id)], [(2, dp)])
                    gmsh.model.occ.synchronize()
                    # ov, ovv = gmsh.model.occ.fragment([(2, _id)], [(2, i) for i in i_ids])

            # print("dp_ids:", dp_ids)
            # print("i_ids:", i_ids)
            Air_data = (_id, dr_air, z0_air, dz_air)

        print("insert_ids: done")
        return ([dp_ids, i_ids], Air_data)


def insert_bcs(
    HTSInsert: HTSInsert, name: str, detail: DetailLevel, ids: tuple, debug: bool = False
):
    """Create physical groups for boundary conditions on an HTS insert.

    Mirrors the structure built by :func:`insert_ids`: at
    ``DetailLevel.NONE`` creates a single physical surface plus
    ``HP``/``BP``/``rInt``/``rExt`` boundary conditions; otherwise
    creates one physical surface per double-pancake/isolation/pancake/
    tape/mandrin region (depending on ``detail``) plus matching
    ``rInt``/``rExt`` radial boundary conditions at each axial level.
    Adds ``Air``/``ZAxis``/``Infty`` if an air domain is present.

    Parameters
    ----------
    HTSInsert : python_magnetgeo.SupraStructure.HTSInsert
        HTS insert geometry.
    name : str
        Name prefix for physical group names.
    detail : DetailLevel
        Level of geometric detail, matching the value passed to
        :func:`insert_ids`.
    ids : tuple
        ``(gmsh_ids, Air_data)`` as returned by :func:`insert_ids`.
    debug : bool, optional
        Enable debug output.

    Returns
    -------
    dict
        Mapping of physical group name to its Gmsh physical tag.
    """
    print(f"insert_bcs: HTSInsert={HTSInsert}, name{name}, detail={detail}")

    defs = {}
    bcs_defs = {}
    (gmsh_ids, Air_data) = ids

    prefix = ""
    if name:
        prefix = f"{name}_"
    # print("Set Physical Volumes")
    if isinstance(gmsh_ids, list):
        dp_ids = gmsh_ids[0]
        i_ids = gmsh_ids[1]
        for i, isol in enumerate(i_ids):
            ps = gmsh.model.addPhysicalGroup(2, [isol])
            gmsh.model.setPhysicalName(2, ps, f"{prefix}i{i}")
            defs[f"{prefix}i_dp{i}"] = ps
        for i, dp in enumerate(dp_ids):
            # print(f"dp[{i}] = {dp}")
            if detail == DetailLevel.DBLPANCAKE:
                ps = gmsh.model.addPhysicalGroup(2, [dp])
                gmsh.model.setPhysicalName(2, ps, f"{prefix}dp{i}")
                defs[f"{prefix}dp{i}"] = ps
            elif detail == DetailLevel.PANCAKE:
                # print("dp:", dp)
                ps = gmsh.model.addPhysicalGroup(2, [dp[0][0]])
                gmsh.model.setPhysicalName(2, ps, f"{prefix}p0_dp{i}")
                defs[f"{prefix}p0_dp{i}"] = ps
                ps = gmsh.model.addPhysicalGroup(2, [dp[0][1]])
                gmsh.model.setPhysicalName(2, ps, f"{prefix}p1_dp{i}")
                defs[f"{prefix}p1_dp{i}"] = ps
                ps = gmsh.model.addPhysicalGroup(2, [dp[1]])
                gmsh.model.setPhysicalName(2, ps, f"{prefix}i_dp{i}")
                defs[f"{prefix}i_p{i}"] = ps
            elif detail == DetailLevel.TAPE:
                # print("HTSInsert/gsmh_bcs (tape):", dp)
                ps = gmsh.model.addPhysicalGroup(2, [dp[1]])
                gmsh.model.setPhysicalName(2, ps, f"{prefix}i_dp{i}")
                defs[f"{prefix}i_p{i}"] = ps
                for t in dp[0][0]:
                    # print("p0:", t)
                    if isinstance(t, list):
                        for sc_idx, t_id in enumerate(t):
                            ps = gmsh.model.addPhysicalGroup(2, [t_id[0]])
                            gmsh.model.setPhysicalName(2, ps, f"{prefix}sc{sc_idx}_p0_dp{i}")
                            defs[f"{prefix}sc{sc_idx}_p0_dp{i}"] = ps
                            ps = gmsh.model.addPhysicalGroup(2, [t_id[1]])
                            gmsh.model.setPhysicalName(2, ps, f"{prefix}du{sc_idx}_p0_dp{i}")
                            defs[f"{prefix}du{sc_idx}_p0_dp{i}"] = ps
                    else:
                        ps = gmsh.model.addPhysicalGroup(2, [t])
                        gmsh.model.setPhysicalName(2, ps, f"{prefix}mandrin_p0_dp{i}")
                        defs[f"{prefix}mandrin_p0_dp{i}"] = ps
                        # print(f"HTSInsert/gmsh_bcs: mandrin {t}: {ps}")
                for t in dp[0][1]:
                    # print("p1:", t)
                    if isinstance(t, list):
                        for sc_idx, t_id in enumerate(t):
                            ps = gmsh.model.addPhysicalGroup(2, [t_id[0]])
                            gmsh.model.setPhysicalName(2, ps, f"{prefix}sc{sc_idx}_p1_dp{i}")
                            defs[f"{prefix}sc{sc_idx}_p1_dp{i}"] = ps
                            ps = gmsh.model.addPhysicalGroup(2, [t_id[1]])
                            gmsh.model.setPhysicalName(2, ps, f"{prefix}du{sc_idx}_p1_dp{i}")
                            defs[f"{prefix}du{sc_idx}_p1_dp{i}"] = ps
                    else:
                        ps = gmsh.model.addPhysicalGroup(2, [t])
                        gmsh.model.setPhysicalName(2, ps, f"{prefix}mandrin_p{1}_dp{i}")
                        defs[f"{prefix}mandrin_p1_dp{i}"] = ps
                        # print(f"HTSInsert/gmsh_bcs: mandrin {t}: {ps}")
    else:
        ps = gmsh.model.addPhysicalGroup(2, [gmsh_ids])
        gmsh.model.setPhysicalName(2, ps, f"{name}")

    # TODO set lc charact on Domains
    # TODO retreive BCs group for Rint, Rext, Top, Bottom

    print("TODO: Set Physical Surfaces")
    # Select the corner point by searching for it geometrically:
    gmsh.option.setNumber("Geometry.OCCBoundsUseStl", 1)

    if isinstance(gmsh_ids, list):
        dp_ids = gmsh_ids[0]
        i_ids = gmsh_ids[1]
        z = HTSInsert.z1
        for i, isol in enumerate(i_ids):
            z += HTSInsert.dblpancakes[i].getH()

        n_dp = len(HTSInsert.dblpancakes)
        z = HTSInsert.z1
        for i, dp in enumerate(dp_ids):
            # print(f"dp[{i}] = {dp}")
            dp = HTSInsert.dblpancakes[i]
            isolant = HTSInsert.isolations[i]
            if detail == DetailLevel.DBLPANCAKE:
                bcs_defs[f"{prefix}dp{i}_rInt"] = [
                    dp.getR0(),
                    z,
                    dp.getR0(),
                    z + dp.getH(),
                ]

                bcs_defs[f"{prefix}dp{i}_rExt"] = [
                    dp.getR1(),
                    z,
                    dp.getR1(),
                    z + dp.getH(),
                ]
                # not yet z += dp.getH()
            elif detail == DetailLevel.PANCAKE:
                # print("dp:", dp)
                p = dp.pancake
                dp_i = dp.isolation
                bcs_defs[f"{prefix}p0_dp{i}_rInt"] = [
                    p.getR0(),
                    z,
                    p.getR0(),
                    (z + p.getH()),
                ]

                bcs_defs[f"{prefix}p0_dp{i}_rExt"] = [
                    p.getR1(),
                    z,
                    p.getR1(),
                    (z + p.getH() + isolant.getH()),
                ]

                z += p.getH()

                bcs_defs[f"{prefix}i_dp{i}_rInt"] = [
                    p.getR0(),
                    (z),
                    p.getR0(),
                    (z + dp_i.getH()),
                ]

                bcs_defs[f"{prefix}i_dp{i}_rExt"] = [
                    p.getR1(),
                    (z),
                    p.getR1(),
                    (z + dp_i.getW()),
                ]
                z += dp_i.getH()

                bcs_defs[f"{prefix}p1_dp{i}_rInt"] = [p.getR0(), (z), p.getR0(), (z)]

                bcs_defs[f"{prefix}p1_dp{i}_rExt"] = [
                    p.getR1(),
                    z,
                    p.getR1(),
                    (z + dp_i.getH()),
                ]

            elif detail == DetailLevel.TAPE:
                # print("HTSInsert/gsmh_bcs (tape):", dp)
                p = dp.pancake
                dp_i = dp.isolation
                tape = dp.pancake.tape
                r0 = p.getR0()
                for sc_idx in range(p.getN()):
                    bcs_defs[f"{prefix}sc{sc_idx}_p0_dp{i}_rInt"] = [
                        r0,
                        z,
                        r0,
                        (z + tape.getH()),
                    ]

                    bcs_defs[f"{prefix}sc{sc_idx}_p0_dp{i}_rExt"] = [
                        r0 + tape.getW_Sc(),
                        z,
                        r0 + tape.getW_Sc(),
                        (z + tape.getH()),
                    ]
                    r0 += tape.getW()

                bcs_defs[f"{prefix}mandrin_p0_dp{i}_rInt"] = [
                    p.getMandrin(),
                    z,
                    p.getMandrin(),
                    z + p.getH(),
                ]
                z += tape.getH()

                # add isolant here
                bcs_defs[f"{prefix}i_dp{i}_rInt"] = [
                    dp_i.getR0(),
                    z,
                    dp_i.getR0(),
                    (z + dp_i.getH()),
                ]

                bcs_defs[f"{prefix}i_dp{i}_rExt"] = [
                    dp_i.getR0() + dp_i.getW(),
                    z,
                    dp_i,
                    z + dp_i.getH(),
                ]
                z += dp_i.getH()

                r0 = p.getR0()
                for sc_idx in range(p.getN()):
                    bcs_defs[f"{prefix}sc{sc_idx}_p1_dp{i}_rInt"] = [
                        r0,
                        z,
                        r0,
                        z + tape.getH(),
                    ]

                    bcs_defs[f"{prefix}sc{sc_idx}_p1_dp{i}_rExt"] = [
                        r0 + tape.getW_Sc(),
                        z,
                        r0 + tape.getW_Sc(),
                        z + tape.getH(),
                    ]
                    r0 += tape.getW()

                bcs_defs[f"{prefix}mandrin_p1_dp{i}_rInt"] = [
                    p.getMandrin(),
                    z,
                    p.getMandrin(),
                    z + p.getH(),
                ]

            # update z
            z += dp.getH()
            if i < n_dp - 1:
                isolant = HTSInsert.isolations[i]
                bcs_defs[f"{prefix}i_dp{i}_rInt"] = [
                    isolant.getR0(),
                    z,
                    isolant.getR0(),
                    (z + isolant.getH()),
                ]

                bcs_defs[f"{prefix}i_dp{i}_rExt"] = [
                    isolant.getR0() + isolant.getW(),
                    z,
                    HTSInsert.getR1(),
                    (z + isolant.getH()),
                ]
                z += isolant.getW()
    else:
        bcs_defs[f"{prefix}HP"] = [
            HTSInsert.getR0(),
            (HTSInsert.z0 - HTSInsert.getH() / 2.0),
            HTSInsert.getR1(),
            (HTSInsert.z0 - HTSInsert.getH() / 2.0),
        ]

        bcs_defs[f"{prefix}BP"] = [
            HTSInsert.getR0(),
            (HTSInsert.z0 + HTSInsert.getH() / 2.0),
            HTSInsert.getR1(),
            (HTSInsert.z0 + HTSInsert.getH() / 2.0),
        ]

        bcs_defs[f"{prefix}rInt"] = [
            HTSInsert.getR0(),
            (HTSInsert.z0 - HTSInsert.getH() / 2.0),
            HTSInsert.getR0(),
            (HTSInsert.z0 + HTSInsert.getH() / 2.0),
        ]

        bcs_defs[f"{prefix}rExt"] = [
            HTSInsert.getR1(),
            (HTSInsert.z0 - HTSInsert.getH() / 2.0),
            HTSInsert.getR1(),
            (HTSInsert.z0 + HTSInsert.getH() / 2.0),
        ]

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

    print("insert_bcs: done")
    return defs
