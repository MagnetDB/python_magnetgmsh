"""3D mesh generation."""

import gmsh

from ..logging_config import get_logger
from ..m3d.MeshData import MeshData
from ..mesh.axi import MeshAlgo2D

logger = get_logger(__name__)

MeshAlgo3D = {
    "Delaunay": 1,
    "Automatic": 2,
    "Initial": 3,
    "Frontal": 4,
    "MMG3D": 7,
    "R-tree": 9,
    "HXT": 10,
}

def get_allowed_algo() -> list:
    """Get the names of the supported Gmsh 3D meshing algorithms.

    Returns
    -------
    list of str
        Algorithm names, keys of :data:`MeshAlgo3D`.
    """
    return list(MeshAlgo3D.keys())


def get_algo(name: str):
    """Get the Gmsh numeric id for a 3D meshing algorithm name.

    Parameters
    ----------
    name : str
        Algorithm name, one of :func:`get_allowed_algo`.

    Returns
    -------
    int
        Gmsh ``Mesh.Algorithm3D`` value.
    """
    return MeshAlgo3D[name]


def gmsh_msh(
    algo2d: str,
    algo3d: str,
    meshdata: MeshData,
    refinedboxes: list,
    air: bool = False,
    scaling: bool = False,
):
    """Generate the 3D mesh with a uniform default characteristic length.

    Parameters
    ----------
    algo2d : str
        2D surface meshing algorithm name, one of
        :func:`~python_magnetgmsh.mesh.axi.get_allowed_algo`.
    algo3d : str
        3D volume meshing algorithm name, one of :func:`get_allowed_algo`.
    meshdata : python_magnetgmsh.m3d.MeshData.MeshData
        Mesh size hypotheses; not yet used to size individual surfaces
        (a single global characteristic length is applied instead).
    refinedboxes : list
        Currently unused; kept for interface consistency with the 2D
        mesh generation path.
    air : bool, optional
        Currently unused; kept for interface consistency with the 2D
        mesh generation path.
    scaling : bool, optional
        Scale geometry from millimeters to meters before meshing.
    """

    meshdim = 3
    print(f"create 3D Gmsh mesh ({algo3d})", flush=True)
    gmsh.option.setNumber("Mesh.Algorithm", MeshAlgo2D[algo2d])  # select Automatic 2D algo
    gmsh.option.setNumber("Mesh.Algorithm3D", MeshAlgo3D[algo3d])  # select HXT 3D algo

    # scaling
    unit = 1
    if scaling:
        unit = 0.001
        gmsh.option.setNumber("Geometry.OCCScaling", unit)

    # TODO use mesh_dict to assign better lc to surfaces
    # Assign a mesh size to all the points:
    lcar1 = 80 * unit

    gmsh.model.occ.addPoint(0, 0, 0, lcar1)
    gmsh.model.occ.synchronize()

    gmsh.model.mesh.setSize(gmsh.model.getEntities(0), lcar1)

    # -clscale 0.01 Set mesh element size factor (Mesh.MeshSizeFactor)
    # -rand Set random perturbation factor (Mesh.RandomFactor)
    # -clcurv value Compute mesh element size from curvature, with value the target number of elements per 2*pi radians (Mesh.MeshSizeFromCurvature)
    gmsh.model.mesh.generate(meshdim)

