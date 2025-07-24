# Configuration file for the Sphinx documentation builder.

# -- Project information

project = 'Penglai-Enclave'
copyright = '2021-2025, Penglai-Enclave'
author = 'Penglai-Enclave'

release = '0.1'
version = '0.1.0'

# -- General configuration

extensions = [
    'sphinx.ext.duration',
    'sphinx.ext.doctest',
    'sphinx.ext.autodoc',
    'sphinx.ext.autosummary',
    'sphinx.ext.intersphinx',
    'sphinxcontrib.mermaid',
    'myst_parser',
]

intersphinx_mapping = {
    'python': ('https://docs.python.org/3/', None),
    'sphinx': ('https://www.sphinx-doc.org/en/master/', None),
}
intersphinx_disabled_domains = ['std']

templates_path = ['_templates']

# -- Options for HTML output

html_theme = 'sphinx_rtd_theme'

# Static files (images, CSS, etc.)
html_static_path = ['_static', 'images']

# -- Options for EPUB output
epub_show_urls = 'footnote'
