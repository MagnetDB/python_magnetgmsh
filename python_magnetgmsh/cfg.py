"""
Geometry Configuration Loading for Gmsh.

This module provides functions to load magnet geometry configurations from
python_magnetgeo objects and convert them to Gmsh-compatible representations.
It handles multiple geometry types including Bitter plates, superconducting
magnets, helices, inserts, and complete magnet sites.

The module uses a dispatch pattern (action_dict) to route different geometry
types to their appropriate loader functions. All loaders return standardized
GeometryLoadResult objects containing solid names, cooling channels, and
electrical isolant definitions.

Typical Usage:
    from python_magnetgmsh.cfg import loadcfg
    
    # Load any supported geometry type
    solid_names, channels = loadcfg("magnet.yaml", "gmsh_model", is2D=True)
    
    # Or use type-specific loaders directly
    from python_magnetgmsh.cfg import Bitter_Gmsh
    result = Bitter_Gmsh("", bitter_geometry, "model", is2D=True)

Supported Geometry Types:
    - Bitter: Single Bitter plate with cooling slits
    - Bitters: Collection of multiple Bitter plates
    - Supra: Single superconducting coil
    - Supras: Collection of superconducting coils
    - Helix: Helical conductor geometry
    - Insert: Complete magnet insert assembly
    - Assembly: Measurement site with multiple magnets

Dependencies:
    - python_magnetgeo >= 1.0.0: Geometry definitions
    - gmsh >= 4.13.1: Mesh generation

See Also:
    - python_magnetgeo.Bitter: Bitter plate geometry definitions
    - python_magnetgeo.Supra: Superconducting coil definitions
    - python_magnetgeo.Insert: Insert assembly definitions
"""

from __future__ import annotations

import logging
import warnings
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TypedDict

# Lazy loading import - automatically detects geometry type
from python_magnetgeo.utils import getObject
from python_magnetgeo.validation import ValidationError

from python_magnetgeo import (  # For type checking only
    Assembly,
    Bitter,
    Bitters,
    Helix,
    Insert,
    Supra,
    Supras,
)

logger = logging.getLogger(__name__)

@dataclass
class GeometryLoadResult:
    """Result from loading and processing geometry configuration.

    This standardized result structure is returned by all geometry loader
    functions to provide consistent access to generated Gmsh objects and
    associated metadata.

    Attributes
    ----------
    name : str, optional
        Name identifier for the loaded geometry. Used primarily for
        Assembly and composite geometries; ``None`` for simple geometries.
    solid_names : list of str
        Gmsh solid object names created during loading. These correspond
        to physical volumes in the Gmsh model.
    channels : dict or list, optional
        Cooling channel definitions: a dict for Assembly geometries with
        complex channel mappings, a list for simple geometries with named
        channels, or ``None`` if the geometry has no cooling channels.
    isolants : dict or list, optional
        Electrical isolant region definitions, typically a dict mapping
        isolant names to their properties. ``None`` if there are no
        isolants.

    Examples
    --------
    >>> result = Bitter_Gmsh("B1", bitter_geom, "model", is2D=True)
    >>> print(result.solid_names)
    ['B1_Conductor', 'B1_Insulation']
    >>> print(result.channels)
    ['B1_CoolingSlits', 'B1_Tierod']
    """
    name: str | None = None
    solid_names: list[str] = field(default_factory=list)
    channels: dict | list | None = None
    isolants: dict | list | None = None


class _ActionEntry(TypedDict):
    """One :data:`action_dict` dispatch table entry."""

    run: Callable[..., GeometryLoadResult]
    msg: str


