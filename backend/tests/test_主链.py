"""主链：坯批→工艺→入窑→贯验。"""
from __future__ import annotations

from app.seed import 确保种子
from app.services import 入窑 as 入窑服
from app.services import 坯批 as 坯批服
from app.services import 工艺 as 工艺服
from app.services import 贯验 as 贯验服
from app.services import 统计 as 统计服


def test_seed_水位非空():
    确保种子()
    w = 统计服.水位()
    assert w["待装坯批"] + w["在窑批"] >= 1
    assert w["启用工艺"] >= 1


def test_装载与贯验():
    确保种子()
    坯批服.新建(
        {"编号": "BP-T1", "釉系": "青瓷", "泥料": "高岭泥", "件数": 5, "备注": "t"}
    )
    工艺服.新建(
        {
            "编号": "CRV-T1",
            "名称": "测缓",
            "峰值温度": 1240,
            "保温分钟": 40,
            "升温斜率": 2.0,
            "最低硬度": 7.0,
        }
    )
    批 = 入窑服.装载(
        {
            "编号": "IN-T1",
            "坯批编号": "BP-T1",
            "工艺编号": "CRV-T1",
            "窑位": "窑位-测一",
            "实测峰值": 1241,
        }
    )
    assert 批["状态"] == "在窑"
    检 = 贯验服.提交(
        {"编号": "CK-T1", "入窑编号": "IN-T1", "硬度": 7.2, "色差": 1.1}
    )
    assert 检["结论"] == "合格"
    snap = 贯验服.对拍("IN-T1")
    assert snap["账实"] == "已出合格"
