"""2D sector CAD/mesh generation for a Bitter plate.

Builds a single angular sector of a Bitter plate in the (x, y) plane
(rather than the (r, z) axisymmetric projection used by
:mod:`~python_magnetgmsh.axi.Bitter`), with cooling slit and tie rod
holes cut out, for detailed thermal/flow analysis of one sector.
"""

import logging
import os
import sys

import gmsh
from python_magnetgeo.Contour2D import Contour2D

# Lazy loading import - automatically detects geometry type
from python_magnetgeo.utils import getObject
from python_magnetgeo.validation import ValidationError

from python_magnetgeo import (
    Bitter,
)  # For type checking only

from ..argparse_utils import (
    add_algo2d_arg,
    add_common_args,
    add_scaling_arg,
    add_show_arg,
    add_wd_arg,
)
from ..mesh.axi import MeshAlgo2D, get_allowed_algo
from ..utils.lists import flatten

logger = logging.getLogger(__name__)


# TieRod
def create_contour2d(x: float, y: float, contour2d: Contour2D):
    """Create a Gmsh curve loop for a 2D contour, centered at ``(x, y)``.

    Parameters
    ----------
    x : float
        X coordinate [mm] of the contour's reference point.
    y : float
        Y coordinate [mm] of the contour's reference point.
    contour2d : python_magnetgeo.Contour2D.Contour2D
        Contour definition. If ``contour2d.name`` starts with
        ``"circle"``, its diameter [mm] is parsed from the name (e.g.
        ``"circle-10mm"``); otherwise the contour is built from
        ``contour2d.points`` as a closed polyline.

    Returns
    -------
    int
        Gmsh curve loop tag.
    """

    _cl = None
    logger.debug(f"contour2d: {contour2d}, name={contour2d.name}, x={x}, y={y}")
    if contour2d.name.startswith("circle"):
        r = float(contour2d.name.split("-")[-1].replace("mm", "")) / 2.0
        curv = gmsh.model.occ.addCircle(x, y, 0, r)  # , angle1=, angle2 = )
        _cl = gmsh.model.occ.addCurveLoop([curv])
        logger.debug(f"create a circle: C({x},{y}), r={r}, _cl={_cl}, curv={curv}")
    else:
        curv = []
        points = []
        for i, pt in enumerate(contour2d.points):
            logger.debug(f"pt[{i}]: {pt}")
            points.append(gmsh.model.occ.addPoint(x + pt[0], pt[1], 0))
            logger.debug(f"addPoint({x + pt[0]}, {pt[1]})")
            if i >= 1:
                curv.append(gmsh.model.occ.addLine(points[i - 1], points[i]))
        curv.append(gmsh.model.occ.addLine(points[-1], points[0]))
        _cl = gmsh.model.occ.addCurveLoop(curv)
        logger.debug(f"create_contour2d: _cl={_cl}, {curv}")
        curv.clear()
        points.clear()
    return _cl


