"""测试库隔离。"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT.parent / "fixtures"


@pytest.fixture(autouse=True)
def _tmpdb(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("数据目录", str(data))
    monkeypatch.setenv("夹具目录", str(FIX))
    # reset module-level paths
    import app.db as db

    db.数据目录 = data
    db.夹具目录 = FIX
    db.库路径 = data / "窑火.db"
    yield
