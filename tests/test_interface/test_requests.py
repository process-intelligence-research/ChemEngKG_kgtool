"""Tests of the requests the interface sends, answered by a local stand-in for the backend."""

import base64
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from kgtool.interface import ChemKG


@pytest.fixture
def backend():
    """A server that records each GraphQL query and answers with its `status`."""

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            self.server.queries.append(json.loads(body)["query"])
            self.send_response(self.server.status)
            self.end_headers()
            self.wfile.write(b'{"data": {"ok": true}}')

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.queries, server.status = [], 200
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    yield server
    server.shutdown()
    thread.join()
    server.server_close()


@pytest.fixture
def chemkg(backend):
    return ChemKG(f"http://127.0.0.1:{backend.server_port}/graphql", "testgraph")


def field(query, name):
    return re.search(rf'{name}: "([^"]*)"', query).group(1)


def decoded(query, name):
    return base64.b64decode(field(query, name)).decode("utf-8")


def test_get_graphs(chemkg, backend):
    assert chemkg.getGraphs() == {"data": {"ok": True}}
    assert "getGraphs" in backend.queries[0]


def test_get_graph_names_the_graph(chemkg, backend):
    chemkg.getGraph()
    assert field(backend.queries[0], "graph") == "testgraph"


def test_run_sparql_encodes_the_query(chemkg, backend):
    chemkg.runSparql("SELECT *\nWHERE { ?s ?p ?o }")
    assert decoded(backend.queries[0], "query") == "SELECT * WHERE { ?s ?p ?o }"


def test_upload_turtle_from_text_and_file(chemkg, backend, tmp_path):
    path = tmp_path / "a.ttl"
    path.write_text("<a> <b> <ü> .", encoding="utf-8")
    chemkg.uploadTurtle("<a> <b> <ü> .")
    chemkg.uploadTurtle(str(path))
    assert [decoded(q, "file") for q in backend.queries] == ["<a> <b> <ü> ."] * 2


def test_upload_file(chemkg, backend, tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("content", encoding="utf-8")
    chemkg.uploadFile(str(path), "some-uri")
    query = backend.queries[0]
    assert field(query, "ext") == ".txt"
    assert field(query, "uri") == "some-uri"
    assert decoded(query, "file") == "content"


def test_delete_file(chemkg, backend):
    chemkg.deleteFile("file-uri")
    assert field(backend.queries[0], "fileURI") == "file-uri"


def test_error_status_raises(chemkg, backend):
    backend.status = 500
    with pytest.raises(Exception, match="returning code of 500"):
        chemkg.getGraphs()
