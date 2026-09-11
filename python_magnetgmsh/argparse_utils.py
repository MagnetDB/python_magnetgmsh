"""
Shared argparse utilities for python_magnetgmsh CLI tools.

This module provides common argument definitions and helper functions to ensure
consistency across different command-line interfaces (xao2msh.py, cli.py, rotate.py).

The module defines argument groups that can be added to any ArgumentParser:
    - Common arguments: debug, verbose, logging
    - Working directory arguments
    - Gmsh display arguments
    - Mesh generation arguments
    - Algorithm selection arguments

Typical Usage:
    from .argparse_utils import add_common_args, add_wd_arg, add_show_arg
    
    parser = argparse.ArgumentParser()
    add_common_args(parser)
    add_wd_arg(parser)
    add_show_arg(parser)
    args = parser.parse_args()

Benefits:
    - Consistency: Same argument names and help text across all tools
    - Maintainability: Single source of truth for common arguments
    - Extensibility: Easy to add new common arguments

See Also:
    - xao2msh.py: XAO to mesh converter CLI
    - cli.py: Main magnetgmsh CLI
    - rotate.py: Mesh rotation utility CLI
"""

from __future__ import annotations

import argparse


def add_common_args(parser: argparse.ArgumentParser) -> None:
    """Add common debugging and logging arguments to an ArgumentParser.

    Adds ``--debug`` (maximum verbosity), ``--verbose`` (detailed output)
    and ``--log`` (save log output to a file).

    Parameters
    ----------
    parser : argparse.ArgumentParser
        Parser instance to add arguments to.

    Examples
    --------
    >>> parser = argparse.ArgumentParser()
    >>> add_common_args(parser)
    >>> args = parser.parse_args(['--debug', '--log', 'output.log'])
    >>> args.debug
    True
    """
    parser.add_argument(
        "--debug",
        help="activate debug mode (maximum verbosity)",
        action="store_true"
    )
    parser.add_argument(
        "--verbose",
        help="activate verbose mode (detailed output)",
        action="store_true"
    )
    parser.add_argument(
        "--log",
        help="save log output to specified file",
        type=str,
        metavar="LOGFILE"
    )


def add_wd_arg(parser: argparse.ArgumentParser) -> None:
    """Add working directory argument to an ArgumentParser.

    Adds ``--wd``, a working directory for input/output operations.

    Parameters
    ----------
    parser : argparse.ArgumentParser
        Parser instance to add arguments to.

    Examples
    --------
    >>> parser = argparse.ArgumentParser()
    >>> add_wd_arg(parser)
    >>> args = parser.parse_args(['--wd', '/data/meshes'])
    >>> args.wd
    '/data/meshes'
    """
    parser.add_argument(
        "--wd",
        help="set a working directory",
        type=str,
        default=""
    )


def add_show_arg(parser: argparse.ArgumentParser) -> None:
    """Add Gmsh GUI display argument to an ArgumentParser.

    Adds ``--show``, to display the Gmsh GUI (requires X11 or a display
    server).

    Parameters
    ----------
    parser : argparse.ArgumentParser
        Parser instance to add arguments to.

    Examples
    --------
    >>> parser = argparse.ArgumentParser()
    >>> add_show_arg(parser)
    >>> args = parser.parse_args(['--show'])
    >>> args.show
    True
    """
    parser.add_argument(
        "--show",
        help="display Gmsh GUI (requires X11 or display server)",
        action="store_true"
    )


def add_scaling_arg(parser: argparse.ArgumentParser) -> None:
    """Add geometry scaling argument to an ArgumentParser.

    Adds ``--scaling``, to scale geometry to meters (the default unit is
    millimeters [mm]).

    Parameters
    ----------
    parser : argparse.ArgumentParser
        Parser instance to add arguments to.

    Examples
    --------
    >>> parser = argparse.ArgumentParser()
    >>> add_scaling_arg(parser)
    >>> args = parser.parse_args(['--scaling'])
    >>> args.scaling
    True
    """
    parser.add_argument(
        "--scaling",
        help="scale to m (default unit is mm)",
        action="store_true"
    )


def add_lc_arg(parser: argparse.ArgumentParser) -> None:
    """Add mesh size loading argument to an ArgumentParser.

    Adds ``--lc``, to load the mesh characteristic length from a file.

    Parameters
    ----------
    parser : argparse.ArgumentParser
        Parser instance to add arguments to.

    Examples
    --------
    >>> parser = argparse.ArgumentParser()
    >>> add_lc_arg(parser)
    >>> args = parser.parse_args(['--lc'])
    >>> args.lc
    True
    """
    parser.add_argument(
        "--lc",
        help="load mesh size from file",
        action="store_true"
    )


