import argparse

import pytest

from python_magnetgmsh.argparse_utils import (
    add_algo2d_arg,
    add_algo3d_arg,
    add_all_common_args,
    add_common_args,
    add_lc_arg,
    add_mesh_args,
    add_scaling_arg,
    add_show_arg,
    add_wd_arg,
)


def test_add_common_args_defaults():
    parser = argparse.ArgumentParser()
    add_common_args(parser)
    args = parser.parse_args([])
    assert args.debug is False
    assert args.verbose is False
    assert args.log is None


def test_add_common_args_explicit():
    parser = argparse.ArgumentParser()
    add_common_args(parser)
    args = parser.parse_args(["--debug", "--verbose", "--log", "out.log"])
    assert args.debug is True
    assert args.verbose is True
    assert args.log == "out.log"


def test_add_wd_arg_default():
    parser = argparse.ArgumentParser()
    add_wd_arg(parser)
    args = parser.parse_args([])
    assert args.wd == ""


def test_add_wd_arg_explicit():
    parser = argparse.ArgumentParser()
    add_wd_arg(parser)
    args = parser.parse_args(["--wd", "/data/meshes"])
    assert args.wd == "/data/meshes"


def test_add_show_arg_default():
    parser = argparse.ArgumentParser()
    add_show_arg(parser)
    args = parser.parse_args([])
    assert args.show is False


def test_add_show_arg_explicit():
    parser = argparse.ArgumentParser()
    add_show_arg(parser)
    args = parser.parse_args(["--show"])
    assert args.show is True


def test_add_scaling_arg_default():
    parser = argparse.ArgumentParser()
    add_scaling_arg(parser)
    args = parser.parse_args([])
    assert args.scaling is False


def test_add_scaling_arg_explicit():
    parser = argparse.ArgumentParser()
    add_scaling_arg(parser)
    args = parser.parse_args(["--scaling"])
    assert args.scaling is True


def test_add_lc_arg_default():
    parser = argparse.ArgumentParser()
    add_lc_arg(parser)
    args = parser.parse_args([])
    assert args.lc is False


def test_add_lc_arg_explicit():
    parser = argparse.ArgumentParser()
    add_lc_arg(parser)
    args = parser.parse_args(["--lc"])
    assert args.lc is True


def test_add_algo2d_arg_default():
    parser = argparse.ArgumentParser()
    add_algo2d_arg(parser, ["Delaunay", "MeshAdapt"])
    args = parser.parse_args([])
    assert args.algo2d == "Delaunay"


def test_add_algo2d_arg_explicit_choice():
    parser = argparse.ArgumentParser()
    add_algo2d_arg(parser, ["Delaunay", "MeshAdapt"])
    args = parser.parse_args(["--algo2d", "MeshAdapt"])
    assert args.algo2d == "MeshAdapt"


def test_add_algo2d_arg_invalid_choice_exits():
    parser = argparse.ArgumentParser()
    add_algo2d_arg(parser, ["Delaunay", "MeshAdapt"])
    with pytest.raises(SystemExit):
        parser.parse_args(["--algo2d", "NotAnAlgo"])


def test_add_algo3d_arg_default():
    parser = argparse.ArgumentParser()
    add_algo3d_arg(parser, ["HXT", "Delaunay"])
    args = parser.parse_args([])
    assert args.algo3d == "HXT"


def test_add_algo3d_arg_explicit_choice():
    parser = argparse.ArgumentParser()
    add_algo3d_arg(parser, ["HXT", "Delaunay"])
    args = parser.parse_args(["--algo3d", "Delaunay"])
    assert args.algo3d == "Delaunay"


def test_add_mesh_args_requires_algo2d_choices():
    parser = argparse.ArgumentParser()
    with pytest.raises(ValueError):
        add_mesh_args(parser, include_algo2d=True)


def test_add_mesh_args_requires_algo3d_choices():
    parser = argparse.ArgumentParser()
    with pytest.raises(ValueError):
        add_mesh_args(parser, algo2d_choices=["Delaunay"], include_algo3d=True)


def test_add_mesh_args_full_combination():
    parser = argparse.ArgumentParser()
    add_mesh_args(
        parser,
        algo2d_choices=["Delaunay"],
        algo3d_choices=["HXT"],
        include_algo2d=True,
        include_algo3d=True,
    )
    args = parser.parse_args(["--scaling", "--lc", "--algo2d", "Delaunay", "--algo3d", "HXT"])
    assert args.scaling is True
    assert args.lc is True
    assert args.algo2d == "Delaunay"
    assert args.algo3d == "HXT"


def test_add_all_common_args():
    parser = argparse.ArgumentParser()
    add_all_common_args(parser)
    args = parser.parse_args(["--debug", "--wd", "/data", "--show"])
    assert args.debug is True
    assert args.wd == "/data"
    assert args.show is True
