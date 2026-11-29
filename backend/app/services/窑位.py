"""窑位占用与互斥辅助。

占用边只读窑位指纹（快照锁）join 首装入窑批，不直接数入窑批里的重复影；
匣钵折叠影以中文旁注呈现，但不计占用。与入窑名册各读各的集合。
"""
from __future__ import annotations

from app.db import 连接, 初始化库
from app.services import 匣钵 as 匣钵服


OCCUPIED = ("在窑", "待检")


def 列表占用() -> list[dict]:
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT z.窑位 AS 窑位, r.编号 AS 编号, r.状态 AS 状态, "
            "r.坯批编号 AS 坯批编号, r.工艺编号 AS 工艺编号, r.装载于 AS 装载于 "
            "FROM 窑位指纹 z JOIN 入窑批 r ON r.编号 = z.入窑编号 "
            "WHERE z.状态='占' ORDER BY z.窑位, r.装载于"
        ).fetchall()
        明细 = []
        for r in rows:
            行 = dict(r)
            数 = 匣钵服.窑位折叠数(conn, 行["窑位"])
            行["折叠次数"] = 数
            行["折叠命运"] = (
                f"{匣钵服.折叠命语}（共{数}笔）" if 数 else "首装在窑，无折叠"
            )
            明细.append(行)
        return 明细
    finally:
        conn.close()


def 是否空闲(窑位: str) -> bool:
    conn = 连接()
    try:
        row = conn.execute(
            "SELECT 1 FROM 窑位指纹 WHERE 窑位=? AND 状态='占'",
            (窑位,),
        ).fetchone()
        return row is None
    finally:
        conn.close()


def 建议窑位(前缀: str = "窑位-") -> str:
    占用 = {r["窑位"] for r in 列表占用()}
    for i in range(1, 40):
        名 = f"{前缀}自动{i:02d}"
        if 名 not in 占用:
            return 名
    return f"{前缀}溢出"


def 摘要() -> dict:
    rows = 列表占用()
    return {
        "占用数": len(rows),
        "窑位数": len({r["窑位"] for r in rows}),
        "折叠影数": 匣钵服.折叠影数(),
        "明细": rows,
        "建议空位": 建议窑位(),
    }
