import importlib.machinery
import types

import pytest

import python_magnetgmsh


def _fake_magnetgeo(*, spec=None, version=None):
    """Stand-in for the python_magnetgeo module, with a controllable __spec__/__version__."""
    module = types.ModuleType("python_magnetgeo")
    module.__spec__ = spec
    if version is not None:
        module.__version__ = version
    return module


def test_missing_installation_raises_clear_error(monkeypatch):
    fake = _fake_magnetgeo(spec=None)
    monkeypatch.setattr(python_magnetgmsh, "python_magnetgeo", fake)
    with pytest.raises(RuntimeError, match="doesn't appear to be installed"):
        python_magnetgmsh.check_magnetgeo_compatibility()


def test_missing_version_attr_raises_runtime_error(monkeypatch):
    spec = importlib.machinery.ModuleSpec(
        "python_magnetgeo", loader=None, origin="/fake/path/__init__.py"
    )
    fake = _fake_magnetgeo(spec=spec)
    monkeypatch.setattr(python_magnetgmsh, "python_magnetgeo", fake)
    with pytest.raises(RuntimeError, match="version cannot be determined"):
        python_magnetgmsh.check_magnetgeo_compatibility()


def test_compatible_version_does_not_raise(monkeypatch):
    spec = importlib.machinery.ModuleSpec(
        "python_magnetgeo", loader=None, origin="/fake/path/__init__.py"
    )
    fake = _fake_magnetgeo(spec=spec, version="1.2.3")
    monkeypatch.setattr(python_magnetgmsh, "python_magnetgeo", fake)
    python_magnetgmsh.check_magnetgeo_compatibility()


def test_incompatible_version_raises(monkeypatch):
    spec = importlib.machinery.ModuleSpec(
        "python_magnetgeo", loader=None, origin="/fake/path/__init__.py"
    )
    fake = _fake_magnetgeo(spec=spec, version="2.5.0")
    monkeypatch.setattr(python_magnetgmsh, "python_magnetgeo", fake)
    with pytest.raises(RuntimeError, match="requires python_magnetgeo"):
        python_magnetgmsh.check_magnetgeo_compatibility()
