# encoding: UTF-8

"""Enable to define mesh hypothesis (aka params) for Gmsh surfacic and volumic meshes"""

from __future__ import annotations

import os
import re
from pathlib import Path

import yaml
from python_magnetgeo.Assembly import Assembly
from python_magnetgeo.base import YAMLSerializableBase
from python_magnetgeo.Bitter import Bitter
from python_magnetgeo.Bitters import Bitters
from python_magnetgeo.enums import DetailLevel
from python_magnetgeo.Helix import Helix

# Load Modules for geometrical Objects
from python_magnetgeo.Insert import Insert
from python_magnetgeo.Ring import Ring
from python_magnetgeo.Screen import Screen
from python_magnetgeo.Supra import Supra
from python_magnetgeo.Supras import Supras

from ..logging_config import get_logger

logger = get_logger(__name__)


ObjectType = Assembly | Bitters | Supras | Insert | Bitter | Supra | Screen | Helix | Ring


class MeshAxiData(YAMLSerializableBase):
    """2D axisymmetric mesh size (characteristic length) hypotheses, by region.

    Mesh hypotheses (in the Salome sense) are stored per surface region,
    keyed by the region's physical group name (as produced by the
    geometry object's ``get_names()``), each mapping to a dict with a
    ``lc`` characteristic length [mm]. Instances are loaded from / saved
    to a YAML file via :class:`~python_magnetgeo.base.YAMLSerializableBase`
    (``from_yaml`` / :meth:`dump`), or built from scratch with
    :meth:`default`.

    Attributes
    ----------
    name : str
        Name of this mesh data set (also used as the default YAML
        filename stem).
    algosurf : str
        Gmsh 2D surface meshing algorithm name (e.g. ``"BLSURF"``).
    mesh_dict : dict
        Mapping of region name to ``{"lc": characteristic_length}``.
    """

    yaml_tag = "MeshAxiData"

    def __init__(
        self,
        name: str,
        algosurf: str = "BLSURF",
        mesh_dict: dict | None = None,
    ):
        """Initialize a MeshAxiData instance.

        Parameters
        ----------
        name : str
            Name of this mesh data set.
        algosurf : str, optional
            Gmsh 2D surface meshing algorithm name, by default ``"BLSURF"``.
        mesh_dict : dict, optional
            Initial region-to-mesh-size mapping; empty dict if ``None``.
        """
        self.name = name
        self.algosurf = algosurf

        # depending of geometry type
        self.mesh_dict = mesh_dict if mesh_dict is not None else {}

    def __repr__(self):
        """One-liner: repr string for a MeshAxiData instance."""
        return f"{self.__class__.__name__}(name={self.name!r}, algosurf={self.algosurf!r}, mesh_dict={self.mesh_dict!r})"

    def algo2d(self, algosurf):
        """One-liner: set the 2D surface meshing algorithm (not yet implemented)."""
        logger.warning("Setting surfacic mesh algorithm not implemented yet")

    def part_default(self, H: Helix | Bitter | Supra | Screen | Ring, addname: str = ""):
        """Get the default characteristic mesh length for a geometry part.

        Parameters
        ----------
        H : Helix or Bitter or Supra or Screen or Ring
            Geometry part providing ``get_lc()``.
        addname : str, optional
            Unused; kept for interface consistency with callers.

        Returns
        -------
        float
            Characteristic mesh length [mm] from ``H.get_lc()``.
        """
        logger.debug(f"part_default: name={H.name}, lc={H.get_lc}")
        return H.get_lc()

    def air_default(self, Data: tuple):
        """Get default characteristic mesh lengths for the air domain.

        Parameters
        ----------
        Data : tuple
            ``(r0_air, z0_air, dr_air, dz_air)`` air domain box [mm], as
            returned by :func:`~python_magnetgmsh.axi.Air.gmsh_air`.

        Returns
        -------
        list of float
            ``[infty, Biotshell]``: characteristic mesh length [mm] for
            the far-field boundary and for the Biot-Savart shell region.
        """

        # Retreive main characteristics
        width = (10 * Data[2]) / 5
        physsize = min(width / 50.0, 80)

        # Params for InfR1
        infty = physsize

        # Params for BiotShell
        Biotshell = Data[3] / 50.0

        return [infty, Biotshell]

    def default(
        self,
        mname: str,
        Object: ObjectType,
        Air: tuple,
        workingDir: str = "",
        debug: bool = False,
    ):
        """Build default mesh size hypotheses for a geometry object and store them.

        Recurses into composite geometries (Assembly, Bitters, Supras) by
        calling itself on each contained magnet; for a single magnet
        (Screen, Bitter, Supra, Insert) it derives one region name per
        surface part (accounting for Supra's ``DetailLevel``) and assigns
        each the part's default characteristic length via
        :meth:`part_default`. Adds ``"Air"`` and ``"Biot"`` entries if
        ``Air`` is given.

        Parameters
        ----------
        mname : str
            Name prefix used to build region names.
        Object : ObjectType
            Geometry object to build mesh hypotheses for.
        Air : tuple
            Air domain box, as returned by
            :func:`~python_magnetgmsh.axi.Air.gmsh_air`; pass an empty
            tuple to skip air mesh hypotheses.
        workingDir : str, optional
            Unused directly here; passed through to recursive calls.
        debug : bool, optional
            Enable verbose part-name resolution for Bitter/Insert/Supra.

        Returns
        -------
        dict
            The resulting ``mesh_dict``, also stored on ``self.mesh_dict``.

        Raises
        ------
        RuntimeError
            If a Supra's ``detail`` is not one of the known
            :class:`~python_magnetgeo.enums.DetailLevel` values.
        """

        logger.info(f"Creating default MeshAxiData for {Object.name}")
        logger.debug(f"mname={mname}, Air={Air}, workingDir={workingDir}")
        mesh_dict = {}

        if isinstance(Object, Assembly):
            logger.debug(f"Creating MeshAxiData for Assembly {Object.name}")
            for magnet in Object.magnets:
                _tmp = self.default(magnet.name, magnet, (), workingDir)
                mesh_dict.update(_tmp)
        elif isinstance(Object, Bitters):
            logger.debug(f"Creating MeshAxiData for Bitters {Object.name}")
            # same plate prefix as Bitters.gmsh_bcs: "<mname>_<plate>" in an Assembly
            prefix = f"{mname}_" if mname else ""
            for magnet in Object.magnets:
                _tmp = self.default(f"{prefix}{magnet.name}", magnet, (), workingDir)
                mesh_dict.update(_tmp)
        elif isinstance(Object, Supras):
            logger.debug(f"Creating MeshAxiData for Supras {Object.name}")
            for magnet in Object.magnets:
                _tmp = self.default(magnet.name, magnet, (), workingDir)
                mesh_dict.update(_tmp)
        elif isinstance(Object, Screen):
            hypname = ""
            if mname:
                hypname = f"{mname}_"
            logger.debug(f"Creating MeshAxiData for Screen {Object.name}, hypname={hypname}")
            hypoths = self.part_default(Object, f"{hypname}{Object.name}_Screen")
            mesh_dict[f"{hypname}{Object.name}_Screen"] = {"lc": hypoths}

        elif isinstance(Object, Bitter):
            hypname = ""
            if mname:
                hypname = f"{mname}"
            logger.debug(f"Creating MeshAxiData for Bitter {Object.name}, hypname={hypname}")
            psnames = Object.get_names(hypname, is2D=True, verbose=debug)
            logger.debug(f"Bitter parts: {psnames}")
            # physical names of Bitter.gmsh_bcs: one per section, sector suffix _S<i> dropped
            hypoths_names = [re.sub(r"_S\d+", "", psname) for psname in psnames]
            hypoths_names = list(set(hypoths_names))
            hypoths = self.part_default(Object, hypoths_names[0])
            for psname in hypoths_names:
                logger.debug(f"  Setting mesh params for: {psname}")
                mesh_dict[psname] = {"lc": hypoths}

        elif isinstance(Object, Supra):
            logger.debug(f"Creating MeshAxiData for Supra {Object.name}")
            hypname = ""
            if mname:
                hypname = f"{mname}_"
            logger.debug(f"Supra hypname: {hypname}{Object.name}")

            if Object.detail == DetailLevel.NONE:
                hypoths = self.part_default(Object, f"{hypname}{Object.name}")
                mesh_dict[f"{hypname}{Object.name}"] = {"lc": hypoths}

            # (_i, _dp, _p, _i_dp, _Mandrin, _Sc, _Du)
            elif Object.detail == DetailLevel.DBLPANCAKE:
                hypoths = self.part_default(Object, f"{hypname}{Object.name}_dp")
                n_dp = len(Object.get_magnet_struct().dblpancakes)
                for i in range(n_dp):
                    mesh_dict[f"{hypname}{Object.name}_dp{i}"] = {"lc": hypoths}
                hypoths = self.part_default(Object, f"{hypname}{Object.name}_i")
                for i in range(n_dp - 1):
                    mesh_dict[f"{hypname}{Object.name}_i{i}"] = {"lc": hypoths}

            elif Object.detail == DetailLevel.PANCAKE:
                n_dp = len(Object.get_magnet_struct().dblpancakes)
                hypoths = self.part_default(Object, f"{hypname}{Object.name}_dp_p")
                for i in range(n_dp):
                    mesh_dict[f"{hypname}{Object.name}_dp{i}_p0"] = {"lc": hypoths}
                    mesh_dict[f"{hypname}{Object.name}_dp{i}_p1"] = {"lc": hypoths}
                hypoths = self.part_default(Object, f"{hypname}{Object.name}_dp_i")
                for i in range(n_dp):
                    mesh_dict[f"{hypname}{Object.name}_dp{i}_i"] = {"lc": hypoths}
                hypoths = self.part_default(Object, f"{hypname}{Object.name}_i")
                for i in range(n_dp - 1):
                    mesh_dict[f"{hypname}{Object.name}_i{i}"] = {"lc": hypoths}

            elif Object.detail == DetailLevel.TAPE:
                n_dp = len(Object.get_magnet_struct().dblpancakes)
                hypoths = self.part_default(Object, f"{hypname}{Object.name}_dp_p_Mandrin")
                for i in range(n_dp):
                    mesh_dict[f"{hypname}{Object.name}_dp{i}_p0_Mandrin"] = {"lc": hypoths}
                    mesh_dict[f"{hypname}{Object.name}_dp{i}_p1_Mandrin"] = {"lc": hypoths}
                hypoths = self.part_default(Object, f"{hypname}{Object.name}_dp_p_t_SC")
                for i in range(n_dp):
                    n_dp_tape = Object.get_magnet_struct().dblpancakes[i].pancake.getN()
                    for j in range(n_dp_tape):
                        mesh_dict[f"{hypname}{Object.name}_dp{i}_p0_t{j}_SC"] = {"lc": hypoths}
                        mesh_dict[f"{hypname}{Object.name}_dp{i}_p1_t{j}_SC"] = {"lc": hypoths}
                hypoths = self.part_default(Object, f"{hypname}{Object.name}_dp_p_t_Duromag")
                for i in range(n_dp):
                    n_dp_tape = Object.get_magnet_struct().dblpancakes[i].pancake.getN()
                    for j in range(n_dp_tape):
                        mesh_dict[f"{hypname}{Object.name}_dp{i}_p0_t{j}_Duromag"] = {"lc": hypoths}
                        mesh_dict[f"{hypname}{Object.name}_dp{i}_p1_t{j}_Duromag"] = {"lc": hypoths}
                hypoths = self.part_default(Object, f"{hypname}{Object.name}_dp_i")
                for i in range(n_dp):
                    mesh_dict[f"{hypname}{Object.name}_dp{i}_i"] = {"lc": hypoths}
                hypoths = self.part_default(Object, f"{hypname}{Object.name}_i")
                for i in range(n_dp - 1):
                    mesh_dict[f"{hypname}{Object.name}_i{i}"] = {"lc": hypoths}

            else:
                raise RuntimeError(
                    f"MeshAxiData: Unknow detail level ({Object.detail}) for Supra {Object.name}"
                )

        elif isinstance(Object, Insert):
            logger.debug(f"Creating MeshAxiData for Insert {Object.name}")
            psnames = Object.get_names(mname, is2D=True, verbose=debug)
            logger.debug(f"Insert parts: {psnames}")
            num = 0
            for i, H in enumerate(Object.helices):
                logger.debug(f"MeshAxiData for Helix: {H.name}, nturns={len(H.modelaxi.turns)}")

                psname = re.sub(r"_Cu\d+", "", psnames[num])
                hypoths = self.part_default(H, psname)
                for n in range(len(H.modelaxi.turns) + 2):
                    mesh_dict[psnames[num]] = {"lc": hypoths}
                    num += 1

            for i, R in enumerate(Object.rings):
                logger.debug(f"MeshAxiData for Ring: {R.name}")
                hypoths = self.part_default(R, psnames[i + num])
                mesh_dict[psnames[i + num]] = {"lc": hypoths}

        if Air:
            logger.debug("Creating MeshAxiData for Air domain")
            [Air_, Biot_] = self.air_default(Air)
            mesh_dict["Air"] = {"lc": Air_}
            mesh_dict["Biot"] = {"lc": Biot_}
        else:
            logger.debug("No Air domain defined")

        self.mesh_dict = mesh_dict
        return mesh_dict

    @classmethod
    def from_dict(cls, values: dict, debug: bool = False):
        """Build a MeshAxiData instance from a plain dict.

        Parameters
        ----------
        values : dict
            Mapping with optional ``"name"``, ``"algosurf"`` and
            ``"mesh_dict"`` keys.
        debug : bool, optional
            Unused; kept for interface consistency.

        Returns
        -------
        MeshAxiData
            New instance built from ``values``.
        """
        name = values.get("name", "")
        algosurf = values.get("algosurf", "BLSURF")
        mesh_dict = values.get("mesh_dict", {})
        return cls(
            name,
            algosurf,
            mesh_dict,
        )

    def dump(self, filename: str | None = None):
        """Save this MeshAxiData to a YAML file, tagged for round-trip loading.

        Parameters
        ----------
        filename : str, optional
            Output path. Defaults to ``"{self.name}.yaml"``.

        Raises
        ------
        FileExistsError
            If the target file already exists.
        """
        if filename is None:
            filename = f"{self.name}.yaml"

        path = Path(filename)
        if path.exists():
            raise FileExistsError(f"{filename} already exists")

        # Use yaml.dump(self) to include the YAML tag for proper deserialization
        path.write_text(yaml.dump(self, default_flow_style=False, sort_keys=False))

        logger.info(f"MeshAxiData saved: {filename}")


