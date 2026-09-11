"""3D CAD generation for a Helix conductor.

Builds the full 3D geometry of a helical conductor by extruding a
cross-section along a spline path (one wire per helix turn), optionally
with EDM wire start/pass-through holes, then separates it from an
annular "Glue" region via a fragment operation.
"""

from __future__ import annotations

import logging
import math
import sys

import gmsh

# For type checking only
from python_magnetgeo.Helix import Helix as HelixConfig

# Lazy loading import - automatically detects geometry type
from python_magnetgeo.utils import getObject
from python_magnetgeo.validation import ValidationError

logger = logging.getLogger(__name__)


class Helix:
    """Helix geometry component."""

    def __init__(self, config: HelixConfig, add_start_hole: bool = False):
        """Initialize helix component.

        Parameters
        ----------
        config : python_magnetgeo.Helix.Helix
            Helix configuration parameters.
        add_start_hole : bool, optional
            Whether to add an EDM wire start hole.
        """
        self.config = config
        self.add_start_hole = add_start_hole
        self.start_hole_diameter: float = 1.6

        if hasattr(config, "start_hole_diameter"):
            self.start_hole_diameter = config.start_hole_diameter

        self.volume_ids = []
        self.physical_groups = {}
        self.eps = 2
        self.npts = 20
        self.z_offset = 0

    def create_helix_sections(self) -> list[int]:
        """Create the helix cross-sections along the spline.

        Returns
        -------
        list of int
            Gmsh curve-loop tags, one wire per cross-section along the
            helical path (used as input to ``addThruSections``).
        """

        r1 = self.config.r[0]
        r2 = self.config.r[-1]
        h = self.config.modelaxi.h
        cut = self.config.cutwidth
        sens = 1 if self.config.odd else -1

        # Define shape to extrude along spline
        s = gmsh.model.occ.addRectangle(
            r1 - self.eps,
            -cut / 2.0,
            0,
            r2 - r1 + 2 * self.eps,
            cut,
        )
        gmsh.model.occ.rotate([(2, s)], 0, 0, 0, 1, 0, 0, math.pi / 2.0)
        # gmsh.model.occ.synchronize()

        # TODO variable helical cut: pitch and turns form self.config.modelaxi
        # first compact modelaxi
        new_turns, new_pitchs = self.config.modelaxi.compact()
        sections = []
        theta = 0.0
        z = -h + self.z_offset
        for turn, pitch in zip(new_turns, new_pitchs):
            npts_turn = max(3, int(self.npts * turn))
            dtheta = 2 * math.pi * turn / npts_turn
            logger.debug(
                f"  Creating helix turn [{self.config.get_Nturns()}]: turn={turn}, pitch={pitch} mm, npts_turn={npts_turn}, dtheta={dtheta*180/math.pi} deg, theta={theta*180/math.pi} deg, z={z} mm"
            )
            for i in range(npts_turn):
                # Copy, rotate and translate section
                ov = gmsh.model.occ.copy([(2, s)])
                # logger.debug(f'ov: {ov}')
                gmsh.model.occ.rotate(ov, 0, 0, 0, 0, 0, 1, sens * theta)
                gmsh.model.occ.translate(ov, 0, 0, z)
                gmsh.model.occ.synchronize()

                _curvelooptags, curvetags = gmsh.model.occ.getCurveLoops(ov[0][1])
                # logger.debug(f'curvetags: {curvetags}, count: {len(curvetags)}')
                wire = gmsh.model.occ.addCurveLoop(curvetags[0])
                logger.debug(f"\twire: {wire}, theta={theta*180/math.pi} deg, z={z} mm")

                sections.append(wire)
                gmsh.model.occ.remove(ov, False)

                theta += dtheta
                z += pitch * dtheta / (2 * math.pi)
            logger.debug(f"theta={(theta)*180/math.pi} deg, z={z} mm, wire={wire}")

        # last section
        ov = gmsh.model.occ.copy([(2, s)])
        # logger.debug(f'ov: {ov}')
        gmsh.model.occ.rotate(ov, 0, 0, 0, 0, 0, 1, sens * theta)
        gmsh.model.occ.translate(ov, 0, 0, z)
        gmsh.model.occ.synchronize()

        _curvelooptags, curvetags = gmsh.model.occ.getCurveLoops(ov[0][1])
        # logger.debug(f'curvetags: {curvetags}, count: {len(curvetags)}')
        wire = gmsh.model.occ.addCurveLoop(curvetags[0])
        # logger.debug(f'wire: {wire}')

        sections.append(wire)
        gmsh.model.occ.remove(ov, False)

        # Clean up base section
        gmsh.model.occ.remove([(2, s)], True)
        gmsh.model.occ.synchronize()

        return sections

    def add_edm_start_hole(self, hcut) -> tuple[list, tuple | None]:
        """Add an EDM wire start hole to the helix geometry.

        Parameters
        ----------
        hcut : list of tuple
            Current helix solid, as a list of ``(dim, tag)`` Gmsh dimtags.

        Returns
        -------
        tuple
            ``(hcut, bounding_box)``: ``hcut`` is the updated
            single-element list of ``(dim, tag)`` after fusing in the
            hole; ``bounding_box`` [mm] is its Gmsh bounding box.
        """
        logger.info(f"  Adding EDM wire start hole to {self.config.name}")

        r1 = self.config.r[0]
        r2 = self.config.r[-1]
        h = self.config.modelaxi.h
        d = self.start_hole_diameter
        sens = 1 if self.config.odd else -1
        cut = self.config.cutwidth

        _z = -sens * h + sens * (d / 2 - cut / 2.0)
        _z += self.z_offset
        _r0 = r1 - self.eps
        _r1 = r2 - r1 + 2 * self.eps
        start = gmsh.model.occ.addCylinder(_r0, 0, _z, _r1, 0, 0, d / 2.0)

        ## need to rotate if sens == -1 and nturns in not integer ##
        ## BPside or HPside depending of Helix sens
        if not self.config.odd:
            angle = 2 * math.pi * self.config.get_Nturns()
            gmsh.model.occ.rotate([(3, start)], 0, 0, 0, 0, 0, 1, angle)
            gmsh.model.occ.synchronize()

        # Fragment and fuse with helix
        outDimTags, _ = gmsh.model.occ.fragment(
            hcut, [(3, start)], removeObject=True, removeTool=True
        )

        outDimTags, _ = gmsh.model.occ.fuse(
            [outDimTags[0]],
            [outDimTags[i] for i in range(1, len(outDimTags))],
            removeObject=True,
            removeTool=True,
        )
        ncut = outDimTags[0]
        # gmsh.model.occ.synchronize()

        hcut_bbox = gmsh.model.occ.getBoundingBox(3, ncut[1])

        return [ncut], hcut_bbox

    def add_edm_hole(self, hcut: list) -> tuple[list, tuple | None]:
        """Add an EDM wire pass-through hole to the helix geometry.

        Parameters
        ----------
        hcut : list of tuple
            Current helix solid, as a list of ``(dim, tag)`` Gmsh dimtags.

        Returns
        -------
        tuple
            ``(hcut, bounding_box)``: ``hcut`` is the updated
            single-element list of ``(dim, tag)`` after fusing in the
            hole; ``bounding_box`` [mm] is its Gmsh bounding box.
        """
        logger.info(f"  Adding EDM wire hole to {self.config.name}")

        r1 = self.config.r[0]
        r2 = self.config.r[-1]
        h = self.config.modelaxi.h
        sens = 1 if self.config.odd else -1
        cut = self.config.cutwidth

        _z = sens * h
        _z += self.z_offset
        _r0 = r1 - self.eps
        _r1 = r2 - r1 + 2 * self.eps
        start = gmsh.model.occ.addCylinder(_r0, 0, _z, _r1, 0, 0, cut / 2.0)

        ## need to rotate if sens == -1 and nturns in not integer ##
        ## BPside or HPside depending of Helix sens
        if not self.config.odd:
            angle = 2 * math.pi * self.config.get_Nturns()
            gmsh.model.occ.rotate([(3, start)], 0, 0, 0, 0, 0, 1, angle)
            gmsh.model.occ.synchronize()

        # Fragment and fuse with helix
        outDimTags, _ = gmsh.model.occ.fragment(
            hcut, [(3, start)], removeObject=True, removeTool=True
        )

        outDimTags, _ = gmsh.model.occ.fuse(
            [outDimTags[0]],
            [outDimTags[i] for i in range(1, len(outDimTags))],
            removeObject=True,
            removeTool=True,
        )
        ncut = outDimTags[0]
        # gmsh.model.occ.synchronize()

        hcut_bbox = gmsh.model.occ.getBoundingBox(3, ncut[1])

        return [ncut], hcut_bbox

    def generate(self, ignore_ids: list[int] | None = None) -> list[int]:
        """Generate the full 3D helix geometry.

        Builds the helical conductor solid (with EDM holes if
        requested, and a second, 180°-rotated copy if ``config.dble``),
        an annular cylinder region, and fragments the two together to
        produce a conformal mesh at their interface.

        Parameters
        ----------
        ignore_ids : list of int, optional
            Volume tags to keep even if they are not children of the
            annular cylinder after fragmentation.

        Returns
        -------
        list of int
            Gmsh volume tags of the resulting solids (conductor and
            surrounding "Glue" region).
        """
        if ignore_ids is None:
            ignore_ids = []
        print(f"\n=== Generating Helix: {self.config.name} ===")

        # Create helix sections
        sections = self.create_helix_sections()

        # Create solid helix through sections
        hcut = gmsh.model.occ.addThruSections(
            sections,
            makeSolid=True,
            makeRuled=True,
            continuity="G1",
            parametrization="IsoParametric",
            smoothing=False,
        )
        # print(f"hcut={hcut}", flush=True)

        # Create base cylinder (annular region)
        r1 = self.config.r[0]
        r2 = self.config.r[-1]
        z1 = self.config.z[0]
        z2 = self.config.z[-1]

        dz = abs(z2 - z1)
        cint = gmsh.model.occ.addCylinder(0, 0, z1 + self.z_offset, 0, 0, dz, r1)
        cext = gmsh.model.occ.addCylinder(0, 0, z1 + self.z_offset, 0, 0, dz, r2)
        outDimTags, _ = gmsh.model.occ.cut(
            [(3, cext)], [(3, cint)], removeObject=True, removeTool=True
        )
        cyl = outDimTags[0]
        gmsh.model.occ.synchronize()

        # TODO #######################
        # Add support for chamfer
        # Add support for groove
        ############################

        # Add EDM wire start hole if requested
        if self.add_start_hole:
            hcut, _ = self.add_edm_start_hole(hcut)
            # logger.debug(f"hcut={hcut}")
            hcut, _ = self.add_edm_hole(hcut)
            # logger.debug(f"hcut={hcut}")

        # TODO if self.config.vdble duplicate hcut and rotate by 180 deg
        if self.config.dble:
            logger.info(f"  Creating double helix for {self.config.name}")
            # Rotate hcut by 180 deg around z-axis
            hcut_rotated = []
            for dimtag in hcut:
                ov = gmsh.model.occ.copy([dimtag])
                gmsh.model.occ.rotate(ov, 0, 0, 0, 0, 0, 1, math.pi)
                gmsh.model.occ.synchronize()
                hcut_rotated.append(ov[0])

            hcut.extend(hcut_rotated)
            gmsh.model.occ.synchronize()

        # Fragment geometry to create separate volumes
        logger.debug(f"cyl={cyl}, hcut={hcut}")
        outDimTags, outDimTagsMap = gmsh.model.occ.fragment(
            [cyl], hcut, removeObject=True, removeTool=True
        )
        # logger.debug(f"fragment: outDimTags={outDimTags}, outDimTagsMap={outDimTagsMap}")
        gmsh.model.occ.synchronize()

        cyl_children_id = [dimtag[1] for dimtag in outDimTagsMap[0]]
        # logger.debug(f'  Cylinder children IDs: {cyl_children_id}')

        # Remove entities not belonging to cylinder
        volume_ids = []
        entities = gmsh.model.getEntities(3)
        for entity in entities:
            if entity[1] not in ignore_ids:
                if entity[1] not in cyl_children_id:
                    # logger.debug(f'  Removing entity not in cylinder: {entity}')
                    gmsh.model.occ.remove([entity], True)
                else:
                    volume_ids.append(entity[1])

        for section in sections:
            gmsh.model.occ.remove([(1, section)], True)
        # gmsh.model.occ.synchronize()

        gmsh.model.occ.synchronize()
        # logger.debug(f'  Created volumes: {volume_ids}')

        return volume_ids

    def create_physical_groups(self, volume_ids: list[int], prefix=""):
        """Create physical groups for the helix volumes and their boundaries.

        Creates ``Cu``/``Glue`` volume groups, an ``Interface`` surface
        group between them, and boundary groups via
        :meth:`create_boundary_groups`.

        Parameters
        ----------
        volume_ids : list of int
            Gmsh volume tags as returned by :meth:`generate`; must have
            at least 2 entries (Cu, then Glue).
        prefix : str, optional
            Name prefix for physical group names.

        Returns
        -------
        dict or None
            Mapping of boundary physical group name to its Gmsh physical
            tag (from :meth:`create_boundary_groups`), or ``None`` if
            fewer than 2 volumes were given.
        """
        if len(volume_ids) < 2:
            logger.warning(
                f"  Warning: Expected 2 volumes for {self.config.name}, got {len(self.volume_ids)}"
            )
            return

        print(f"\n=== Creating Helix Physical Groups for {self.config.name} ===")

        if prefix != "":
            prefix += "_"

        # Get boundaries for each volume
        bcs = {}
        for vol_id in volume_ids:
            boundaries = gmsh.model.getBoundary(
                [(3, vol_id)], combined=False, oriented=False, recursive=False
            )
            bcs[vol_id] = sorted([e[1] for e in boundaries])
            logger.debug(f"Volume {vol_id}: {len(boundaries)} boundaries")

        # Find interface between Cu and Glue
        # TODO if self.config.dble there are 2 interfaces
        # WATCHOUT assume only two volumes - 1srt one is Cu WATCHOUT
        interface = list(set(bcs[volume_ids[0]]) & set(bcs[volume_ids[1]]))
        if self.config.dble:
            interface.extend(list(set(bcs[volume_ids[0]]) & set(bcs[volume_ids[2]])))
        logger.debug(f"Interface boundaries: {len(interface)}")

        # Classify boundary types
        bcs_type = self.classify_boundaries(volume_ids, bcs, interface)

        gmsh.model.occ.synchronize()

        # Create volume physical groups
        gmsh.model.addPhysicalGroup(3, [volume_ids[0]], name=f"{prefix}Cu")
        gmsh.model.addPhysicalGroup(3, [volume_ids[1]], name=f"{prefix}Glue")
        logger.info("Created volume physical groups: Cu, Glue")

        # Create interface physical group
        gmsh.model.addPhysicalGroup(2, interface, name=f"{prefix}Interface")
        logger.info("Created interface physical group")

        # Create boundary physical groups
        bcs_names = self.create_boundary_groups(volume_ids, bcs, bcs_type, interface, prefix)

        return bcs_names

    def classify_boundaries(self, volume_ids: list[int], bcs: dict, interface: list[int]) -> dict:
        """Classify each volume's non-interface boundary surfaces by Gmsh geometric type.

        Parameters
        ----------
        volume_ids : list of int
            Volume tags to classify boundaries for.
        bcs : dict
            Mapping of volume tag to its list of boundary surface tags.
        interface : list of int
            Surface tags to exclude (already known to be the Cu/Glue
            interface).

        Returns
        -------
        dict
            Mapping of volume tag to a dict of
            ``{geometric_type: [surface_tags]}`` (e.g. ``"Cylinder"``,
            ``"Plane"``).
        """
        bcs_type = {}
        for vol in volume_ids:
            bcs_type[vol] = {}
            for bc_id in bcs[vol]:
                if bc_id not in interface:
                    btype = gmsh.model.getType(2, bc_id)
                    if btype in bcs_type[vol]:
                        bcs_type[vol][btype].append(bc_id)
                    else:
                        bcs_type[vol][btype] = [bc_id]

        logger.debug("Boundary classification:")
        for vol, types in bcs_type.items():
            logger.debug(f"  Volume {vol}: {dict(types)}")

        return bcs_type

    def create_boundary_groups(
        self, volume_ids: list[int], bcs: dict, bcs_type: dict, interface: list[int], prefix=""
    ) -> dict:
        """Create physical groups for the helix's non-interface boundary surfaces.

        Locates the top/bottom faces (``V0``/``V1``) and inner/outer
        cylindrical faces (``Rint``/``iRint`` for Cu/Glue, ``Rext``/
        ``iRext``) by bounding-box queries.

        Parameters
        ----------
        volume_ids : list of int
            Volume tags, as returned by :meth:`generate`.
        bcs : dict
            Mapping of volume tag to its list of boundary surface tags.
        bcs_type : dict
            Mapping of volume tag to boundary surfaces by geometric
            type, as returned by :meth:`classify_boundaries`.
        interface : list of int
            Surface tags of the Cu/Glue interface, excluded from the
            other boundary groups.
        prefix : str, optional
            Name prefix for physical group names.

        Returns
        -------
        dict
            Mapping of ``<prefix>V0``/``<prefix>V1`` physical group name
            to its Gmsh physical tag. ``Rint``/``iRint``/``Rext``/
            ``iRext`` groups are also created as physical groups but are
            not included in the returned mapping.
        """
        bc_names = {}
        eps = self.eps
        r1 = self.config.r[0]
        r2 = self.config.r[-1]

        # Get bounding box for z-coordinates
        bbox = gmsh.model.occ.getBoundingBox(3, volume_ids[0])
        zmin, zmax = bbox[2], bbox[5]

        # V0 and V1 (top and bottom surfaces)
        V0 = gmsh.model.getEntitiesInBoundingBox(
            -r2 - eps, -r2 - eps, zmin - eps, r2 + eps, r2 + eps, zmin + eps, 2
        )
        _id = gmsh.model.addPhysicalGroup(2, [tag for (dim, tag) in V0], name=f"{prefix}V0")
        logger.info(f"Created V0 group: {len(V0)} surfaces")
        bc_names[f"{prefix}V0"] = _id

        V1 = gmsh.model.getEntitiesInBoundingBox(
            -r2 - eps, -r2 - eps, zmax - eps, r2 + eps, r2 + eps, zmax + eps, 2
        )
        _id = gmsh.model.addPhysicalGroup(2, [tag for (dim, tag) in V1], name=f"{prefix}V1")
        logger.info(f"Created V1 group: {len(V1)} surfaces")
        bc_names[f"{prefix}V1"] = _id

        # Rint (inner radius surfaces)
        rint = gmsh.model.getEntitiesInBoundingBox(
            -r1 - eps, -r1 - eps, zmin - eps, r1 + eps, r1 + eps, zmax + eps, 2
        )

        rint_cu = [
            tag
            for (dim, tag) in rint
            if tag in bcs[volume_ids[0]] and tag in bcs_type[volume_ids[0]]["Cylinder"]
        ]
        gmsh.model.addPhysicalGroup(2, rint_cu, name=f"{prefix}Rint")
        logger.info(f"Created Rint group (Cu): {len(rint_cu)} surfaces")

        rint_glue = [
            tag
            for (dim, tag) in rint
            if tag in bcs[volume_ids[1]] and tag in bcs_type[volume_ids[1]]["Cylinder"]
        ]
        gmsh.model.addPhysicalGroup(2, rint_glue, name=f"{prefix}iRint")
        logger.info(f"Created iRint group (Glue): {len(rint_glue)} surfaces")

        # Rext (outer radius surfaces)
        rext_cu = [
            tag
            for tag in bcs[volume_ids[0]]
            if (2, tag) not in rint and (2, tag) not in V0 + V1 and tag not in interface
        ]
        gmsh.model.addPhysicalGroup(2, rext_cu, name=f"{prefix}Rext")
        logger.info(f"Created Rext group (Cu): {len(rext_cu)} surfaces")

        rext_glue = [
            tag
            for tag in bcs[volume_ids[1]]
            if (2, tag) not in rint and (2, tag) not in V0 + V1 and tag not in interface
        ]
        gmsh.model.addPhysicalGroup(2, rext_glue, name=f"{prefix}iRext")
        logger.info(f"Created iRext group (Glue): {len(rext_glue)} surfaces")

        return bc_names

    def generate_mesh(self):
        """Generate the 3D mesh and write it to ``{config.name}.msh``.

        Mesh options (algorithm, size factors, etc.) must be set on the
        Gmsh model beforehand.
        """
        print("\n=== Generating Mesh ===")

        # Generate 3D mesh
        print("Generating 3D mesh...")
        OUTPUT_MESH_FILE = self.config.name + ".msh"
        gmsh.model.mesh.generate(3)
        gmsh.write(OUTPUT_MESH_FILE)
        print(f"Mesh written to: {OUTPUT_MESH_FILE}")


