import importlib.util
import os
import shutil
import sys
import types
from datetime import datetime

import pytest

pytest.importorskip("flask")
pytest.importorskip("dotenv")
pymongo = pytest.importorskip("pymongo")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pattrn

API_PATH = os.path.join(os.path.dirname(__file__), "..", "api.py")


def load_api(path, monkeypatch):
    # the OCR modules need Tesseract and ImageMagick, so stand-ins are enough here
    monkeypatch.setitem(sys.modules, "ocr", types.ModuleType("ocr"))
    monkeypatch.setitem(sys.modules, "ocrutlis", types.ModuleType("ocrutlis"))
    spec = importlib.util.spec_from_file_location("api_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_env_file_is_read_before_connecting(tmp_path, monkeypatch):
    uris = []

    class FakeClient:
        def __init__(self, uri):
            uris.append(uri)
            self.API_Tickets = types.SimpleNamespace(ticketsData=None)

    monkeypatch.setattr(pymongo, "MongoClient", FakeClient)
    monkeypatch.setattr(os, "environ", os.environ.copy())
    os.environ.pop("MONGO_URI", None)
    shutil.copy(API_PATH, tmp_path / "api.py")
    (tmp_path / ".env").write_text("MONGO_URI=mongodb://from-env-file\n")

    load_api(str(tmp_path / "api.py"), monkeypatch)

    assert uris == ["mongodb://from-env-file"]


def test_extraction_date_is_taken_when_the_ticket_is_saved(monkeypatch):
    saved = []
    monkeypatch.setattr(os, "environ", os.environ.copy())
    os.environ["MONGO_URI"] = "mongodb://localhost"
    api = load_api(API_PATH, monkeypatch)
    ticket = pattrn.tickt("Aziza", 0.8, [], "25/11/2026", "14:02", 3)
    api.ocr.traitement = lambda url: ticket
    api.ocrutlis.autocorrect = lambda products: products
    api.T = types.SimpleNamespace(insert_one=saved.append)

    class FakeDatetime:
        @staticmethod
        def now():
            return datetime(2030, 1, 2, 3, 4, 5)

    monkeypatch.setattr(api, "datetime", FakeDatetime)

    api.app.test_client().post("/do", data={"url": "https://example.com/receipt.jpg"})

    assert saved[0]["extractiondate"] == "01/02/2030, 03:04:05"


@pytest.mark.parametrize("form", [{}, {"url": ""}])
def test_post_without_image_url_is_rejected(form, monkeypatch):
    monkeypatch.setattr(os, "environ", os.environ.copy())
    os.environ["MONGO_URI"] = "mongodb://localhost"
    api = load_api(API_PATH, monkeypatch)

    response = api.app.test_client().post("/do", data=form)

    assert response.status_code == 400
    assert response.get_json() == {"E0011": "missing ticket image url"}