def Supra_Gmsh(
    mname: str, cad: Supra.Supra, gname: str, is2D: bool, verbose: bool = False
) -> GeometryLoadResult:
    """Load superconducting coil geometry and convert to Gmsh representation.

    Processes a Supra (superconducting coil) geometry object and extracts
    solid names, cooling channels, and electrical isolants for Gmsh mesh
    generation. Handles both 2D axisymmetric and 3D representations.

    Parameters
    ----------
    mname : str
        Name prefix for Gmsh objects. If non-empty, prepended to all
        generated object names (e.g. ``"Insert1_"`` -> ``"Insert1_SupraCoil"``).
        Pass an empty string for no prefix.
    cad : python_magnetgeo.Supra.Supra
        Superconducting coil geometry object from python_magnetgeo. Must
        be a valid Supra instance with required geometric parameters.
    gname : str
        Gmsh model name, used for internal Gmsh model identification and
        potential error reporting.
    is2D : bool
        If True, generate a 2D axisymmetric representation; if False,
        generate the full 3D geometry.
    verbose : bool, optional
        Enable detailed console output for debugging. When True, prints
        intermediate processing steps and object names.

    Returns
    -------
    GeometryLoadResult
        ``solid_names`` (tuple of created Gmsh solid object names),
        ``channels`` (list of cooling channel identifiers) and
        ``isolants`` (dict of electrical isolant definitions).

    Raises
    ------
    ValidationError
        If ``cad`` geometry fails validation checks from python_magnetgeo
        (e.g. invalid dimensions, missing required fields).
    AttributeError
        If ``cad`` is missing required methods or attributes.

    Examples
    --------
    >>> from python_magnetgeo import Supra
    >>> supra = Supra(name="SC1", r=[50, 100], z=[0, 200])
    >>> result = Supra_Gmsh("", supra, "model", is2D=True, verbose=True)
    >>> print(result.solid_names)
    ('SC1_Conductor', 'SC1_Insulation', 'SC1_Mandrin')
    >>> print(result.channels)
    ['SC1_CoolingChannel']

    Notes
    -----
    Delegates to ``cad.get_names()`` for solid name generation,
    ``cad.get_channels()`` for cooling channels, and
    ``cad.get_isolants()`` for isolants; all respect ``is2D`` and
    ``verbose``.

    See Also
    --------
    Supras_Gmsh : Loading collections of superconducting coils.
    """
    logger.info(f"Loading Supra geometry: {cad.name}")
    logger.debug(f"Supra_Gmsh: mname={mname}, gname={gname}, is2D={is2D}")
    prefix = ""
    if mname:
        prefix = mname
    
    solid_names=cad.get_names(prefix, is2D, verbose)
    logger.debug(f"Created {len(solid_names)} solid objects: {solid_names}")
    channels = cad.get_channels(mname)
    isolants = cad.get_isolants(mname)
    return GeometryLoadResult(solid_names=solid_names, channels=channels, isolants=isolants)


