"""Tests for the interface."""

import os

import pytest
import requests

from kgtool.interface import ChemKG, connect, dev_url

chemkg = ChemKG.dev()  # .dev()  ### defaults to dev_url and default_graph


def server_is_running():
    try:
        requests.get(dev_url, timeout=2)
    except requests.ConnectionError:
        return False
    return True


needs_server = pytest.mark.skipif(
    not server_is_running(),
    reason=f"needs a running ChemEngKG backend at {dev_url}",
)


@pytest.mark.parametrize(
    ("options", "result"),
    [
        ("Test Options 1", 0),
        ("Test Options 2", 0),
        ("Test Options 3", 0),
    ],
)
def test_connect(options, result):
    """Test with parametrization."""

    assert connect(options) == result


@needs_server
def test_uploadTurtle():
    # will raise Exception on err
    absolute_path = os.path.dirname(__file__)
    file_path = os.path.join(absolute_path, "query2.ttl")

    assert (
        chemkg.uploadTurtle(
            file_path,
        )
        is not None
    )


@needs_server
def test_uploadFile():
    # will raise Exception on err
    absolute_path = os.path.dirname(__file__)
    file_path = os.path.join(absolute_path, "query2.ttl")

    assert (
        chemkg.uploadFile(
            file_path,
            "query22_DOI",
        )
        is not None
    )


@needs_server
def test_getGraphs():
    assert chemkg.getGraphs() is not None


@needs_server
def test_getGraph():
    assert chemkg.getGraph() is not None


@needs_server
def test_runSparql():
    assert chemkg.runSparql("SELECT * WHERE { ?s ?p ?o } LIMIT 10") is not None
