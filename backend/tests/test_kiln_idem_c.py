"""窑火失败测丙（两路争窑并发 · 禁止双装与覆盖）。

两路同时往同一窑位装载，现状“先 SELECT 后 INSERT”无锁，
两路都会各自落一张完整收据，占用表与入窑表互相覆盖、贯验件数翻倍。
目标：即时事务 + 窑位指纹唯一索引，只允许一路首装，另一路折叠进首行；
占用表与入窑表互不覆盖，匣册仅留一条折叠影。

未实现前应亮红：并发后正式簿出现两条同窑位活跃收据。
"""
from __future__ import annotations

import threading

from app.db import 连接
from app.seed import 确保种子
from app.services import 入窑 as 入窑服
from app.services import 坯批 as 坯批服
from app.services import 工艺 as 工艺服


窑位 = "窑位-争窑丙"


def _备() -> None:
    确保种子()
    for i in (1, 2):
        编号 = f"BP-IDEMD-{i}"
        if not 坯批服.详情(编号):
            坯批服.新建(
                {"编号": 编号, "釉系": "青瓷", "泥料": "高岭泥", "件数": 7, "备注": "争窑"}
            )
    if not 工艺服.详情("CRV-IDEMD"):
        工艺服.新建(
            {
                "编号": "CRV-IDEMD",
                "名称": "争窑峰",
                "峰值温度": 1240,
                "保温分钟": 40,
                "升温斜率": 2.1,
                "最低硬度": 7.0,
            }
        )


def test_两路争窑只落一张收据(monkeypatch):
    _备()

    # 拉开检查与写入之间的竞态窗口，逼两路同时通过占用检查。
    原now = 入窑服.datetime.now

    class _慢now:
        def __init__(self):
            self.已拦 = threading.Event()

        def __call__(self, *a, **k):
            if not self.已拦.is_set():
                self.已拦.set()
                入窑服.time.sleep(0.4)
            return 原now(*a, **k)

    monkeypatch.setattr(入窑服, "datetime", type("D", (), {"now": staticmethod(_慢now())}))
    monkeypatch.setattr(入窑服.time, "sleep", __import__("time").sleep)

    屏障 = threading.Barrier(2)
    结果: dict[str, dict] = {}
    错误: dict[str, BaseException] = {}

    def 一路(键: str, 入窑编号: str, 坯号: str) -> None:
        try:
            屏障.wait()
            结果[键] = 入窑服.装载(
                {
                    "编号": 入窑编号,
                    "坯批编号": 坯号,
                    "工艺编号": "CRV-IDEMD",
                    "窑位": 窑位,
                    "实测峰值": 1243,
                }
            )
        except BaseException as exc:  # 含 IntegrityError，争窑失败也算红
            错误[键] = exc

    t1 = threading.Thread(target=一路, args=("甲", "IN-IDEMD-1", "BP-IDEMD-1"))
    t2 = threading.Thread(target=一路, args=("乙", "IN-IDEMD-2", "BP-IDEMD-2"))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    # 幂等写口：两路都不应抛错，败者折叠回首行而非 IntegrityError。
    assert not 错误, f"争窑出现硬错误：{[(k, str(v)) for k, v in 错误.items()]}"
    assert set(结果) == {"甲", "乙"}
    # 两路回执同票：都指向唯一首装编号。
    assert 结果["甲"]["编号"] == 结果["乙"]["编号"]
    首号 = 结果["甲"]["编号"]
    assert 首号 in {"IN-IDEMD-1", "IN-IDEMD-2"}

    conn = 连接()
    try:
        活跃 = conn.execute(
            "SELECT 编号 FROM 入窑批 WHERE 窑位=? AND 状态 IN ('在窑','待检')",
            (窑位,),
        ).fetchall()
        # 核心红线：禁止并排两张完整收据、禁止互相覆盖。
        assert [r["编号"] for r in 活跃] == [首号]

        指纹 = conn.execute(
            "SELECT 入窑编号 FROM 窑位指纹 WHERE 窑位=? AND 状态='占'", (窑位,)
        ).fetchall()
        assert [r["入窑编号"] for r in 指纹] == [首号]

        影 = conn.execute(
            "SELECT 入窑编号 FROM 匣钵影 WHERE 窑位=?", (窑位,)
        ).fetchall()
        assert len(影) == 1
        assert 影[0]["入窑编号"] == 首号
    finally:
        conn.close()
