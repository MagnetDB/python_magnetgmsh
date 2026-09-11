import pytest

from python_magnetgmsh import cfg


class FakeGeometry:
    """Stand-in for a python_magnetgeo geometry object (get_names/get_channels/get_isolants)."""

    def __init__(self, name, tierod=None, names=(), channels=None, isolants=None):
        self.name = name
        self.tierod = tierod
        self._names = names
        self._channels = channels
        self._isolants = isolants
        self.calls = {}

    def get_names(self, prefix, is2D, verbose):
        self.calls["get_names"] = (prefix, is2D, verbose)
        return self._names

    def get_channels(self, mname):
        self.calls["get_channels"] = mname
        return self._channels

    def get_isolants(self, mname):
        self.calls["get_isolants"] = mname
        return self._isolants


class FakeCollection:
    """Stand-in for a python_magnetgeo Bitters/Supras-like collection."""

    def __init__(self, name, magnets, channels=None, isolants=None):
        self.name = name
        self.magnets = magnets
        self._channels = channels
        self._isolants = isolants
        self.calls = {}

    def get_channels(self, mname):
        self.calls["get_channels"] = mname
        return self._channels

    def get_isolants(self, mname):
        self.calls["get_isolants"] = mname
        return self._isolants


def test_geometry_load_result_defaults():
    result = cfg.GeometryLoadResult()
    assert result.name is None
    assert result.solid_names == []
    assert result.channels is None
    assert result.isolants is None


def test_supra_gmsh_builds_result_and_passes_prefix():
    cad = FakeGeometry(
        "SC1", names=("SC1_Conductor",), channels=["SC1_Cooling"], isolants={"SC1_Iso": {}}
    )
    result = cfg.Supra_Gmsh("Insert_", cad, "model", is2D=True, verbose=True)
    assert result.solid_names == ("SC1_Conductor",)
    assert result.channels == ["SC1_Cooling"]
    assert result.isolants == {"SC1_Iso": {}}
    assert cad.calls["get_names"] == ("Insert_", True, True)
    assert cad.calls["get_channels"] == "Insert_"
    assert cad.calls["get_isolants"] == "Insert_"


def test_supra_gmsh_empty_mname_uses_empty_prefix():
    cad = FakeGeometry("SC1")
    cfg.Supra_Gmsh("", cad, "model", is2D=False)
    assert cad.calls["get_names"] == ("", False, False)


def test_bitter_gmsh_without_tierod_leaves_channels_untouched():
    cad = FakeGeometry("B1", tierod=None, names=("B1_Conductor",), channels=["B1_Cooling"])
    result = cfg.Bitter_Gmsh("", cad, "model", is2D=True)
    assert result.channels == ["B1_Cooling"]


def test_bitter_gmsh_with_tierod_appends_tierod_channel():
    cad = FakeGeometry("B1", tierod=object(), names=("B1_Conductor",), channels=["B1_Cooling"])
    result = cfg.Bitter_Gmsh("", cad, "model", is2D=True)
    assert result.channels == ["B1_Cooling", "B1_Tierod"]


def test_helix_gmsh_only_sets_solid_names():
    cad = FakeGeometry("H1", names=("H1_Conductor",))
    result = cfg.Helix_Gmsh("", cad, "model", is2D=False)
    assert result.solid_names == ("H1_Conductor",)
    assert result.channels is None
    assert result.isolants is None


def test_insert_gmsh_passes_through_all_fields():
    cad = FakeGeometry(
        "HL31", names=("H1", "H2", "Ring1"), channels=["H1_Cooling"], isolants={"Iso": {}}
    )
    result = cfg.Insert_Gmsh("Site_", cad, "model", is2D=True)
    assert result.solid_names == ("H1", "H2", "Ring1")
    assert result.channels == ["H1_Cooling"]
    assert result.isolants == {"Iso": {}}
    assert cad.calls["get_names"] == ("Site_", True, False)


def test_bitters_gmsh_aggregates_solid_names_and_uses_collection_channels():
    b1 = FakeGeometry("B1", names=("B1_Conductor",))
    b2 = FakeGeometry("B2", names=("B2_Conductor",))
    cad = FakeCollection("Stack", [b1, b2], channels=["Stack_Cooling"], isolants={"Stack_Iso": {}})
    result = cfg.Bitters_Gmsh("Site_", cad, "model", is2D=True)
    assert result.solid_names == ["B1_Conductor", "B2_Conductor"]
    assert result.channels == ["Stack_Cooling"]
    assert result.isolants == {"Stack_Iso": {}}
    assert b1.calls["get_names"] == ("Site_B1", True, False)
    assert b2.calls["get_names"] == ("Site_B2", True, False)
    assert cad.calls["get_channels"] == "Site_"


def test_supras_gmsh_aggregates_solid_names_but_channels_isolants_are_empty():
    s1 = FakeGeometry("SC1", names=("SC1_Conductor",))
    s2 = FakeGeometry("SC2", names=("SC2_Conductor",))
    cad = FakeCollection("Coils", [s1, s2])
    result = cfg.Supras_Gmsh("SC_", cad, "model", is2D=True)
    assert result.solid_names == ["SC1_Conductor", "SC2_Conductor"]
    assert result.channels == []
    assert result.isolants == []


def test_magnet_gmsh_dispatches_via_action_dict(monkeypatch):
    calls = []

    def fake_run(mname, cad, pname, is2D, verbose):
        calls.append((mname, cad, pname, is2D, verbose))
        return cfg.GeometryLoadResult(solid_names=["X"], channels=["C"], isolants=["I"])

    class FakeMagnetType:
        pass

    cad = FakeMagnetType()
    cad.name = "M1"

    monkeypatch.setitem(cfg.action_dict, FakeMagnetType, {"run": fake_run, "msg": "Fake"})

    result = cfg.Magnet_Gmsh("Pre_", cad, "model", is2D=True)

    assert calls == [("Pre_", cad, "M1", True, False)]
    assert result.name == "M1"
    assert result.solid_names == ["X"]
    assert result.channels == ["C"]
    assert result.isolants == ["I"]


def test_loadcfg_unsupported_type_raises_value_error(monkeypatch):
    class Unsupported:
        name = "mystery"

    monkeypatch.setattr(cfg, "getObject", lambda cfgfile: Unsupported())
    with pytest.raises(ValueError):
        cfg.loadcfg("whatever.yaml", "model", is2D=True)


def test_loadcfg_propagates_validation_error(monkeypatch):
    def raise_validation_error(cfgfile):
        raise cfg.ValidationError("bad geometry")

    monkeypatch.setattr(cfg, "getObject", raise_validation_error)
    with pytest.raises(cfg.ValidationError):
        cfg.loadcfg("whatever.yaml", "model", is2D=True)


def test_loadcfg_normalizes_none_channels_to_empty_list(monkeypatch):
    cad = FakeGeometry("H1", names=("H1_Conductor",))
    monkeypatch.setattr(cfg, "getObject", lambda cfgfile: cad)
    monkeypatch.setitem(cfg.action_dict, FakeGeometry, {"run": cfg.Helix_Gmsh, "msg": "Fake"})
    solids, channels = cfg.loadcfg("whatever.yaml", "model", is2D=True)
    assert solids == ("H1_Conductor",)
    assert channels == []
