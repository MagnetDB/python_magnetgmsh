import gmsh

from python_magnetgmsh.utils.medit import (
    apply_medit_physical_names,
    parse_medit_markers,
)

MEDIT_CONTENT = """MeshVersionFormatted 2
Dimension 3
Vertices
4
0.0 0.0 0.0 0
1.0 0.0 0.0 0
0.0 1.0 0.0 0
0.0 0.0 1.0 0
Tetrahedra
1
1 2 3 4 7
Triangles
1
1 2 3 5
End
"""

MARKER_CONTENT = """C 7  =  HL-37_H1.mesh
F 5 = R1_BP
"""


def test_parse_medit_markers(tmp_path):
    marker_file = tmp_path / "markers.txt"
    marker_file.write_text(MARKER_CONTENT)

    volume_names, surface_names = parse_medit_markers(str(marker_file))

    assert volume_names == {7: "HL-37_H1"}
    assert surface_names == {5: "R1_BP"}


def test_parse_medit_markers_skips_unrecognized(tmp_path):
    marker_file = tmp_path / "markers.txt"
    marker_file.write_text("C 1 = Vol1\nX 2 = Unknown\n\nF 3 = Surf1\n")

    volume_names, surface_names = parse_medit_markers(str(marker_file))

    assert volume_names == {1: "Vol1"}
    assert surface_names == {3: "Surf1"}


def test_apply_medit_physical_names(tmp_path):
    mesh_file = tmp_path / "test.mesh"
    mesh_file.write_text(MEDIT_CONTENT)

    gmsh.initialize()
    try:
        gmsh.open(str(mesh_file))

        apply_medit_physical_names({7: "HL-37_H1"}, {5: "R1_BP"})

        assert gmsh.model.getPhysicalName(3, 7) == "HL-37_H1"
        assert gmsh.model.getPhysicalName(2, 5) == "R1_BP"
    finally:
        gmsh.finalize()


def test_apply_medit_physical_names_unmapped_marker_left_unnamed(tmp_path):
    mesh_file = tmp_path / "test.mesh"
    mesh_file.write_text(MEDIT_CONTENT)

    gmsh.initialize()
    try:
        gmsh.open(str(mesh_file))

        apply_medit_physical_names({}, {})

        assert (3, 7) in gmsh.model.getPhysicalGroups()
        assert gmsh.model.getPhysicalName(3, 7) == ""
    finally:
        gmsh.finalize()
