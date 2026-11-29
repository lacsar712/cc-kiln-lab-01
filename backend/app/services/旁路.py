"""裂窑旁路匣：色差/裂纹/峰值异常入匣，禁再贯验。"""
from __future__ import annotations

from datetime import datetime

from app.db import 连接, 初始化库
from app.services import 入窑 as 入窑服
from app.services import 窑规 as 窑规服


def 列表() -> list[dict]:
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute("SELECT * FROM 旁路匣 ORDER BY 入匣于 DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 详情(编号: str) -> dict | None:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 旁路匣 WHERE 编号=?", (编号,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def 入匣(payload: dict) -> dict:
    编号 = str(payload.get("编号") or "").strip()
    入窑编号 = str(payload.get("入窑编号") or "").strip()
    原因 = str(payload.get("原因") or "").strip()
    备注 = str(payload.get("备注") or "")
    if not 编号 or not 入窑编号 or not 原因:
        raise ValueError("编号入窑原因必填")
    批 = 入窑服.详情(入窑编号)
    if not 批:
        raise ValueError("入窑批不存在")
    if 批["状态"] in {"旁路", "已出"}:
        raise ValueError(f"入窑批状态不可再入匣：{批['状态']}")
    conn = 连接()
    try:
        if conn.execute("SELECT 1 FROM 旁路匣 WHERE 编号=?", (编号,)).fetchone():
            raise ValueError("旁路编号已存在")
        现 = datetime.now().isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO 旁路匣(编号,入窑编号,原因,入匣于,状态,备注) VALUES (?,?,?,?,?,?)",
            (编号, 入窑编号, 原因, 现, "待处置", 备注),
        )
        conn.execute("UPDATE 入窑批 SET 状态=? WHERE 编号=?", ("旁路", 入窑编号))
        入窑服.释放窑位(conn, 批["窑位"])
        conn.execute(
            "UPDATE 坯批 SET 状态=? WHERE 编号=?", ("旁路", 批["坯批编号"])
        )
        conn.execute(
            "INSERT INTO 操作痕(动作,对象,详情,发生于) VALUES (?,?,?,?)",
            ("旁路入匣", 编号, 原因, 现),
        )
        conn.commit()
        return 详情(编号) or {}
    finally:
        conn.close()


def 是否已旁路(入窑编号: str) -> bool:
    conn = 连接()
    try:
        row = conn.execute(
            "SELECT 1 FROM 旁路匣 WHERE 入窑编号=? AND 状态!=?",
            (入窑编号, "已作废"),
        ).fetchone()
        return bool(row)
    finally:
        conn.close()


def 断言可贯验(入窑编号: str) -> None:
    if 窑规服.整值("旁路后禁贯验", 1) == 1 and 是否已旁路(入窑编号):
        raise ValueError("已入旁路匣，禁止出窑贯验")
