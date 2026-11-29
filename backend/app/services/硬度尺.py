"""硬度/色差判定尺：贯验前预检。"""
from __future__ import annotations

from app.services import 工艺 as 工艺服
from app.services import 窑规 as 窑规服


def 预检(工艺编号: str, 硬度: float, 色差: float) -> dict:
    工 = 工艺服.详情(工艺编号)
    if not 工:
        raise ValueError("工艺不存在")
    硬度门槛 = max(float(工["最低硬度"]), 窑规服.浮值("最低硬度", 6.5))
    色差上限 = 窑规服.浮值("最高色差", 2.5)
    硬过 = 硬度 >= 硬度门槛
    色过 = 色差 <= 色差上限
    return {
        "硬度": 硬度,
        "色差": 色差,
        "硬度门槛": 硬度门槛,
        "色差上限": 色差上限,
        "硬度过": 硬过,
        "色差过": 色过,
        "建议": "可贯验" if (硬过 and 色过) else "应旁路",
        "拒因": (
            []
            if (硬过 and 色过)
            else (
                (["硬度不足"] if not 硬过 else [])
                + (["色差超限"] if not 色过 else [])
            )
        ),
    }


def 批量预检(条目: list[dict]) -> list[dict]:
    out = []
    for item in 条目:
        out.append(
            {
                "入窑编号": item.get("入窑编号"),
                **预检(
                    str(item.get("工艺编号") or ""),
                    float(item.get("硬度") or 0),
                    float(item.get("色差") or 0),
                ),
            }
        )
    return out