def Bitter_Gmsh(
    mname: str, cad: Bitter.Bitter, gname: str, is2D: bool, verbose: bool = False
) -> GeometryLoadResult:
    """Load Bitter plate geometry and convert to Gmsh representation.

    Processes a Bitter plate geometry object including conductor geometry,
    cooling slits, and optional tie rods. Extracts all components needed
    for Gmsh mesh generation with proper physical group definitions.

    Parameters
    ----------
    mname : str
        Name prefix for Gmsh objects. Prepended to all generated names to
        maintain unique identifiers in complex assemblies. Use an empty
        string for standalone geometries.
    cad : python_magnetgeo.Bitter.Bitter
        Bitter plate geometry object from python_magnetgeo. Must contain
        valid radial bounds, height, and optional cooling slit and tie
        rod definitions.
    gname : str
        Gmsh model name for internal tracking and error reporting.
    is2D : bool
        If True, generate a 2D axisymmetric sector; if False, generate
        the full 3D geometry with angular periodicity.
    verbose : bool, optional
        Enable detailed debug output including intermediate geometry
        creation steps and physical group assignments.

    Returns
    -------
    GeometryLoadResult
        ``solid_names`` (tuple of Gmsh solid names for conductors and
        supporting structures), ``channels`` (list of cooling channel
        names, including slits and any tie rod channel) and ``isolants``
        (dict of electrical isolant region definitions).

    Raises
    ------
    ValidationError
        If the Bitter geometry is invalid (e.g. inner radius greater than
        outer radius, invalid cooling slit definitions).
    AttributeError
        If ``cad`` is missing required geometry methods.

    Examples
    --------
    >>> from python_magnetgeo import Bitter
    >>> bitter = Bitter(
    ...     name="B1",
    ...     r=[100, 200],
    ...     z=[0, 50],
    ...     coolingslits=[...]
    ... )
    >>> result = Bitter_Gmsh("Insert_", bitter, "model", is2D=True)
    >>> print(result.solid_names)
    ('Insert_B1_Conductor',)
    >>> print(result.channels)
    ['Insert_B1_CoolingSlit1', 'Insert_B1_CoolingSlit2', 'Insert_B1_Tierod']

    Notes
    -----
    The tie rod is automatically included in ``channels`` if present.
    Cooling slits are processed individually for independent mesh
    control. Channel names follow the pattern
    ``{prefix}{name}_{ChannelType}``. 2D mode generates a sector geometry
    based on the tie rod count.

    See Also
    --------
    Bitters_Gmsh : Loading multiple Bitter plates.
    """
    logger.info(f"Loading Bitter geometry: {cad.name}")
    logger.debug(f"Bitter_Gmsh: mname={mname}, gname={gname}, is2D={is2D}")
    prefix = ""
    if mname:
        prefix = mname

    solid_names=cad.get_names(prefix, is2D, verbose)
    channels = cad.get_channels(mname)
    isolants = cad.get_isolants(mname)
    
    # Add tierod as a channel if present for boundary condition definition
    if cad.tierod is not None:
        channels.append(f"{cad.name}_Tierod")

    return GeometryLoadResult(solid_names=solid_names, channels=channels, isolants=isolants)


def Helix_Gmsh(
    mname: str, cad: Helix.Helix, gname: str, is2D: bool, verbose: bool = False
) -> GeometryLoadResult:
    """Load helical coil geometry and convert to Gmsh representation.

    Processes a Helix (helical conductor) geometry for Gmsh mesh
    generation. Handles both simple helices and complex multi-layer wound
    conductors.

    Parameters
    ----------
    mname : str
        Name prefix for generated Gmsh objects. Used to maintain unique
        identifiers in assemblies with multiple helices.
    cad : python_magnetgeo.Helix.Helix
        Helix geometry object from python_magnetgeo containing conductor
        path, cross-section, and winding parameters.
    gname : str
        Gmsh model name for internal reference.
    is2D : bool
        If True, generate a 2D axisymmetric representation (simplified
        cross-section); if False, generate the full 3D helical geometry.
    verbose : bool, optional
        Enable detailed processing output for debugging.

    Returns
    -------
    GeometryLoadResult
        ``solid_names`` tuple; ``channels`` and ``isolants`` are ``None``
        for simple helix geometries unless explicitly defined.

    Raises
    ------
    ValidationError
        If the helix geometry is invalid (e.g. negative pitch, invalid
        cross-section dimensions).

    Examples
    --------
    >>> from python_magnetgeo import Helix
    >>> helix = Helix(
    ...     name="H1",
    ...     r=[50, 60],
    ...     z=[0, 300],
    ...     cutwidth=5.0
    ... )
    >>> result = Helix_Gmsh("Coil_", helix, "model", is2D=False)
    >>> print(result.solid_names)
    ('Coil_H1_Conductor',)

    Notes
    -----
    2D mode projects the helix onto the r-z plane; 3D mode generates the
    full helical path. The conductor cross-section is handled by
    ``cad.get_names()``.
    """
    logger.info(f"Loading Helix geometry: {cad.name}")
    logger.debug(f"Helix_Gmsh: mname={mname}, gname={gname}, is2D={is2D}")
    prefix = ""
    if mname:
        prefix = mname
    return GeometryLoadResult(solid_names=cad.get_names(prefix, is2D, verbose))

