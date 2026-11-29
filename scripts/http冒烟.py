"""端到端冒烟：登录→同窑位双装夹具→四接口分账→五页可达。隔离临时库。"""
from __future__ import annotations

import os
import sys
import tempfile

BACKEND = "/workspace/backend"
sys.path.insert(0, BACKEND)
os.environ["数据目录"] = tempfile.mkdtemp(prefix="kiln_http_")
os.environ["夹具目录"] = "/workspace/fixtures"
os.environ["端口"] = "9099"

from app.main import app  # noqa: E402

c = app.test_client()

# 未登录受保护
assert c.get("/api/入窑").status_code == 401

r = c.post("/api/登录", json={"账号": "admin", "密码": "123456"})
assert r.status_code == 200, r.data

# 同窑位双装夹具
r = c.post("/api/夹具/同窑位双装", json={})
assert r.status_code == 200, r.data
dup = r.get_json()
print("双装夹具折叠命运:", dup["折叠命运"], "| 回执:", dup["折叠回执"]["编号"])
assert dup["折叠"] is True

# 入窑名册：详情字段含折叠中文
loads = c.get("/api/入窑").get_json()
窑 = [x for x in loads if x["窑位"] == "窑位-夹具双装"]
assert len(窑) == 1, "正式簿同窑位只应有一张"
assert 窑[0]["折叠"] is True and "折叠" in 窑[0]["折叠命运"]
print("入窑名册卡片字段:", {k: 窑[0][k] for k in ("编号", "窑位", "状态", "折叠次数", "折叠命运")})

# 窑位占用摘要（快照锁集合 + 旁注）
occ = c.get("/api/窑位").get_json()
同 = [x for x in occ["明细"] if x["窑位"] == "窑位-夹具双装"]
assert len(同) == 1 and "折叠" in 同[0]["折叠命运"]
print("窑位占用:", 同[0]["编号"], 同[0]["折叠命运"], "| 折叠影数:", occ["折叠影数"])

# 匣钵账册（只读图，分账）
shadow = c.get("/api/匣钵").get_json()
assert len(shadow) == 1 and shadow[0]["入窑编号"] == 窑[0]["编号"]
print("匣钵归档:", shadow[0]["窑位"], shadow[0]["重复编号"], shadow[0]["折叠命运"])

# 水位：在窑不翻倍、折叠影独立、齐套灯不被粉饰
w = c.get("/api/水位").get_json()
assert w["折叠影数"] == 1 and w["旁路待处置"] == 0 and w["齐套灯"] == "绿"
窑位行 = {x["窑位"]: x["数"] for x in w["窑位占用"]}
assert 窑位行.get("窑位-夹具双装") == 1
print("水位:", {k: w[k] for k in ("在窑批", "旁路待处置", "折叠影数", "齐套灯")})

# 五页 + 旁路页可达
for path in ("/", "/坯批名册", "/工艺曲线", "/入窑装载", "/旁路匣"):
    assert c.get(path).status_code == 200, path
print("五页可达: 总览/坯批/工艺/入窑/旁路 全部 200")

print("\nHTTP 冒烟通过 ✅")
