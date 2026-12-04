import os
import sys
import types

import pytest

for name in ("cv2", "numpy", "pymongo", "PIL", "fuzzywuzzy", "scipy", "wand"):
    pytest.importorskip(name)

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import ocrutlis


def fake_catalogue(monkeypatch, names):
    products = types.SimpleNamespace(
        find=lambda *args: [{"name": n} for n in names],
        count_documents=lambda query: len(names),
    )
    client = types.SimpleNamespace(pfe=types.SimpleNamespace(products=products))
    monkeypatch.setattr(ocrutlis.pymongo, "MongoClient", lambda uri: client)
    monkeypatch.setenv("MONGO_URI", "mongodb://localhost")


def test_close_match_is_corrected(monkeypatch):
    fake_catalogue(monkeypatch, ["YAOURT AU FRUITS"])

    assert ocrutlis.autocorrect([{"pname": "YAOURT AU FRUIT5"}]) == [{"pname": "YAOURT AU FRUITS"}]


def test_empty_catalogue_keeps_the_scanned_names(monkeypatch):
    fake_catalogue(monkeypatch, [])

    assert ocrutlis.autocorrect([{"pname": "TAMPON EPONGE"}]) == [{"pname": "TAMPON EPONGE"}]
