"""温曲线工艺：峰值/保温/硬度门槛。"""
from __future__ import annotations

from datetime import datetime

from app.db import 连接, 初始化库


def 列表() -> list[dict]:
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute("SELECT * FROM 工艺曲线 ORDER BY 编号").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 详情(编号: str) -> dict | None:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 工艺曲线 WHERE 编号=?", (编号,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def 新建(payload: dict) -> dict:
    编号 = str(payload.get("编号") or "").strip()
    名称 = str(payload.get("名称") or "").strip()
    峰值温度 = int(payload.get("峰值温度") or 0)
    保温分钟 = int(payload.get("保温分钟") or 0)
    升温斜率 = float(payload.get("升温斜率") or 0)
    最低硬度 = float(payload.get("最低硬度") or 0)
    备注 = str(payload.get("备注") or "")
    if not 编号 or not 名称:
        raise ValueError("编号名称必填")
    if 峰值温度 < 800 or 峰值温度 > 1400:
        raise ValueError("峰值温度须在 800～1400")
    if 保温分钟 < 1:
        raise ValueError("保温分钟须为正")
    if 升温斜率 <= 0:
        raise ValueError("升温斜率须为正")
    if 最低硬度 <= 0:
        raise ValueError("最低硬度须为正")
    conn = 连接()
    try:
        if conn.execute("SELECT 1 FROM 工艺曲线 WHERE 编号=?", (编号,)).fetchone():
            raise ValueError("工艺编号已存在")
        conn.execute(
            "INSERT INTO 工艺曲线(编号,名称,峰值温度,保温分钟,升温斜率,最低硬度,状态,备注) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (编号, 名称, 峰值温度, 保温分钟, 升温斜率, 最低硬度, "启用", 备注),
        )
        conn.execute(
            "INSERT INTO 操作痕(动作,对象,详情,发生于) VALUES (?,?,?,?)",
            ("新建工艺", 编号, 名称, datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()
        return 详情(编号) or {}
    finally:
        conn.close()


def 改状态(编号: str, 状态: str) -> dict:
    if 状态 not in {"启用", "停用"}:
        raise ValueError("工艺状态只能启用或停用")
    conn = 连接()
    try:
        if not conn.execute("SELECT 1 FROM 工艺曲线 WHERE 编号=?", (编号,)).fetchone():
            raise ValueError("工艺不存在")
        conn.execute("UPDATE 工艺曲线 SET 状态=? WHERE 编号=?", (状态, 编号))
        conn.commit()
        return 详情(编号) or {}
    finally:
        conn.close()


def 改硬度门槛(编号: str, 最低硬度: float) -> dict:
    if 最低硬度 <= 0:
        raise ValueError("最低硬度须为正")
    conn = 连接()
    try:
        if not conn.execute("SELECT 1 FROM 工艺曲线 WHERE 编号=?", (编号,)).fetchone():
            raise ValueError("工艺不存在")
        conn.execute(
            "UPDATE 工艺曲线 SET 最低硬度=? WHERE 编号=?", (最低硬度, 编号)
        )
        conn.commit()
        return 详情(编号) or {}
    finally:
        conn.close()