def _warn_unsized_surfaces(meshdata: MeshAxiData, filename: str) -> None:
    """Warn about 2D physical names of the current Gmsh model missing from a loaded mesh_dict."""
    import gmsh

    if not gmsh.isInitialized():
        return
    names = {gmsh.model.getPhysicalName(dim, tag) for dim, tag in gmsh.model.getPhysicalGroups(2)}
    missing = sorted(names - set(meshdata.mesh_dict))
    if missing:
        logger.warning(
            f"{filename}.yaml has no mesh size for {len(missing)} of the {len(names)} "
            f"physical surfaces (e.g. {', '.join(missing[:3])}): they get the default "
            f"size. The file may predate a naming change; delete {filename}.yaml to "
            "regenerate it."
        )


# add a wd args?
def createMeshAxiData(prefix: str, Object, AirData: tuple, filename: str, algo2d: str):
    """Load MeshAxiData from ``{filename}.yaml`` if present, else create and save defaults.

    A loaded file is checked against the 2D physical names of the current
    Gmsh model: surfaces it does not size are reported with a warning.

    Parameters
    ----------
    prefix : str
        Name prefix passed to :meth:`MeshAxiData.default` when defaults
        must be generated.
    Object : ObjectType
        Geometry object to build default mesh hypotheses for if no
        existing YAML file is found.
    AirData : tuple
        Air domain box passed through to :meth:`MeshAxiData.default`.
    filename : str
        Base filename (without ``.yaml`` extension) to load from / save
        to.
    algo2d : str
        Gmsh 2D surface meshing algorithm name, used as ``algosurf`` when
        creating a new instance.

    Returns
    -------
    MeshAxiData
        The loaded or newly created and saved instance.

    Raises
    ------
    RuntimeError
        If ``{filename}.yaml`` exists but fails to parse, or if loading
        fails for any other unexpected reason.
    """
    from python_magnetgeo.utils import ObjectLoadError

    logger.info(f"Loading/creating MeshAxiData: {filename}")
    logger.debug(f"Working directory: {os.getcwd()}")

    loaded = False
    try:
        _MeshData = MeshAxiData.from_yaml(f"{filename}.yaml")
        logger.info(f"Loaded existing MeshAxiData from {filename}.yaml")
        loaded = True

    # Catch all I/O and parsing errors raised by the library
    except ObjectLoadError as e:
        # Determine the specific cause based on the error message
        is_file_missing = "YAML file not found" in str(e)

        if is_file_missing:
            logger.info(f"MeshAxiData file not found, creating default: {filename}.yaml")
        else:
            # Catches the converted YAMLError (Failed to parse YAML)
            raise RuntimeError(f"*** Failed to parse YAML in {filename}: {e}")

        logger.debug("Generating default gmshaxidata")

        _MeshData = MeshAxiData(filename, algo2d)
        logger.debug("MeshAxiData instance created")

        _MeshData.default(prefix, Object, AirData)
        logger.debug("MeshAxiData defaults set")
        _MeshData.dump()
        logger.debug("MeshAxiData saved")

    except Exception as e:  # noqa: BLE001
        # Catch any *other* unexpected, non-loading errors
        raise RuntimeError(f"Failed to load MeshAxiData from {filename}: {e}")
    # add finaly section ??

    if loaded:
        _warn_unsized_surfaces(_MeshData, filename)
    return _MeshData