def add_algo2d_arg(parser: argparse.ArgumentParser, choices: list, default: str = "Delaunay") -> None:
    """Add 2D meshing algorithm argument to an ArgumentParser.

    Adds ``--algo2d``, to select an algorithm for 2D mesh generation.

    Parameters
    ----------
    parser : argparse.ArgumentParser
        Parser instance to add arguments to.
    choices : list
        Allowed algorithm names.
    default : str, optional
        Default algorithm, by default ``"Delaunay"``.

    Examples
    --------
    >>> from .mesh.axi import get_allowed_algo
    >>> parser = argparse.ArgumentParser()
    >>> add_algo2d_arg(parser, get_allowed_algo())
    >>> args = parser.parse_args(['--algo2d', 'MeshAdapt'])
    >>> args.algo2d
    'MeshAdapt'
    """
    parser.add_argument(
        "--algo2d",
        help="select an algorithm for 2d mesh",
        type=str,
        choices=choices,
        default=default
    )


def add_algo3d_arg(parser: argparse.ArgumentParser, choices: list, default: str = "HXT") -> None:
    """Add 3D meshing algorithm argument to an ArgumentParser.

    Adds ``--algo3d``, to select an algorithm for 3D mesh generation.

    Parameters
    ----------
    parser : argparse.ArgumentParser
        Parser instance to add arguments to.
    choices : list
        Allowed algorithm names.
    default : str, optional
        Default algorithm, by default ``"HXT"``.

    Examples
    --------
    >>> from .mesh.m3d import get_allowed_algo
    >>> parser = argparse.ArgumentParser()
    >>> add_algo3d_arg(parser, get_allowed_algo())
    >>> args = parser.parse_args(['--algo3d', 'Delaunay'])
    >>> args.algo3d
    'Delaunay'
    """
    parser.add_argument(
        "--algo3d",
        help="select an algorithm for 3d mesh",
        type=str,
        choices=choices,
        default=default
    )


def add_mesh_args(parser: argparse.ArgumentParser, 
                  algo2d_choices: list | None = None, 
                  algo3d_choices: list | None = None,
                  include_algo2d: bool = True,
                  include_algo3d: bool = False) -> None:
    """Add common mesh generation arguments to an ArgumentParser.

    Adds ``--scaling``, ``--lc``, and optionally ``--algo2d``/``--algo3d``.

    Parameters
    ----------
    parser : argparse.ArgumentParser
        Parser instance to add arguments to.
    algo2d_choices : list, optional
        Allowed 2D algorithms; required if ``include_algo2d`` is True.
    algo3d_choices : list, optional
        Allowed 3D algorithms; required if ``include_algo3d`` is True.
    include_algo2d : bool, optional
        Whether to include the ``--algo2d`` argument, by default True.
    include_algo3d : bool, optional
        Whether to include the ``--algo3d`` argument, by default False.

    Raises
    ------
    ValueError
        If ``include_algo2d`` is True and ``algo2d_choices`` is ``None``,
        or if ``include_algo3d`` is True and ``algo3d_choices`` is ``None``.

    Examples
    --------
    >>> from .mesh.axi import get_allowed_algo as get_2d_algos
    >>> parser = argparse.ArgumentParser()
    >>> add_mesh_args(parser, algo2d_choices=get_2d_algos())
    >>> args = parser.parse_args(['--scaling', '--lc', '--algo2d', 'Delaunay'])
    """
    add_scaling_arg(parser)
    add_lc_arg(parser)
    
    if include_algo2d:
        if algo2d_choices is None:
            raise ValueError("algo2d_choices must be provided when include_algo2d=True")
        add_algo2d_arg(parser, algo2d_choices)
    
    if include_algo3d:
        if algo3d_choices is None:
            raise ValueError("algo3d_choices must be provided when include_algo3d=True")
        add_algo3d_arg(parser, algo3d_choices)


def add_all_common_args(parser: argparse.ArgumentParser) -> None:
    """Add all common arguments (debug, verbose, log, wd, show) to an ArgumentParser.

    Convenience function that adds the most frequently used arguments
    across all python_magnetgmsh CLI tools: ``--debug``, ``--verbose``,
    ``--log``, ``--wd``, ``--show``.

    Parameters
    ----------
    parser : argparse.ArgumentParser
        Parser instance to add arguments to.

    Examples
    --------
    >>> parser = argparse.ArgumentParser()
    >>> add_all_common_args(parser)
    >>> args = parser.parse_args(['--debug', '--wd', '/data', '--show'])
    """
    add_common_args(parser)
    add_wd_arg(parser)
    add_show_arg(parser)
