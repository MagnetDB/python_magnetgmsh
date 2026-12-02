"""Tests for the Axi CAD of an Assembly with an air domain (axi.Assembly.gmsh_ids)."""

import pytest
from python_magnetgeo.Assembly import Assembly
from python_magnetgeo.Bitters import Bitters

from python_magnetgmsh.axi.Assembly import gmsh_ids


@pytest.mark.parametrize("thickslit", [False, True])
def test_gmsh_ids_bitters_with_air(gmsh_session, synthetic_bitter, thickslit):
    """The air fragment takes the Bitters surfaces only, not their crack curves."""
    bitters = Bitters("Bs", [synthetic_bitter], 90.0, 210.0)
    site = Assembly("site", [bitters], None, None, None, None)
    gmsh_session.model.add("site")

    ids, air = gmsh_ids(site, (8.0, 6.0), thickslit)

    assert len(ids) == 1
    assert air
    assert (2, air[0]) in gmsh_session.model.getEntities(2)