def Insert_Gmsh(
    mname: str, cad: Insert.Insert, gname: str, is2D: bool, verbose: bool = False
) -> GeometryLoadResult:
    """Load complete magnet insert assembly and convert to Gmsh representation.

    Processes a full Insert assembly which may contain multiple helices,
    rings, current leads, and other components. Aggregates all components
    into a unified Gmsh representation with proper physical groups.

    Parameters
    ----------
    mname : str
        Name prefix for all generated objects. Important for
        distinguishing multiple inserts in a magnet site.
    cad : python_magnetgeo.Insert.Insert
        Insert assembly geometry from python_magnetgeo. Contains
        collections of helices, rings, screens, and other components.
    gname : str
        Gmsh model name for tracking.
    is2D : bool
        If True, generate a 2D axisymmetric model (faster, suitable for
        axisymmetric problems); if False, generate the full 3D geometry
        (required for non-axisymmetric features like current leads).
    verbose : bool, optional
        Enable detailed output showing each component as processed.

    Returns
    -------
    GeometryLoadResult
        ``solid_names`` (tuple of all solid names from all components),
        ``channels`` (aggregated list of cooling channels from all parts)
        and ``isolants`` (combined dict of all electrical isolants).

    Raises
    ------
    ValidationError
        If the Insert assembly is invalid or contains invalid component
        geometries.
    ValueError
        If the Insert contains unsupported component types.

    Examples
    --------
    >>> from python_magnetgeo import Insert
    >>> insert = Insert.from_yaml("HL-31.yaml")
    >>> result = Insert_Gmsh("", insert, "HL31_model", is2D=True, verbose=True)
    >>> print(len(result.solid_names))
    15  # H1-H10 helices + 2 rings + leads + screens
    >>> print(result.channels)
    ['H1_Cooling', 'H2_Cooling', ..., 'Ring1_Channel']

    Notes
    -----
    Processes all helices sequentially, then rings, current leads and
    screens, aggregating channels and isolants from all components while
    maintaining component hierarchy in naming.

    See Also
    --------
    Helix_Gmsh : Individual helix processing.
    """
    logger.info(f"Loading Insert geometry: {cad.name}")
    logger.debug(f"Insert_Gmsh: mname={mname}, gname={gname}, is2D={is2D}")
    logger.debug(f"cad.get_names: {cad.get_names(mname, is2D, verbose)}")
    
    solid_names=cad.get_names(mname, is2D, verbose)
    channels = cad.get_channels(mname)
    isolants = cad.get_isolants(mname)
    return GeometryLoadResult(solid_names=solid_names, channels=channels, isolants=isolants)

def Bitters_Gmsh(
    mname: str, cad: Bitters.Bitters, gname: str, is2D: bool, verbose: bool = False
) -> GeometryLoadResult:
    """Load collection of Bitter plates and convert to Gmsh representation.

    Processes multiple Bitter plates as a unified assembly, typically
    representing a resistive magnet stack. Maintains individual plate
    identities while aggregating results.

    Parameters
    ----------
    mname : str
        Name prefix for the entire Bitters assembly. Individual plates
        get additional suffixes.
    cad : python_magnetgeo.Bitters.Bitters
        Bitters collection from python_magnetgeo containing a list of
        individual Bitter plate geometries.
    gname : str
        Gmsh model name.
    is2D : bool
        Geometry dimensionality flag passed to each plate.
    verbose : bool, optional
        Enable detailed output for each plate processing.

    Returns
    -------
    GeometryLoadResult
        ``solid_names`` (concatenated tuple of solids from all plates),
        ``channels`` (combined list of all cooling channels) and
        ``isolants`` (merged dict of isolants from all plates).

    Raises
    ------
    ValidationError
        If any Bitter plate in the collection is invalid.

    Examples
    --------
    >>> from python_magnetgeo import Bitters
    >>> bitters = Bitters(magnets=[bitter1, bitter2, bitter3])
    >>> result = Bitters_Gmsh("Stack_", bitters, "model", is2D=True)
    >>> print(result.solid_names)
    ('Stack_B1_Conductor', 'Stack_B2_Conductor', 'Stack_B3_Conductor')

    Notes
    -----
    Plates are processed sequentially, preserving individual plate names
    while aggregating channels and isolants across all plates.

    See Also
    --------
    Bitter_Gmsh : Individual plate processing.
    """
    logger.info("Loading Bitters geometry collection")
    logger.debug(f"Bitters_Gmsh: mname={mname}, gname={gname}, is2D={is2D}")
    solid_names = []
    prefix = ""
    if mname:
        prefix = f"{mname}"

    for magnet in cad.magnets:
        _res = Bitter_Gmsh(f"{prefix}{magnet.name}", magnet, gname, is2D, verbose)
        logger.debug(f"Bitter_Gmsh result: {len(_res.solid_names)} solids")
        solid_names += _res.solid_names
        
    channels = cad.get_channels(mname)
    isolants = cad.get_isolants(mname)
    return GeometryLoadResult(solid_names=solid_names, channels=channels, isolants=isolants)


