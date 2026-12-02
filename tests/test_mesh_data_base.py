import pytest
from python_magnetgeo.base import YAMLObjectBase, YAMLSerializableBase
from python_magnetgeo.visualization import VisualizableMixin

from python_magnetgmsh.axi.MeshAxiData import MeshAxiData
from python_magnetgmsh.m3d.MeshData import MeshData


@pytest.mark.parametrize("cls", [MeshAxiData, MeshData])
def test_mesh_settings_are_serializable_not_visualizable(cls):
    assert issubclass(cls, YAMLSerializableBase)
    assert not issubclass(cls, VisualizableMixin)
    assert not hasattr(cls, "plot_axisymmetric")


@pytest.mark.parametrize("cls", [MeshAxiData, MeshData])
def test_mesh_settings_yaml_tag_registered(cls):
    assert YAMLObjectBase.get_class(cls.yaml_tag) is cls


@pytest.mark.parametrize("cls", [MeshAxiData, MeshData])
def test_mesh_settings_from_dict_accepts_debug(cls):
    obj = cls.from_dict({"name": "mesh"}, debug=True)
    assert isinstance(obj, cls)
    assert obj.name == "mesh"


@pytest.mark.parametrize("cls", [MeshAxiData, MeshData])
def test_mesh_settings_yaml_round_trip(cls, tmp_path):
    path = tmp_path / "mesh.yaml"
    cls("mesh").dump(str(path))
    assert path.read_text().startswith(f"!<{cls.yaml_tag}>")

    loaded = cls.from_yaml(str(path))
    assert isinstance(loaded, cls)
    assert loaded.name == "mesh"
