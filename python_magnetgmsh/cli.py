"""
Command-Line Interface for Gmsh Mesh Generation from Magnet Geometries.

This module provides the main command-line interface for python_magnetgmsh,
allowing users to generate CAD models and meshes from magnetgeo YAML
configuration files using the Gmsh API.

The CLI supports:
    - Loading geometry configurations from YAML files
    - Generating 2D axisymmetric or 3D CAD representations
    - Creating surrounding air domains for field calculations
    - Mesh generation with customizable algorithms
    - Thick cooling slit modeling for detailed thermal analysis
    - Unit scaling and mesh size control
    - Interactive visualization with Gmsh GUI

Typical Usage:
    # Generate mesh from YAML configuration
    python -m python_magnetgmsh.cli test.yaml --wd /data/geometries --mesh --show

    # With air domain and thick slits
    python -m python_magnetgmsh.cli M9_Bitters.yaml --thickslit --air 10 6 --mesh

    # As installed command
    python_magnetgmsh test.yaml --mesh --lc --verbose

Command-Line Arguments:
    filename: YAML geometry configuration file (required)
    --wd: Working directory for input/output files
    --air: Add surrounding air domain (ratios for R and Z)
    --thickslit: Model cooling slits with thickness (not just cuts)
    --mesh: Generate mesh after CAD creation
    --algo2d: 2D meshing algorithm (Delaunay, MeshAdapt, etc.)
    --scaling: Scale geometry to meters (default: millimeters)
    --lc: Load mesh size specifications from file
    --show: Display Gmsh GUI for interactive viewing
    --verbose: Enable detailed output
    --debug: Enable maximum verbosity for debugging

Dependencies:
    - gmsh >= 4.13.1: Mesh generation engine
    - python_magnetgeo >= 1.0.0: Geometry definitions
    - pyyaml >= 6.0: YAML configuration parsing

Exit Codes:
    0: Success
    1: Geometry loading error
    2: Mesh generation error

See Also:
    - python_magnetgmsh.cfg: Geometry loading functions
    - python_magnetgmsh.mesh.axi: Axisymmetric meshing utilities
    - python_magnetgeo: Geometry configuration format

Author: Christophe Trophime <christophe.trophime@lncmi.cnrs.fr>
"""

import argparse
import logging
import os
import sys

import gmsh

# Lazy loading import - automatically detects geometry type
from python_magnetgeo.utils import getObject
from python_magnetgeo.validation import ValidationError

from python_magnetgeo import (
    Assembly,
    Bitter,
    Bitters,
    Helix,
    Insert,
    Screen,
    Supra,
    Supras,
)  # For type checking only

from .argparse_utils import (
    add_algo2d_arg,
    add_common_args,
    add_lc_arg,
    add_scaling_arg,
    add_show_arg,
    add_wd_arg,
)
from .logging_config import setup_logging
from .mesh.axi import check_physical_groups, get_allowed_algo, gmsh_cracks, gmsh_msh

logger = logging.getLogger(__name__)


