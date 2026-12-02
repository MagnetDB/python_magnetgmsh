"""Tests for the Axi CAD of a helix chamfer (axi.Helix.gmsh_chamfer)."""

import pytest
from python_magnetgeo.Chamfer import Chamfer

from python_magnetgmsh.axi.Helix import gmsh_chamfer


@pytest.mark.parametrize("side", ["HP", "BP"])
@pytest.mark.parametrize("rside", ["rint", "rext"])
def test_gmsh_chamfer_builds_a_surface(gmsh_session, side, rside):
    """gmsh_chamfer reads Chamfer.length (was .l) and returns a plane surface."""
    gmsh_session.model.add("chamfer")
    chamfer = Chamfer(name="c1", side=side, rside=rside, alpha=30.0, length=5.0)

    surf = gmsh_chamfer(20.0, 100.0, chamfer)
    gmsh_session.model.occ.synchronize()

    assert (2, surf) in gmsh_session.model.getEntities(2)