def main():
    """Build (and optionally mesh) a standalone 3D helix (CLI entry point).

    Parses command-line arguments (shared with
    :func:`~python_magnetgmsh.m3d.insert.parse_arguments`), loads the
    helix configuration, generates the geometry via :class:`Helix`, and
    optionally generates a mesh. Takes no Python parameters; all inputs
    come from ``sys.argv``.
    """
    import os

    print("=" * 60)
    print("Helix Gmsh Geometry Generator")
    print("=" * 60)
    from .insert import parse_arguments

    try:
        # Initialize Gmsh
        gmsh.initialize()
        gmsh.model.add("helix")

        # Parse command line arguments
        args = parse_arguments()
        cwd = os.getcwd()
        if args.wd:
            os.chdir(args.wd)

        # Load configuration from JSON file
        try:
            helixconfig = getObject(args.config)
        except ValidationError as e:
            # Handle validation errors from python_magnetgeo
            logger.error(f"Validation error: {e}")
            sys.exit(1)

        # Parse components
        helix = Helix(helixconfig, add_start_hole=args.start_hole)

        # Generate geometry
        volume_ids = helix.generate()

        # Create physical groups
        helix.create_physical_groups(volume_ids)

        # Generate mesh if requested
        if args.mesh:
            from ..mesh.axi import MeshAlgo2D
            from ..mesh.m3d import MeshAlgo3D

            gmsh.option.setNumber("Mesh.Algorithm", MeshAlgo2D[args.algo2d])
            gmsh.option.setNumber("Mesh.Algorithm3D", MeshAlgo3D[args.algo3d])

            gmsh.option.setNumber("Mesh.MeshSizeFactor", args.clscale)
            gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", args.clcurv)
            gmsh.option.setNumber("Mesh.MeshSizeMin", args.clmin)
            gmsh.option.setNumber("Mesh.MeshSizeMax", args.clmax)
            gmsh.option.setNumber("Mesh.RandomFactor", args.rand)
            helix.generate_mesh()

        print("\n" + "=" * 60)
        print("Helix generation completed successfully")
        print("=" * 60)

        # Show GUI if requested
        if args.show:
            gmsh.fltk.run()

    except Exception as e:
        logger.error(f"\nError during helix generation: {e}")
        raise
    finally:
        gmsh.finalize()  # Uncomment if you want to finalize Gmsh

    if args.wd:
        os.chdir(cwd)


if __name__ == "__main__":
    main()
