"""窑火失败测甲（同窑位装载幂等 · 写口折叠）。

同窑位两笔装载请求先后到达：第二笔必须并入首行（幂等），
禁止并排落两份待检/收据；匣柱占号与入窑回执同票可读，
折叠成败须能用中文读出。

本测在未实现快照表锁/折叠前应亮红：现状第二笔直接抛“窑位已占用”，
且正式簿会并排两条。
"""
from __future__ import annotations

import pytest

from app.db import 连接
from app.seed import 确保种子
from app.services import 入窑 as 入窑服
from app.services import 坯批 as 坯批服
from app.services import 工艺 as 工艺服
from app.services import 窑位 as 窑位服
from app.services import 匣钵 as 匣钵服


窑位 = "窑位-幂等甲"


def _备双坯() -> None:
    确保种子()
    for 编号 in ("BP-IDEM-A1", "BP-IDEM-A2"):
        if not 坯批服.详情(编号):
            坯批服.新建(
                {"编号": 编号, "釉系": "青瓷", "泥料": "高岭泥", "件数": 6, "备注": "幂等甲"}
            )
    if not 工艺服.详情("CRV-IDEM-A"):
        工艺服.新建(
            {
                "编号": "CRV-IDEM-A",
                "名称": "幂等甲峰",
                "峰值温度": 1240,
                "保温分钟": 40,
                "升温斜率": 2.1,
                "最低硬度": 7.0,
            }
        )


def _装载(编号: str, 坯: str) -> dict:
    return 入窑服.装载(
        {
            "编号": 编号,
            "坯批编号": 坯,
            "工艺编号": "CRV-IDEM-A",
            "窑位": 窑位,
            "实测峰值": 1242,
        }
    )


def test_同窑位第二笔折叠并入首行而非拒回刷():
    _备双坯()
    首 = _装载("IN-IDEM-A1", "BP-IDEM-A1")
    # 现状：第二笔抛“窑位已占用”。目标：不抛异常，幂等返回首行。
    折叠 = _装载("IN-IDEM-A2", "BP-IDEM-A2")

    assert 折叠["编号"] == 首["编号"] == "IN-IDEM-A1"
    # 折叠回执须同票可读：带折叠标记与中文命运。
    assert 折叠.get("折叠") is True
    assert "折叠" in 折叠.get("折叠命运", "")

    conn = 连接()
    try:
        # 正式簿只允许一张在窑/待检收据，禁止并排两份。
        活跃 = conn.execute(
            "SELECT 编号 FROM 入窑批 WHERE 窑位=? AND 状态 IN ('在窑','待检')",
            (窑位,),
        ).fetchall()
        assert [r["编号"] for r in 活跃] == ["IN-IDEM-A1"]
        # 第二张编号绝不可进入正式簿。
        assert conn.execute(
            "SELECT 1 FROM 入窑批 WHERE 编号=?", ("IN-IDEM-A2",)
        ).fetchone() is None
        # 快照表锁：同窑位仅一条首装指纹。
        指纹 = conn.execute(
            "SELECT 入窑编号 FROM 窑位指纹 WHERE 窑位=? AND 状态='占'", (窑位,)
        ).fetchall()
        assert [r["入窑编号"] for r in 指纹] == ["IN-IDEM-A1"]
        # 匣钵旁路账册：恰好一条只读折叠影，且与正式编号分流。
        影 = conn.execute(
            "SELECT 入窑编号, 折叠命运 FROM 匣钵影 WHERE 窑位=?", (窑位,)
        ).fetchall()
        assert len(影) == 1
        assert 影[0]["入窑编号"] == "IN-IDEM-A1"
        assert "折叠" in 影[0]["折叠命运"]
    finally:
        conn.close()


def test_折叠后占用与贯验不翻倍():
    _备双坯()
    _装载("IN-IDEM-B1", "BP-IDEM-A1")
    _装载("IN-IDEM-B2", "BP-IDEM-A2")

    摘要 = 窑位服.摘要()
    # 占用边读快照集合：同一窑位只算一占，旁注能读出折叠中文。
    同窑 = [r for r in 摘要["明细"] if r["窑位"] == 窑位]
    assert len(同窑) == 1
    assert 同窑[0]["编号"] == "IN-IDEM-B1"
    assert "折叠" in 同窑[0].get("折叠命运", "")

    # 待检集合不翻倍：标待检只作用于唯一首行。
    入窑服.标待检("IN-IDEM-B1")
    待检 = [r for r in 入窑服.列表() if r["状态"] == "待检"]
    assert [r["编号"] for r in 待检].count("IN-IDEM-B1") == 1
    assert all(r["编号"] != "IN-IDEM-B2" for r in 待检)

    # 匣册联查跟正式簿分流：归档里能查到折叠影，正式簿查无第二张。
    归档 = 匣钵服.列表()
    assert any(r["窑位"] == 窑位 and "折叠" in r["折叠命运"] for r in 归档)
