import gmsh
import pytest


@pytest.fixture
def gmsh_session():
    """Initialize and finalize a fresh Gmsh session for a single test."""
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    yield gmsh
    gmsh.finalize()