def Supras_Gmsh(
    mname: str, cad: Supras.Supras, gname: str, is2D: bool, verbose: bool = False
) -> GeometryLoadResult:
    """Load collection of superconducting coils and convert to Gmsh representation.

    Processes multiple Supra coils as a unified assembly, typically
    representing a superconducting magnet system with multiple coil
    sections.

    Parameters
    ----------
    mname : str
        Name prefix for the Supras assembly.
    cad : python_magnetgeo.Supras.Supras
        Supras collection from python_magnetgeo containing multiple Supra
        coil geometries.
    gname : str
        Gmsh model name.
    is2D : bool
        Geometry dimensionality flag.
    verbose : bool, optional
        Enable detailed output for each coil.

    Returns
    -------
    GeometryLoadResult
        Aggregated ``solid_names`` from all coils. ``channels`` and
        ``isolants`` are returned as empty lists (not aggregated per
        coil).

    Examples
    --------
    >>> from python_magnetgeo import Supras
    >>> supras = Supras(magnets=[supra1, supra2])
    >>> result = Supras_Gmsh("SC_", supras, "model", is2D=True)
    >>> print(result.solid_names)
    ('SC_Supra1_Conductor', 'SC_Supra2_Conductor')

    See Also
    --------
    Supra_Gmsh : Individual coil processing.
    """
    logger.info("Loading Supras geometry collection")
    logger.debug(f"Supras_Gmsh: mname={mname}, gname={gname}, is2D={is2D}")
    solid_names = []
    channels: list = []
    isolants: list = []

    prefix = ""
    if mname:
        prefix = f"{mname}"

    for magnet in cad.magnets:
        _res = Supra_Gmsh(f"{prefix}{magnet.name}", magnet, gname, is2D, verbose)
        solid_names += _res.solid_names
    return GeometryLoadResult(solid_names=solid_names, channels=channels, isolants=isolants)



def Magnet_Gmsh(
    mname: str, cad: Bitters.Bitters | Supras.Supras | Insert.Insert, gname: str, is2D: bool, verbose: bool = False
) -> GeometryLoadResult:
    """Generic magnet loader using dispatch pattern.

    Routes different magnet types to appropriate specialized loaders using
    the :data:`action_dict` dispatch table. Provides a unified interface
    for loading any supported magnet geometry type.

    Parameters
    ----------
    mname : str
        Name prefix for generated objects.
    cad : Bitter or Bitters or Supra or Supras or Helix or Insert or Assembly
        Magnet geometry object; its type is automatically detected and
        routed to the matching loader function.
    gname : str
        Gmsh model name.
    is2D : bool
        Geometry dimensionality flag.
    verbose : bool, optional
        Enable detailed output.

    Returns
    -------
    GeometryLoadResult
        Result from the appropriate type-specific loader, with ``name``
        set to ``cad.name``.

    Raises
    ------
    KeyError
        If ``type(cad)`` is not registered in :data:`action_dict`
        (unsupported geometry).
    ValidationError
        If geometry validation fails.

    Examples
    --------
    >>> from python_magnetgeo.utils import getObject
    >>> magnet = getObject("magnet_config.yaml")  # Auto-detects type
    >>> result = Magnet_Gmsh("", magnet, "model", is2D=True)

    See Also
    --------
    action_dict : Dispatch table mapping types to loaders.
    """
    pname = cad.name
    logger.info(f"Loading magnet: {pname}")
    logger.debug(f"Magnet_Gmsh: mname={mname}, gname={gname}, type={type(cad).__name__}")
    solid_names = []
    channels: list = []
    isolants: list = []

    # logger.debug(f'cad: {cad}, type={type(cad)}')
    _res = action_dict[type(cad)]["run"](mname, cad, pname, is2D, verbose)
    solid_names += _res.solid_names
    channels += _res.channels or []
    isolants += _res.isolants or []
    logger.debug(f"Magnet_Gmsh: {cad.name} processed [{len(solid_names)} solids]")
    return GeometryLoadResult(name=pname, solid_names=solid_names, channels=channels, isolants=isolants)


