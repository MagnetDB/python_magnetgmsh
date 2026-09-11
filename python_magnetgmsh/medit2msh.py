"""Medit ``.mesh`` to Gmsh ``.msh`` converter with named physical groups.

Loads a Medit (INRIA) ``.mesh`` file together with a marker correspondence
``.txt`` file and writes a Gmsh ``.msh`` file where physical groups carry
string names instead of bare integer markers.

Typical Usage:
    python_medit2gmsh HL-37_H1.mesh HL-37_H1.txt
    python_medit2gmsh HL-37_H1.mesh HL-37_H1.txt -o HL-37_H1.msh --show

See Also:
    - python_magnetgmsh.utils.medit: marker parsing and physical group naming
    - python_magnetgmsh.xao2msh: analogous XAO to mesh converter
"""

import argparse
import os

import gmsh

from .argparse_utils import add_common_args, add_show_arg, add_wd_arg
from .logging_config import get_logger, setup_logging
from .utils.medit import apply_medit_physical_names, parse_medit_markers

logger = get_logger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mesh_file", help="Medit .mesh file to load")
    parser.add_argument("marker_file", help="marker correspondence .txt file")
    parser.add_argument(
        "-o",
        "--output",
        help="output .msh file (default: mesh_file with .msh extension)",
        type=str,
        default=None,
    )
    add_common_args(parser)
    add_wd_arg(parser)
    add_show_arg(parser)
    args = parser.parse_args()

    setup_logging(verbose=args.verbose, debug=args.debug, log_file=args.log)

    logger.debug(f"Command-line arguments: {args}")

    cwd = os.getcwd()
    if args.wd:
        logger.info(f"Working directory: {args.wd}")
        os.chdir(args.wd)

    output = args.output
    if output is None:
        output = args.mesh_file.replace(".mesh", ".msh")

    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 1)
    if args.debug:
        gmsh.option.setNumber("General.Verbosity", 2)
    elif args.verbose:
        gmsh.option.setNumber("General.Verbosity", 1)
    else:
        gmsh.option.setNumber("General.Verbosity", 0)

    logger.info(f"Loading Medit mesh: {args.mesh_file}")
    gmsh.open(args.mesh_file)

    logger.info(f"Loading marker names: {args.marker_file}")
    volume_names, surface_names = parse_medit_markers(args.marker_file)
    logger.debug(f"Volume markers: {volume_names}")
    logger.debug(f"Surface markers: {surface_names}")

    apply_medit_physical_names(volume_names, surface_names, args.debug)

    gmsh.write(output)
    logger.info(f"Mesh saved: {output}")

    if args.show:
        logger.info("Launching Gmsh GUI...")
        gmsh.fltk.run()

    gmsh.finalize()

    if args.wd:
        os.chdir(cwd)

    return 0


if __name__ == "__main__":
    main()