def main():
    """Command-line entry point: build CAD and optionally mesh a magnet geometry.

    Parses command-line arguments, loads the geometry from a YAML
    configuration file, generates the CAD model using the Gmsh API, and
    optionally generates a mesh. Takes no Python parameters; all inputs
    come from ``sys.argv`` (see the module docstring for the full
    ``--flag`` reference).

    Returns
    -------
    int
        Exit code: ``0`` on success, ``1`` if geometry loading raises a
        :class:`~python_magnetgeo.validation.ValidationError`.

    Raises
    ------
    RuntimeError
        If either ``--air`` ratio is not greater than 1.

    Examples
    --------
    >>> import sys
    >>> sys.argv = ['python_magnetgmsh', 'test.yaml', '--mesh', '--show']
    >>> from python_magnetgmsh.cli import main
    >>> main()
    0

    Notes
    -----
    The geometry type is auto-detected from the YAML file and dispatched
    to the matching ``.axi`` submodule (Helix, Insert, Bitter, Supra,
    Screen, Supras or Assembly). With ``--air``, an air domain is
    generated first via ``axi.Air.gmsh_air``; ``--refine-axis LC`` then
    refines the air along the axis to the size LC [mm]. With ``--mesh``, a
    :class:`~python_magnetgmsh.axi.MeshAxiData.MeshAxiData` is built and
    passed to :func:`~python_magnetgmsh.mesh.axi.gmsh_msh`; the mesh is
    written to ``{filename}-Axi[_withAir].msh``.

    See Also
    --------
    python_magnetgmsh.mesh.axi.gmsh_msh : Underlying 2D mesh generation.
    python_magnetgeo.utils.getObject : Geometry loader with automatic
        type detection.
    """
    parser = argparse.ArgumentParser()

    parser.add_argument("filename", help="name of the model to be loaded (yaml file)", type=str)
    add_wd_arg(parser)
    parser.add_argument(
        "--air",
        help="activate air generation",
        nargs=2,
        type=float,
        metavar=("infty_Rratio", "infty_Zratio"),
    )
    parser.add_argument("--thickslit", help="model thick cooling slits", action="store_true")
    parser.add_argument("--mesh", help="activate mesh", action="store_true")
    parser.add_argument(
        "--refine-axis",
        help="mesh size on the axis [mm], with --air (default: no refinement)",
        type=float,
        default=None,
        metavar="LC",
    )
    add_algo2d_arg(parser, get_allowed_algo())
    add_scaling_arg(parser)
    add_lc_arg(parser)

    add_show_arg(parser)
    add_common_args(parser)

    args = parser.parse_args()

    # Setup logging based on command-line arguments
    setup_logging(
        verbose=args.verbose,
        debug=args.debug,
        log_file=args.log,  # Only log to file if explicitly specified
    )

    logger.debug(f"Command-line arguments: {args}")

    cwd = os.getcwd()
    if args.wd:
        logger.info(f"Working directory: {args.wd}")
        os.chdir(args.wd)

    AirData = ()
    if args.air:
        infty_Rratio = args.air[0]  # 1.5
        if infty_Rratio < 1:
            raise RuntimeError(f"Infty_Rratio={infty_Rratio} should be greater than 1")
        infty_Zratio = args.air[1]  # 2.
        if infty_Zratio < 1:
            raise RuntimeError(f"Infty_Zratio={infty_Zratio} should be greater than 1")
        AirData = (infty_Rratio, infty_Zratio)
    logger.debug(f"Air domain configuration: AirData={AirData}")

    try:
        logger.info(f"Loading geometry: {args.filename}")
        Object = getObject(args.filename)
        logger.info(f"Loaded {type(Object).__name__}: {Object.name}")
    except ValidationError as e:
        # Handle validation errors from python_magnetgeo
        logger.error(f"Validation error in {args.filename}: {e}")
        return 1

    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 1)

    # Coordinate Gmsh verbosity with our logging level
    if args.debug:
        gmsh.option.setNumber("General.Verbosity", 5)
        logger.debug("Gmsh verbosity: maximum (5)")
    elif args.verbose:
        gmsh.option.setNumber("General.Verbosity", 3)
        logger.debug("Gmsh verbosity: normal (3)")
    else:
        gmsh.option.setNumber("General.Verbosity", 0)
        logger.debug("Gmsh verbosity: minimal (0)")

    gmsh.model.add(args.filename)
    gmsh.logger.start()

    import_dict = {
        Helix: ".axi.Helix",
        Insert: ".axi.Insert",
        Bitter: ".axi.Bitter",
        Supra: ".axi.Supra",
        Screen: ".axi.Screen",
        Supras: ".axi.Supras",
        Bitters: ".axi.Bitters",
        Assembly: ".axi.Assembly",
    }
    from importlib import import_module

    MyObject = import_module(import_dict[type(Object)], package="python_magnetgmsh")

    # get BoudingBox for slit/channel
    boxes = []
    if args.thickslit:
        logger.info("Generating bounding boxes for thick slits")
        boxes = MyObject.gmsh_box(Object, args.debug)
        logger.debug(f"Created {len(boxes)} bounding boxes")

    # TODO: add args.thickness as optional param
    # or only for Bitter(s)
    logger.info("Generating CAD geometry...")
    ids = MyObject.gmsh_ids(Object, AirData, args.thickslit, args.debug)
    logger.debug(f"Generated geometry IDs for {Object.name}")

    prefix = ""
    MyObject.gmsh_bcs(Object, prefix, ids, args.thickslit, args.debug)
    logger.debug("Generated boundary conditions")

    # TODO set mesh characteristics here
    if args.mesh:
        logger.info("Generating mesh...")
        air = False
        if AirData:
            air = True
            logger.debug("Including air domain in mesh")
            # lcs["Air"] = 30

        from .axi.MeshAxiData import createMeshAxiData

        if air:
            from .axi.Air import gmsh_air

            (r0_air, z0_air, dr_air, dz_air) = gmsh_air(Object, AirData)
            AirData = (z0_air, z0_air + dz_air, r0_air + dr_air, 10)

        yamlfile = args.filename.replace(".yaml", "")
        if air:
            yamlfile += "_Air"
        yamlfile += "_gmshaxidata"
        meshAxiData = createMeshAxiData(prefix, Object, AirData, yamlfile, args.algo2d)

        gmsh_msh(args.algo2d, meshAxiData, boxes, air, args.scaling, args.refine_axis)
        if not args.thickslit:
            gmsh_cracks(args.debug)

        # Mesh.SaveAll writes every element: refuse surfaces no material refers to
        untagged = check_physical_groups(2)
        if untagged:
            logger.error(
                f"{args.filename}: {len(untagged)} meshed surface(s) without physical group "
                f"(tag, elements): {untagged} - mesh not saved"
            )
            gmsh.finalize()
            if args.wd:
                os.chdir(cwd)
            return 2

        gmsh.option.setNumber("Mesh.SaveAll", 1)
        meshfilename = args.filename.replace(".yaml", "-Axi")
        if air:
            meshfilename += "_withAir"
        gmsh.write(meshfilename + ".msh")
        logger.info(f"Mesh saved: {meshfilename}.msh")

    log = gmsh.logger.get()
    logger.debug(f"Gmsh logger recorded {len(log)} lines")
    if log:
        logger.debug(f"Gmsh log (first 5 lines): {log[:5]}")
    gmsh.logger.stop()
    # Launch the GUI to see the results:
    if args.show:
        logger.info("Launching Gmsh GUI...")
        gmsh.fltk.run()
    gmsh.finalize()

    logger.info("Processing complete!")

    if args.wd:
        os.chdir(cwd)

    return 0


if __name__ == "__main__":
    sys.exit(main())
