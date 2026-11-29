"""边界：峰值拒装、旁路禁贯验、登录。"""
from __future__ import annotations

import pytest

from app.seed import 确保种子
from app.services import 入窑 as 入窑服
from app.services import 会话 as 会话服
from app.services import 坯批 as 坯批服
from app.services import 工艺 as 工艺服
from app.services import 旁路 as 旁路服
from app.services import 贯验 as 贯验服


def test_登录成功失败():
    确保种子()
    assert 会话服.登录("admin", "123456")
    assert 会话服.登录("admin", "bad") is None


def test_峰值不足拒装():
    确保种子()
    坯批服.新建(
        {"编号": "BP-T2", "釉系": "影青", "泥料": "高岭泥", "件数": 3}
    )
    工艺服.新建(
        {
            "编号": "CRV-T2",
            "名称": "测峰",
            "峰值温度": 1220,
            "保温分钟": 30,
            "升温斜率": 2.0,
            "最低硬度": 7.0,
        }
    )
    with pytest.raises(ValueError, match="峰值"):
        入窑服.装载(
            {
                "编号": "IN-T2",
                "坯批编号": "BP-T2",
                "工艺编号": "CRV-T2",
                "窑位": "窑位-测二",
                "实测峰值": 900,
            }
        )


def test_旁路后禁贯验():
    确保种子()
    坯批服.新建(
        {"编号": "BP-T3", "釉系": "钧红", "泥料": "紫金土", "件数": 4}
    )
    工艺服.新建(
        {
            "编号": "CRV-T3",
            "名称": "测旁",
            "峰值温度": 1280,
            "保温分钟": 30,
            "升温斜率": 3.0,
            "最低硬度": 6.8,
        }
    )
    入窑服.装载(
        {
            "编号": "IN-T3",
            "坯批编号": "BP-T3",
            "工艺编号": "CRV-T3",
            "窑位": "窑位-测三",
            "实测峰值": 1280,
        }
    )
    旁路服.入匣({"编号": "BX-T3", "入窑编号": "IN-T3", "原因": "裂纹"})
    with pytest.raises(ValueError, match="旁路"):
        贯验服.提交(
            {"编号": "CK-T3", "入窑编号": "IN-T3", "硬度": 7.0, "色差": 1.0}
        )
