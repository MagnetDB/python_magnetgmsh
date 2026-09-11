from pathlib import Path

import pytest

from python_magnetgmsh.mesh.groups import create_physicalbcs, create_physicalgroups
from python_magnetgmsh.utils import files

FIXTURE_BOX_XAO = str(Path(__file__).parent / "fixtures" / "box.xao")
GEOM_PARAMS_3D = {"Solid": (3, "solids"), "Face": (2, "face")}


def test_create_physicalgroups_from_box_fixture(gmsh_session):
    _, (vtags, stags, _ltags) = files.load_Xao(FIXTURE_BOX_XAO, GEOM_PARAMS_3D)

    create_physicalgroups(
        vtags, stags, [], GEOM_PARAMS_3D, hideIsolant=False, groupIsolant=False, is2D=False
    )

    groups = {
        gmsh_session.model.getPhysicalName(dim, tag): dim
        for dim, tag in gmsh_session.model.getPhysicalGroups()
    }
    assert groups == {"Group_3": 3, "Group_1": 2, "Group_2": 2}


def test_create_physicalgroups_hide_isolant_not_implemented():
    with pytest.raises(RuntimeError):
        create_physicalgroups(
            {}, {}, [], GEOM_PARAMS_3D, hideIsolant=True, groupIsolant=False, is2D=False
        )


def test_create_physicalbcs_groups_cooling_channels(gmsh_session):
    files.load_Xao(FIXTURE_BOX_XAO, GEOM_PARAMS_3D)
    bctags = {"iChannel1_0": [1], "iChannel1_1": [2], "Other": [3]}

    create_physicalbcs(
        bctags,
        GEOM_PARAMS_3D,
        groupCoolingChannels=True,
        Channels=[["iChannel1_0", "iChannel1_1"]],
        hideIsolant=False,
        groupIsolant=False,
    )

    assert bctags == {"Other": [3], "Channel0": [1, 2]}
    names = {
        gmsh_session.model.getPhysicalName(dim, tag)
        for dim, tag in gmsh_session.model.getPhysicalGroups()
    }
    assert names == {"Other", "Channel0"}