def gmsh2D_ids(Bitter: Bitter.Bitter, AirData: tuple, debug: bool = False) -> tuple:
    """Create the Gmsh 2D CAD geometry for one angular sector of a Bitter plate.

    Builds a ring sector spanning one tie-rod angular pitch (or a
    default of 1/32 turn if there is no tie rod), cuts out the tie rod
    and cooling slit holes repeated around the sector, and creates
    physical groups for the plate surface, each slit/tie rod boundary,
    the innermost/outermost slit boundaries (``slit0``/``slit<n+1>``),
    and the two straight sector edges (``V0``, ``V1``).

    Parameters
    ----------
    Bitter : python_magnetgeo.Bitter.Bitter
        Bitter plate geometry to build.
    AirData : tuple
        Unused in this function; kept for interface consistency with the
        ``.axi`` modules.
    debug : bool, optional
        Unused directly; kept for interface consistency (verbosity is
        controlled via the module logger).

    Returns
    -------
    tuple
        ``(surface_ids, radial_bc_ids, slit_bc_ids, tierod_bc_ids)``:
        ``surface_ids`` is a single-element list with the sector's
        surface tag; ``radial_bc_ids`` is the list of ``slit0``/
        ``slit<n+1>``/``V0``/``V1`` curve tags; ``slit_bc_ids`` and
        ``tierod_bc_ids`` are the flattened lists of curve tags for each
        cooling slit and tie rod hole boundary.
    """
    logger.info("Creating Bitter 2D geometry")

    from math import cos, pi, sin

    theta = 2 * pi / 32.0
    if Bitter.tierod:
        tierod = Bitter.tierod
        theta = 2 * pi / float(tierod.n)

    Origin = gmsh.model.occ.addPoint(0, 0, 0)

    # Bitter sector
    curv = []
    pt0_r0 = gmsh.model.occ.addPoint(
        Bitter.r[0] * cos(-theta / 2.0), Bitter.r[0] * sin(-theta / 2.0), 0
    )
    pt1_r0 = gmsh.model.occ.addPoint(
        Bitter.r[0] * cos(theta / 2.0), Bitter.r[0] * sin(theta / 2.0), 0
    )
    rint_id = gmsh.model.occ.addCircleArc(pt0_r0, Origin, pt1_r0)
    logger.debug(f"rint_id={rint_id}")
    curv.append(rint_id)

    pt0_r1 = gmsh.model.occ.addPoint(
        Bitter.r[1] * cos(-theta / 2.0), Bitter.r[1] * sin(-theta / 2.0), 0
    )
    pt1_r1 = gmsh.model.occ.addPoint(
        Bitter.r[1] * cos(theta / 2.0), Bitter.r[1] * sin(theta / 2.0), 0
    )
    curv.append(gmsh.model.occ.addLine(pt0_r0, pt0_r1))
    rext_id = gmsh.model.occ.addCircleArc(pt0_r1, Origin, pt1_r1)
    logger.debug(f"rext_id={rext_id}")
    curv.append(rext_id)
    curv.append(gmsh.model.occ.addLine(pt1_r1, pt1_r0))
    cl = gmsh.model.occ.addCurveLoop(curv)
    sector = gmsh.model.occ.addPlaneSurface([cl])
    logger.debug(f"Bitter sector: {cl} = {curv}")
    del curv

    holes = []
    names = []
    if Bitter.tierod:
        _ltierod = create_contour2d(tierod.r, 0, tierod.contour2d)
        logger.debug(f"_ltierod: {_ltierod}")
        tierod_id = gmsh.model.occ.addPlaneSurface([_ltierod])
        logger.debug(f"tierod_id: {tierod_id}")
        holes = [tierod_id]

    # CoolingSlits
    if Bitter.coolingslits:
        for j, slit in enumerate(Bitter.coolingslits):
            _names = []
            slit_info = f"slit[{j+1}]: nslits={slit.n}, r={slit.r}"
            if Bitter.tierod:
                slit_info += f", tierod={tierod.r}"
            logger.debug(slit_info)
            nslits = slit.n
            if Bitter.tierod and slit.r == tierod.r:
                nslits += tierod.n

            theta_s = 2 * pi / float(nslits)
            angle = slit.angle * pi / 180.0

            # create contour2d for slit
            _lc = create_contour2d(x=slit.r, y=0, contour2d=slit.contour2d)
            slit_id = gmsh.model.occ.addPlaneSurface([_lc])
            if angle != 0:
                gmsh.model.occ.rotate([(2, slit_id)], 0, 0, 0, 0, 0, 1, angle)
                logger.debug(f"slit[{j+1}][0]: rotate {angle} init")

            if Bitter.tierod and (slit.r == tierod.r and angle == 0):
                logger.debug("skip slit")
            else:
                holes.append(slit_id)
                _names.append(f"slit{j+1}_0")

            for n in range(1, nslits):
                if (
                    n * theta_s + angle <= theta / 2.0
                    or n * theta_s + angle >= 2 * pi - theta / 2.0
                ):
                    res = gmsh.model.occ.copy([(2, slit_id)])
                    # print(f"res={res}")
                    _id = res[0][1]
                    gmsh.model.occ.rotate([(2, _id)], 0, 0, 0, 0, 0, 1, n * theta_s)
                    holes.append(_id)
                    _names.append(f"slit{j+1}_{n}")

            names.append(_names)

            if Bitter.tierod and (slit.r == tierod.r and angle == 0):
                logger.debug(f"remove slit{j+1}_0: {slit_id}")
                gmsh.model.occ.remove([(2, slit_id)], recursive=True)
                gmsh.model.occ.synchronize()

    logger.debug(f"holes={holes}")
    logger.debug(f"names={names}")

    if holes:
        cad = gmsh.model.occ.cut([(2, sector)], [(2, _id) for _id in holes], removeTool=False)
        gmsh.model.occ.synchronize()

        logger.debug(f"cad: {cad}")
        logger.debug(f"cad[1]: {cad[1]}")
        logger.debug(f"cad[1][0]: {cad[1][0]}")
        ps = gmsh.model.addPhysicalGroup(2, [cad[0][0][1]])
        gmsh.model.setPhysicalName(2, ps, Bitter.name)
        logger.info(f"PhysicalGroup[{Bitter.name}]: ids={[cad[0][0][1]]}")
    else:
        cad = sector
        gmsh.model.occ.synchronize()
        ps = gmsh.model.addPhysicalGroup(2, [cad])
        gmsh.model.setPhysicalName(2, ps, Bitter.name)
        logger.info(f"PhysicalGroup[{Bitter.name}]: ids={[cad]} (sector only)")

    # get BCs ids
    # use
    # gmsh/model/occ/getBoundingBox
    # gmsh/model/occ/getEntitiesInBoundingBox
    def create_bcgroup(contour2d: int, subcontour2d: int, name: str):
        """One-liner: create a named physical group from the curves bounding a hole's former bounding box."""
        xmin, ymin, zmin, xmax, ymax, zmax = gmsh.model.occ.getBoundingBox(2, subcontour2d)
        # print(f"boundingbox[{name}]: {[xmin, ymin, zmin, xmax, ymax, zmax]}")
        if abs(zmin - zmax) >= 1.0e-6:
            raise RuntimeError(
                f"create_bcgroup({name}): subcontour2d is expected to be in OxOy plane (zmin={zmin}, Zmax={zmax})"
            )

        interface = gmsh.model.occ.getEntitiesInBoundingBox(
            xmin, ymin, zmin, xmax, ymax, zmax, dim=1
        )

        ids = [tag[1] for tag in interface]
        logger.debug(f"interface[{name}]: ids={ids}, interface={interface}")
        ps = gmsh.model.addPhysicalGroup(1, ids)
        gmsh.model.setPhysicalName(1, ps, name)

        return ids

    gmsh.model.occ.removeAllDuplicates()
    if isinstance(cad, int) or Bitter.tierod is None:
        tierod_ids = []
    else:
        tierod_ids = create_bcgroup(cad[0][0][1], tierod_id, "tierod")

    slit_names = flatten(names)
    logger.debug(f"slit_names: {len(slit_names)} names, {len(holes)} slits")
    hole_ids = []
    for i in range(1, len(holes)):
        _ids = create_bcgroup(cad[0][0][1], holes[i], slit_names[i - 1])
        hole_ids.append(_ids)
    for hole in holes:
        gmsh.model.occ.remove([(2, hole)])
    gmsh.model.occ.synchronize()

    # TODO physical for Rint, Rext, V0, V1
    eps = 0.1
    xmin = Bitter.r[0] * cos(-theta / 2.0) - eps
    ymin = Bitter.r[0] * sin(-theta / 2.0) - eps
    xmax = Bitter.r[0] + eps
    ymax = Bitter.r[0] * sin(theta / 2.0) + eps
    candidate_rint = gmsh.model.getEntitiesInBoundingBox(
        xmin,
        ymin,
        -eps,
        xmax,
        ymax,
        eps,
        1,
    )
    candidate_rint_ids = [tag[1] for tag in candidate_rint]
    logger.debug(f"candidate_rint={candidate_rint} xmin={xmin} ymin={ymin} xmax={xmax}, ymax={ymax}")
    xmin = Bitter.r[1] * cos(-theta / 2.0) - eps
    ymin = Bitter.r[1] * sin(-theta / 2.0) - eps
    xmax = Bitter.r[1] + eps
    ymax = Bitter.r[1] * sin(theta / 2.0) + eps
    candidate_rext = gmsh.model.getEntitiesInBoundingBox(
        xmin,
        ymin,
        -eps,
        xmax,
        ymax,
        eps,
        1,
    )
    candidate_rext_ids = [tag[1] for tag in candidate_rext]
    logger.debug(f"candidate_rext={candidate_rext} xmin={xmin} ymin={ymin} xmax={xmax}, ymax={ymax}")
    xmin = Bitter.r[0] * cos(-theta / 2.0) - eps
    ymin = Bitter.r[1] * sin(-theta / 2.0) - eps
    xmax = Bitter.r[1] * cos(-theta / 2.0) + eps
    ymax = Bitter.r[0] * sin(-theta / 2.0) + eps
    candidate_V0 = gmsh.model.getEntitiesInBoundingBox(
        xmin,
        ymin,
        -eps,
        xmax,
        ymax,
        eps,
        1,
    )
    candidate_V0_ids = [tag[1] for tag in candidate_V0]
    logger.debug(f"candidate_V0={candidate_V0} xmin={xmin} ymin={ymin} xmax={xmax}, ymax={ymax}")
    xmin = Bitter.r[0] * cos(theta / 2.0) - eps
    ymin = Bitter.r[0] * sin(theta / 2.0) - eps
    xmax = Bitter.r[1] * cos(theta / 2.0) + eps
    ymax = Bitter.r[1] * sin(theta / 2.0) + eps
    candidate_V1 = gmsh.model.getEntitiesInBoundingBox(
        xmin,
        ymin,
        -eps,
        xmax,
        ymax,
        eps,
        1,
    )
    candidate_V1_ids = [tag[1] for tag in candidate_V1]
    logger.debug(f"candidate_V1={candidate_V1} xmin={xmin} ymin={ymin} xmax={xmax}, ymax={ymax}")

    _ids = flatten(hole_ids) + tierod_ids
    vEntities = gmsh.model.getEntities(1)
    rint_ids = []
    rext_ids = []
    V0_ids = []
    V1_ids = []
    for i, entity in enumerate(vEntities):
        tag = entity[1]
        if entity[1] not in _ids:
            gtype = gmsh.model.getType(entity[0], entity[1])
            logger.debug(f"Line[{i}]: id={tag}, type={gtype}")
            if gtype == "Circle":
                if tag in candidate_rint_ids:
                    rint_ids.append(tag)
                if tag in candidate_rext_ids:
                    rext_ids.append(tag)
            elif gtype == "Line":
                if tag in candidate_V0_ids:
                    V0_ids.append(tag)
                if tag in candidate_V1_ids:
                    V1_ids.append(tag)

    ps = gmsh.model.addPhysicalGroup(1, rint_ids)
    gmsh.model.setPhysicalName(1, ps, "slit0")
    ps = gmsh.model.addPhysicalGroup(1, rext_ids)
    if Bitter.coolingslits:
        gmsh.model.setPhysicalName(1, ps, f"slit{len(Bitter.coolingslits)+1}")
    else:
        gmsh.model.setPhysicalName(1, ps, "slit1")
    ps = gmsh.model.addPhysicalGroup(1, V0_ids)
    gmsh.model.setPhysicalName(1, ps, "V0")
    ps = gmsh.model.addPhysicalGroup(1, V1_ids)
    gmsh.model.setPhysicalName(1, ps, "V1")

    if isinstance(cad, int):
        return (
            [cad],
            (rint_ids + rext_ids + V0_ids + V1_ids),
            flatten(hole_ids),
            tierod_ids,
        )
    else:
        return (
            [cad[1][0][0][1]],
            (rint_ids + rext_ids + V0_ids + V1_ids),
            flatten(hole_ids),
            tierod_ids,
        )