def Assembly_Gmsh(
    mname: str, cad: Assembly.Assembly, gname: str, is2D: bool, verbose: bool = False
) -> GeometryLoadResult:
    """Load complete measurement site with multiple magnets.

    Processes an Assembly (Measurement Site) containing multiple magnet
    assemblies positioned in space. Represents a complete experimental
    setup with field generation and measurement equipment.

    Parameters
    ----------
    mname : str
        Name prefix (typically empty for a top-level Assembly).
    cad : python_magnetgeo.Assembly.Assembly
        Assembly geometry from python_magnetgeo containing positioned
        magnet assemblies and measurement probes.
    gname : str
        Gmsh model name.
    is2D : bool
        Geometry dimensionality. Assemblies can be complex, so 2D mode
        may have limitations for non-axisymmetric arrangements.
    verbose : bool, optional
        Enable detailed output showing each magnet processed.

    Returns
    -------
    GeometryLoadResult
        ``solid_names`` (all solids from all magnets in the site) and
        ``channels``/``isolants`` (dicts describing the site's cooling
        channels and isolants).

    Raises
    ------
    ValidationError
        If the Assembly configuration is invalid.

    Examples
    --------
    >>> from python_magnetgeo import Assembly
    >>> site = Assembly.from_yaml("site_config.yaml")
    >>> result = Assembly_Gmsh("", site, "facility_model", is2D=False)
    >>> print(result.channels)
    {
        'Bitter_Stack': ['B1_Cooling', 'B2_Cooling'],
        'SC_Coil': ['SC1_Channel'],
        'Insert': ['H1_Cooling', ...]
    }

    Notes
    -----
    Processes each magnet via :func:`Magnet_Gmsh`, maintaining spatial
    relationships between magnets. Suitable for multi-magnet facilities.

    See Also
    --------
    Magnet_Gmsh : Individual magnet processing.
    """

    logger.info(f"Loading Assembly geometry: {cad.name}")
    logger.debug(f"Assembly_Gmsh: gname={gname}, is2D={is2D}")
    # logger.debug("Assembly Channels:", cad.get_channels())

    solid_names: list[str] = []
    Channels = cad.get_channels("")
    Isolants = cad.get_isolants("")

    for magnet in cad.magnets:
        _res = Magnet_Gmsh("", magnet, solid_names, is2D, verbose)
        solid_names += _res.solid_names

    logger.debug(f"Channels: {Channels}")
    logger.debug(f"Assembly_Gmsh: {cad.name} processed [{len(solid_names)} solids]")
    return GeometryLoadResult(solid_names=solid_names, channels=Channels, isolants=Isolants)


