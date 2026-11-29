"""入窑装载：坯批+工艺→窑位批，含窑位互斥与峰值门槛。"""
from __future__ import annotations

from datetime import datetime

from app.db import 连接, 初始化库
from app.services import 坯批 as 坯批服
from app.services import 工艺 as 工艺服
from app.services import 窑规 as 窑规服


def 列表() -> list[dict]:
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute("SELECT * FROM 入窑批 ORDER BY 装载于 DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 详情(编号: str) -> dict | None:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 入窑批 WHERE 编号=?", (编号,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def 装载(payload: dict) -> dict:
    编号 = str(payload.get("编号") or "").strip()
    坯批编号 = str(payload.get("坯批编号") or "").strip()
    工艺编号 = str(payload.get("工艺编号") or "").strip()
    窑位 = str(payload.get("窑位") or "").strip()
    实测峰值 = int(payload.get("实测峰值") or 0)
    备注 = str(payload.get("备注") or "")
    if not all([编号, 坯批编号, 工艺编号, 窑位]):
        raise ValueError("编号坯批工艺窑位必填")
    坯 = 坯批服.详情(坯批编号)
    if not 坯:
        raise ValueError("坯批不存在")
    if 坯["状态"] != "待装":
        raise ValueError(f"坯批状态不可装：{坯['状态']}")
    工 = 工艺服.详情(工艺编号)
    if not 工:
        raise ValueError("工艺不存在")
    if 窑规服.整值("工艺启用才可装", 1) == 1 and 工["状态"] != "启用":
        raise ValueError("工艺已停用，拒装载")
    最低峰值 = 窑规服.整值("最低峰值温度", 1180)
    if 实测峰值 and 实测峰值 < 最低峰值:
        raise ValueError(f"实测峰值 {实测峰值} 低于窑规 {最低峰值}")
    if 实测峰值 and 实测峰值 < 工["峰值温度"] - 20:
        raise ValueError("实测峰值相对工艺峰值偏低超过容差")
    conn = 连接()
    try:
        if conn.execute("SELECT 1 FROM 入窑批 WHERE 编号=?", (编号,)).fetchone():
            raise ValueError("入窑批编号已存在")
        if 窑规服.整值("同窑位禁复装", 1) == 1:
            占 = conn.execute(
                "SELECT 编号 FROM 入窑批 WHERE 窑位=? AND 状态 IN ('在窑','待检')",
                (窑位,),
            ).fetchone()
            if 占:
                raise ValueError(f"窑位 {窑位} 已被 {占['编号']} 占用")
        现在 = datetime.now().isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO 入窑批(编号,坯批编号,工艺编号,窑位,装载于,状态,实测峰值,备注) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (编号, 坯批编号, 工艺编号, 窑位, 现在, "在窑", 实测峰值 or 工["峰值温度"], 备注),
        )
        conn.execute("UPDATE 坯批 SET 状态=? WHERE 编号=?", ("在窑", 坯批编号))
        conn.execute(
            "INSERT INTO 操作痕(动作,对象,详情,发生于) VALUES (?,?,?,?)",
            ("入窑装载", 编号, f"{坯批编号}@{窑位}", 现在),
        )
        conn.commit()
        return 详情(编号) or {}
    finally:
        conn.close()


def 标待检(编号: str) -> dict:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 入窑批 WHERE 编号=?", (编号,)).fetchone()
        if not row:
            raise ValueError("入窑批不存在")
        if row["状态"] != "在窑":
            raise ValueError("仅在窑可标待检")
        conn.execute("UPDATE 入窑批 SET 状态=? WHERE 编号=?", ("待检", 编号))
        conn.commit()
        return 详情(编号) or {}
    finally:
        conn.close()
