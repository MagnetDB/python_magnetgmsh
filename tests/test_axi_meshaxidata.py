"""MeshAxiData region names must match the 2D physical names created by gmsh_bcs."""

import logging

import pytest
from python_magnetgeo.Assembly import Assembly
from python_magnetgeo.Bitters import Bitters

from python_magnetgmsh.axi import Assembly as axi_assembly
from python_magnetgmsh.axi import Bitters as axi_bitters
from python_magnetgmsh.axi.MeshAxiData import MeshAxiData, createMeshAxiData


def _bitters_model(gmsh_session, bitter) -> Bitters:
    """Build the geometry and physical groups of a one-plate Bitters."""
    obj = Bitters("Bs", [bitter], 90.0, 210.0)
    gmsh_session.model.add("names")
    axi_bitters.gmsh_bcs(obj, "", axi_bitters.gmsh_ids(obj, ()))
    return obj


@pytest.mark.parametrize("in_assembly", [False, True])
def test_bitters_mesh_dict_matches_physical_names(gmsh_session, synthetic_bitter, in_assembly):
    """Every Bitter section gets a mesh size, standalone and inside an Assembly."""
    obj = Bitters("Bs", [synthetic_bitter], 90.0, 210.0)
    module = axi_bitters
    if in_assembly:
        obj = Assembly("site", [obj], None, None, None, None)
        module = axi_assembly
    gmsh_session.model.add("names")
    ids = module.gmsh_ids(obj, ())
    module.gmsh_bcs(obj, "", ids)

    names = {
        gmsh_session.model.getPhysicalName(dim, tag)
        for dim, tag in gmsh_session.model.getPhysicalGroups(2)
    }
    mesh_dict = MeshAxiData("names").default("", obj, ())

    assert names
    assert names <= set(mesh_dict)


def test_create_warns_on_stale_yaml(gmsh_session, synthetic_bitter, tmp_path, monkeypatch, caplog):
    """A loaded gmshaxidata file that sizes none of the surfaces is reported."""
    monkeypatch.chdir(tmp_path)
    obj = _bitters_model(gmsh_session, synthetic_bitter)
    # names written before the fix: one entry per sector (_S<i>)
    MeshAxiData("stale", "Delaunay", {"B_B1_S0": {"lc": 1.0}}).dump()

    with caplog.at_level(logging.WARNING):
        createMeshAxiData("", obj, (), "stale", "Delaunay")

    assert "stale.yaml" in caplog.text
    assert "B_B1" in caplog.text


def test_create_quiet_on_matching_yaml(gmsh_session, synthetic_bitter, tmp_path, monkeypatch, caplog):
    """A freshly generated, then reloaded, gmshaxidata file gives no warning."""
    monkeypatch.chdir(tmp_path)
    obj = _bitters_model(gmsh_session, synthetic_bitter)
    createMeshAxiData("", obj, (), "fresh", "Delaunay")
    caplog.clear()  # drop the "file not found" record of the first call

    with caplog.at_level(logging.WARNING):
        createMeshAxiData("", obj, (), "fresh", "Delaunay")

    assert "fresh.yaml" not in caplog.text
