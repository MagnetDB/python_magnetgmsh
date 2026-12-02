"""Tests for mesh.axi.check_physical_groups and the Bitters air domain (axi.Bitters)."""

import pytest
from python_magnetgeo.Bitters import Bitters

from python_magnetgmsh.axi.Bitters import gmsh_bcs, gmsh_ids
from python_magnetgmsh.mesh.axi import check_physical_groups


def _rectangle(gmsh_session, physical: bool) -> int:
    """Mesh a unit square, with or without a physical group; return its tag."""
    tag = gmsh_session.model.occ.addRectangle(0, 0, 0, 1, 1)
    gmsh_session.model.occ.synchronize()
    if physical:
        gmsh_session.model.addPhysicalGroup(2, [tag], name="square")
    gmsh_session.model.mesh.generate(2)
    return tag


def test_untagged_surface_is_reported(gmsh_session):
    """A meshed surface outside any physical group is returned with its elements."""
    gmsh_session.model.add("square")
    tag = _rectangle(gmsh_session, physical=False)

    untagged = check_physical_groups(2)

    assert [t for t, _ in untagged] == [tag]
    assert untagged[0][1] > 0


def test_tagged_surface_is_accepted(gmsh_session):
    """No report when every meshed surface belongs to a physical group."""
    gmsh_session.model.add("square")
    _rectangle(gmsh_session, physical=True)

    assert check_physical_groups(2) == []


@pytest.mark.parametrize("thickslit", [False, True])
def test_bitters_with_air_has_one_air_domain(gmsh_session, synthetic_bitter, thickslit):
    """Bitters builds a single air box: its plates must not add their own.

    Each plate used to receive the air data too, so its own air box (no
    physical group) overlapped the stack's one.
    """
    bitters = Bitters("Bs", [synthetic_bitter], 90.0, 210.0)
    gmsh_session.model.add("bitters")

    ids = gmsh_ids(bitters, (8.0, 6.0), thickslit)
    gmsh_bcs(bitters, "", ids, thickslit)
    gmsh_session.model.mesh.generate(2)

    assert check_physical_groups(2) == []
