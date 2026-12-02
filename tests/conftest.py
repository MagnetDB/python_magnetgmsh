import gmsh
import pytest


@pytest.fixture
def gmsh_session():
    """Initialize and finalize a fresh Gmsh session for a single test."""
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    yield gmsh
    gmsh.finalize()


@pytest.fixture
def synthetic_bitter():
    """Small synthetic Bitter: one 20 mm section, end pieces, two cooling slits."""
    from python_magnetgeo.Bitter import Bitter
    from python_magnetgeo.Contour2D import Contour2D
    from python_magnetgeo.coolingslit import CoolingSlit
    from python_magnetgeo.ModelAxi import ModelAxi

    contour = Contour2D("slit", [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]])
    slits = [
        CoolingSlit(f"slit{i}", r, 0.0, 10, 2.0, 5.0, contour)
        for i, r in enumerate((120.0, 160.0))
    ]
    modelaxi = ModelAxi("helix", 10.0, [2.0], [10.0])
    return Bitter("B", [100.0, 200.0], [-15.0, 15.0], True, modelaxi, slits)
