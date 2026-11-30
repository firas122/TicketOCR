import importlib.util
import os
import shutil
import sys
import types

import pytest

pytest.importorskip("flask")
pytest.importorskip("dotenv")
pymongo = pytest.importorskip("pymongo")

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
