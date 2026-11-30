"""Tests for the Axi CAD of a Bitter plate with cooling slits (axi.Bitter.gmsh_ids)."""

import pytest

from python_magnetgmsh.axi.Bitter import gmsh_ids


@pytest.mark.parametrize("thickslit", [False, True])
def test_gmsh_ids_with_cooling_slits(gmsh_session, synthetic_bitter, thickslit):
    """gmsh_ids builds the conductor pieces in both slit modes (thin: cracks)."""
    gmsh_session.model.add("bitter")
    ids, cracks, air = gmsh_ids(synthetic_bitter, (), thickslit)

    assert ids
    assert air == ()
    if thickslit:
        assert cracks == []
    else:
        assert cracks
