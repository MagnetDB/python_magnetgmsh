"""Sphinx configuration for python_magnetgmsh documentation."""

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

import python_magnetgmsh

# -- Project information -----------------------------------------------

project = "Python Magnet Gmsh"
copyright = "2026, Christophe Trophime"
author = "Christophe Trophime"
version = python_magnetgmsh.__version__
release = python_magnetgmsh.__version__

# -- General configuration -----------------------------------------------

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx.ext.intersphinx",
]

source_suffix = {
    ".md": "markdown",
    # autosummary's stub-page generator only writes .rst files, so this
    # must stay registered even though no .rst pages are hand-authored.
    ".rst": "restructuredtext",
}
master_doc = "index"
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

# -- Napoleon (NumPy-style docstrings) -----------------------------------

napoleon_google_docstring = False
napoleon_numpy_docstring = True

# -- Autosummary ----------------------------------------------------------

autosummary_generate = True

# -- Intersphinx ------------------------------------------------------------

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "numpy": ("https://numpy.org/doc/stable/", None),
    "pandas": ("https://pandas.pydata.org/docs/", None),
    "scipy": ("https://docs.scipy.org/doc/scipy/", None),
    "matplotlib": ("https://matplotlib.org/stable/", None),
}

# -- Options for HTML output -------------------------------------------

html_theme = "sphinx_rtd_theme"