def main():
    """Build (and optionally mesh) one 2D sector of a Bitter plate (CLI entry point).

    Parses command-line arguments, loads the geometry from a YAML
    configuration file, generates the sector CAD via :func:`gmsh2D_ids`,
    and optionally generates a mesh refined near the slit/tie rod holes
    and radial boundaries. Takes no Python parameters; all inputs come
    from ``sys.argv``.

    Notes
    -----
    Mesh refinement uses Gmsh ``Distance``/``Threshold`` background
    fields: finer near tie rod holes, cooling slit holes, and the
    ``Rint``/``Rext`` boundaries, coarser (``--lc``) elsewhere.
    """
    import argparse

    parser = argparse.ArgumentParser()

    parser.add_argument("filename", help="name of the model to be loaded (yaml file)", type=str)
    add_wd_arg(parser)
    parser.add_argument("--mesh", help="activate mesh", action="store_true")
    add_algo2d_arg(parser, get_allowed_algo())
    add_scaling_arg(parser)
    parser.add_argument("--lc", help="specify mesh size", type=float, default="10")
    add_show_arg(parser)
    add_common_args(parser)
    args = parser.parse_args()
    logger.info(f"Arguments: {args}")

    cwd = os.getcwd()
    if args.wd:
        os.chdir(args.wd)

    try:
        Object = getObject(args.filename)
    except ValidationError as e:
        # Handle validation errors from python_magnetgeo
        logger.error(f"Validation error: {e}")

    ncoolingslits = 0
    if Object.coolingslits:
        ncoolingslits += len(Object.coolingslits)
    logger.info(f"ncoolingslits={ncoolingslits}")

    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 1)
    gmsh.option.setNumber("General.Verbosity", 0)
    if args.debug or args.verbose:
        gmsh.option.setNumber("General.Verbosity", 5)
    gmsh.model.add(args.filename)
    gmsh.logger.start()

    AirData = ()
    result = gmsh2D_ids(Object, AirData, args.debug)
    logger.debug(f"gmsh2D_ids={result}")
    # Todo: create BCs

    if args.mesh:
        logger.info(f"create Axi Gmsh mesh ({args.algo2d})")
        gmsh.option.setNumber("Mesh.Algorithm", MeshAlgo2D[args.algo2d])

        # scaling
        unit = 1
        if args.scaling:
            unit = 0.001
            gmsh.option.setNumber("Geometry.OCCScaling", unit)

        gmsh.model.mesh.setSize(gmsh.model.getEntities(0), args.lc)

        # adapt mesh
        dfields = []
        nfield = 0

        # Rint/Rext
        for bc in result[1]:
            gmsh.model.mesh.field.add("Distance", nfield)
            gmsh.model.mesh.field.setNumbers(nfield, "CurvesList", [bc])
            gmsh.model.mesh.field.setNumbers(nfield, "Sampling", [100])
            nfield += 1

            # Field 2: Threshold that dictates the mesh size of the background field
            logger.debug(f"Field[Thresold] for Rint/Rext: {nfield}")
            gmsh.model.mesh.field.add("Threshold", nfield)
            gmsh.model.mesh.field.setNumber(nfield, "IField", nfield - 1)
            gmsh.model.mesh.field.setNumber(nfield, "LcMin", args.lc / 10.0 * unit)
            gmsh.model.mesh.field.setNumber(nfield, "LcMax", args.lc * unit)
            gmsh.model.mesh.field.setNumber(nfield, "DistMin", 10 * unit)
            gmsh.model.mesh.field.setNumber(nfield, "DistMax", 12.5 * unit)
            gmsh.model.mesh.field.setNumber(nfield, "StopAtDistMax", True)
            dfields.append(nfield)
            nfield += 1

        # Tierod
        if Object.tierod:
            r_tierod = min(0.5, Object.tierod.r)
            for bc in result[3]:
                gmsh.model.mesh.field.add("Distance", nfield)
                gmsh.model.mesh.field.setNumbers(nfield, "CurvesList", [bc])
                gmsh.model.mesh.field.setNumbers(nfield, "Sampling", [100])
                nfield += 1

                # Field 2: Threshold that dictates the mesh size of the background field
                logger.debug(f"Field[Thresold] for cooling holes: {nfield}")
                gmsh.model.mesh.field.add("Threshold", nfield)
                gmsh.model.mesh.field.setNumber(nfield, "IField", nfield - 1)
                gmsh.model.mesh.field.setNumber(nfield, "LcMin", args.lc / 20.0 * unit)
                gmsh.model.mesh.field.setNumber(nfield, "LcMax", args.lc * unit)
                gmsh.model.mesh.field.setNumber(nfield, "DistMin", r_tierod * unit)
                gmsh.model.mesh.field.setNumber(nfield, "DistMax", 1.1 * r_tierod * unit)
                gmsh.model.mesh.field.setNumber(nfield, "StopAtDistMax", True)
                dfields.append(nfield)
                nfield += 1

        # Cooling holes
        lst = []
        r_holes = 2
        if Object.coolingslits:
            lst = [slit.dh for slit in Object.coolingslits]
            r_holes = min(2, sum(lst) / len(lst))
        for bc in result[2]:
            gmsh.model.mesh.field.add("Distance", nfield)
            gmsh.model.mesh.field.setNumbers(nfield, "CurvesList", [bc])
            gmsh.model.mesh.field.setNumbers(nfield, "Sampling", [100])
            nfield += 1

            # Field 2: Threshold that dictates the mesh size of the background field
            logger.debug(f"Field[Thresold] for cooling holes: {nfield}")
            gmsh.model.mesh.field.add("Threshold", nfield)
            gmsh.model.mesh.field.setNumber(nfield, "IField", nfield - 1)
            gmsh.model.mesh.field.setNumber(nfield, "LcMin", args.lc / 40.0 * unit)
            gmsh.model.mesh.field.setNumber(nfield, "LcMax", args.lc * unit)
            gmsh.model.mesh.field.setNumber(nfield, "DistMin", r_holes * unit)
            gmsh.model.mesh.field.setNumber(nfield, "DistMax", 1.02 * r_holes * unit)
            gmsh.model.mesh.field.setNumber(nfield, "StopAtDistMax", True)
            dfields.append(nfield)
            nfield += 1

        # Let's use the minimum of all the fields as the mesh size field:
        gmsh.model.mesh.field.add("Min", nfield)
        gmsh.model.mesh.field.setNumbers(nfield, "FieldsList", dfields)  # dfields
        logger.debug(f"Field[Min] = {nfield}, Min=[{dfields[0]},...,{dfields[-1]}]")

        logger.info(f"Apply background mesh {nfield}")
        gmsh.model.mesh.field.setAsBackgroundMesh(nfield)

        gmsh.model.mesh.generate(2)

        # TODO create 2D mesh
        gmsh.option.setNumber("Mesh.SaveAll", 1)
        meshfilename = args.filename.replace(".yaml", "-2D")
        gmsh.write(meshfilename + ".msh")

    gmsh.model.occ.synchronize()
    if args.show:
        gmsh.fltk.run()
    gmsh.finalize()

    if args.wd:
        os.chdir(cwd)


if __name__ == "__main__":
    sys.exit(main())
