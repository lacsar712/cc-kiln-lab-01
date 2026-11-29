"""离线夹具：读 fixtures 造事故样本。"""
from __future__ import annotations

import json
from pathlib import Path

from app.db import 夹具目录
from app.services import 入窑 as 入窑服
from app.services import 坯批 as 坯批服
from app.services import 工艺 as 工艺服
from app.services import 旁路 as 旁路服


def _读(名: str) -> dict:
    path = Path(夹具目录) / 名
    if not path.is_file():
        raise ValueError(f"夹具不存在：{名}")
    return json.loads(path.read_text(encoding="utf-8"))


def 装正常() -> dict:
    data = _读("入窑样例_正常.json")
    if not 坯批服.详情(data["坯批编号"]):
        坯批服.新建(data["坯批"])
    if not 工艺服.详情(data["工艺编号"]):
        工艺服.新建(data["工艺"])
    return 入窑服.装载(data["装载"])


def 造色差旁路() -> dict:
    data = _读("入窑样例_色差旁路.json")
    if not 坯批服.详情(data["坯批编号"]):
        坯批服.新建(data["坯批"])
    if not 工艺服.详情(data["工艺编号"]):
        工艺服.新建(data["工艺"])
    批 = 入窑服.装载(data["装载"])
    匣 = 旁路服.入匣(data["旁路"])
    return {"入窑": 批, "旁路": 匣}


def 造峰值不足() -> dict:
    """夹具意图：装载应被窑规峰值拦住。"""
    data = _读("入窑样例_峰值不足.json")
    if not 坯批服.详情(data["坯批编号"]):
        坯批服.新建(data["坯批"])
    if not 工艺服.详情(data["工艺编号"]):
        工艺服.新建(data["工艺"])
    try:
        入窑服.装载(data["装载"])
        return {"结果": "未拦住", "错误": None}
    except ValueError as exc:
        return {"结果": "已拦住", "错误": str(exc)}


def 造同窑位双装() -> dict:
    """夹具键：同窑位双装载。第二笔须折叠并入首装，正式簿只留一张收据。"""
    data = _读("入窑样例_同窑位双装.json")
    for 坯 in data["坯批"]:
        if not 坯批服.详情(坯["编号"]):
            坯批服.新建(坯)
    if not 工艺服.详情(data["工艺"]["编号"]):
        工艺服.新建(data["工艺"])

    def _载(段: str, 坯号: str) -> dict:
        return 入窑服.装载(
            {
                "编号": data[段]["编号"],
                "坯批编号": 坯号,
                "工艺编号": data["工艺"]["编号"],
                "窑位": data["窑位"],
                "实测峰值": data[段]["实测峰值"],
                "备注": data[段]["备注"],
            }
        )

    首 = _载("首装", data["坯批"][0]["编号"])
    折叠 = _载("重复装", data["坯批"][1]["编号"])
    return {
        "窑位": data["窑位"],
        "首装": 首,
        "折叠回执": 折叠,
        "折叠": 折叠.get("折叠"),
        "折叠命运": 折叠.get("折叠命运"),
    }
