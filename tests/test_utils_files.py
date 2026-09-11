from pathlib import Path

import pytest

from python_magnetgmsh.utils import files

FIXTURE_BOX_XAO = str(Path(__file__).parent / "fixtures" / "box.xao")


def test_load_xao_groups_single_solid_group():
    xml_dict = {
        "XAO": {
            "groups": {
                "group": [
                    {
                        "@name": "Bitter1",
                        "@dimension": "solid",
                        "@count": "1",
                        "element": {"@index": "0"},
                    }
                ]
            }
        }
    }
    vtags, stags, ltags = files.load_Xao_groups(xml_dict)
    assert vtags == {"Bitter1": [1]}
    assert stags == {}
    assert ltags == {}


def test_load_xao_groups_face_group_with_multiple_elements():
    xml_dict = {
        "XAO": {
            "groups": {
                "group": [
                    {
                        "@name": "CoolingSlit1",
                        "@dimension": "face",
                        "@count": "2",
                        "element": [{"@index": "3"}, {"@index": "7"}],
                    }
                ]
            }
        }
    }
    vtags, stags, ltags = files.load_Xao_groups(xml_dict)
    assert stags == {"CoolingSlit1": [4, 8]}
    assert vtags == {}
    assert ltags == {}


def test_load_xao_groups_edge_group():
    xml_dict = {
        "XAO": {
            "groups": {
                "group": [
                    {
                        "@name": "Edge1",
                        "@dimension": "edge",
                        "@count": "1",
                        "element": {"@index": "0"},
                    }
                ]
            }
        }
    }
    _vtags, _stags, ltags = files.load_Xao_groups(xml_dict)
    assert ltags == {"Edge1": [1]}


def test_load_xao_groups_multiple_mixed_dimension_groups():
    xml_dict = {
        "XAO": {
            "groups": {
                "group": [
                    {"@name": "V1", "@dimension": "solid", "@count": "1", "element": {"@index": "0"}},
                    {"@name": "S1", "@dimension": "face", "@count": "1", "element": {"@index": "1"}},
                    {"@name": "L1", "@dimension": "edge", "@count": "1", "element": {"@index": "2"}},
                ]
            }
        }
    }
    vtags, stags, ltags = files.load_Xao_groups(xml_dict)
    assert vtags == {"V1": [1]}
    assert stags == {"S1": [2]}
    assert ltags == {"L1": [3]}


def test_load_xao_groups_unknown_dimension_raises():
    xml_dict = {
        "XAO": {
            "groups": {
                "group": [
                    {
                        "@name": "Bad1",
                        "@dimension": "volume",
                        "@count": "1",
                        "element": {"@index": "0"},
                    }
                ]
            }
        }
    }
    with pytest.raises(RuntimeError):
        files.load_Xao_groups(xml_dict)


def test_load_xao_groups_ignores_non_group_keys():
    xml_dict = {"XAO": {"groups": {"@count": "0"}}}
    vtags, stags, ltags = files.load_Xao_groups(xml_dict)
    assert vtags == {}
    assert stags == {}
    assert ltags == {}


def test_load_xao_groups_shifts_indices_by_one():
    xml_dict = {
        "XAO": {
            "groups": {
                "group": [
                    {
                        "@name": "V1",
                        "@dimension": "solid",
                        "@count": "1",
                        "element": {"a": "0", "b": "9", "c": "99"},
                    }
                ]
            }
        }
    }
    vtags, _, _ = files.load_Xao_groups(xml_dict)
    assert sorted(vtags["V1"]) == [1, 10, 100]


def test_load_xao_imports_box_fixture(gmsh_session):
    GeomParams = {"Solid": (3, "solids"), "Face": (2, "face")}
    gname, (vtags, stags, ltags) = files.load_Xao(FIXTURE_BOX_XAO, GeomParams)
    assert gname == "Box_1"
    assert set(vtags.keys()) == {"Group_3"}
    assert set(stags.keys()) == {"Group_1", "Group_2"}
    assert ltags == {}
    assert len(gmsh_session.model.getEntities(3)) == 1