def MSite_Gmsh(
    mname: str, cad: Assembly.Assembly, gname: str, is2D: bool, verbose: bool = False
) -> GeometryLoadResult:
    """Deprecated: use :func:`Assembly_Gmsh` instead."""
    warnings.warn(
        "MSite_Gmsh() is deprecated, use Assembly_Gmsh() instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    return Assembly_Gmsh(mname, cad, gname, is2D, verbose)

action_dict: dict[type, _ActionEntry] = {
    Bitter: {"run": Bitter_Gmsh, "msg": "Bitter"},
    Bitters: {"run": Bitters_Gmsh, "msg": "Bitters"},
    Supra: {"run": Supra_Gmsh, "msg": "Supra"},
    Supras: {"run": Supras_Gmsh, "msg": "Supras"},
    Helix: {"run": Helix_Gmsh, "msg": "Helix"},
    Insert: {"run": Insert_Gmsh, "msg": "Insert"},
    Assembly: {"run": Assembly_Gmsh, "msg": "Assembly"},
}

def loadcfg(
    cfgfile: str, gname: str, is2D: bool, verbose: bool = False
) -> tuple[list[str], dict | list]:
    """Main entry point for loading any geometry configuration file.

    Loads a YAML geometry configuration file, automatically detects the
    geometry type, routes to the appropriate loader, and returns
    standardized results. This is the primary function users should call
    for loading geometries.

    Parameters
    ----------
    cfgfile : str
        Path to a YAML geometry configuration file. Must be valid
        python_magnetgeo format with a type annotation (e.g. ``!<Insert>``).
    gname : str
        Gmsh model name to use for this geometry.
    is2D : bool
        If True, generate a 2D axisymmetric model; if False, generate the
        full 3D geometry.
    verbose : bool, optional
        Enable detailed processing output showing each step of geometry
        loading and conversion.

    Returns
    -------
    solid_names : list of str
        All Gmsh solid object names created from the geometry.
    channels : dict or list
        Cooling channel definitions: a list for simple geometries
        (Bitter, Supra, Insert, Helix), a dict for complex assemblies
        (Assembly), or ``[]`` if the geometry has no channels.

    Raises
    ------
    ValidationError
        If the geometry file contains invalid data or fails
        python_magnetgeo validation checks.
    ValueError
        If the geometry type is not supported (not in :data:`action_dict`).

    Examples
    --------
    >>> # Load a simple Insert geometry
    >>> solids, channels = loadcfg("HL-31.yaml", "HL31_model", is2D=True)
    >>> print(f"Created {len(solids)} solids")
    Created 15 solids
    >>> print(f"Cooling channels: {channels}")
    Cooling channels: ['H1_Cooling', 'H2_Cooling', ..., 'Ring1_Channel']

    >>> # Load a complex Assembly
    >>> solids, channels = loadcfg("facility.yaml", "facility", is2D=False, verbose=True)
    >>> print(type(channels))
    <class 'dict'>
    >>> print(channels.keys())
    dict_keys(['Bitter_Stack', 'SC_Coil', 'Insert'])

    Notes
    -----
    Geometry type is detected from the YAML type annotation via
    :func:`python_magnetgeo.utils.getObject`. ``None`` channels are
    converted to an empty list for consistency.

    See Also
    --------
    action_dict : Supported geometry types and their loaders.
    GeometryLoadResult : Internal result structure.
    """
    logger.info(f"Loading configuration: {cfgfile}")
    logger.debug(f"loadcfg: gname={gname}, is2D={is2D}")

    try:
        cad = getObject(cfgfile)
        logger.info(f"Loaded {type(cad).__name__}: {cad.name}")
    except ValidationError as e:
        # Handle validation errors from python_magnetgeo
        logger.error(f"Validation error in {cfgfile}: {e}")
        raise
    
    logger.debug(f"Geometry type: {type(cad).__name__}")

    mname = ""
    if type(cad) not in action_dict:
        raise ValueError(
            f"Unsupported geometry type: {type(cad).__name__}. "
            f"Supported types: {', '.join(cls.__name__ for cls in action_dict)}"
        )
    result = action_dict[type(cad)]["run"](mname, cad, gname, is2D, verbose)
    logger.debug(f"Loader results: {len(result.solid_names)} solids, {len(result.channels) if result.channels else 0} channels")
    
    # Extract channels, handle None case
    channels = result.channels if result.channels is not None else []
    
    logger.info(f"Configuration loaded: {len(result.solid_names)} solids, {len(channels) if isinstance(channels, list) else 'dict'} channels")
    return (result.solid_names, channels)
