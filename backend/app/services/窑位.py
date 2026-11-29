"""窑位占用与互斥辅助。"""
from __future__ import annotations

from app.db import 连接, 初始化库


OCCUPIED = ("在窑", "待检")


def 列表占用() -> list[dict]:
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT 窑位, 编号, 状态, 坯批编号, 工艺编号, 装载于 FROM 入窑批 "
            "WHERE 状态 IN ('在窑','待检') ORDER BY 窑位, 装载于"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 是否空闲(窑位: str) -> bool:
    conn = 连接()
    try:
        row = conn.execute(
            "SELECT 编号 FROM 入窑批 WHERE 窑位=? AND 状态 IN ('在窑','待检')",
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
        "明细": rows,
        "建议空位": 建议窑位(),
    }
