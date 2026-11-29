"""匣钵旁路账册：同窑位重复装载的折叠影，只增只读归档。

与正式簿（入窑批）、裂窑旁路匣（旁路匣）分流：
- 折叠影不产生第二张待检/收据，不计窑位占用；
- 仅记录“某重复装载已并入某首装”的中文命运，供匣册对账。
"""
from __future__ import annotations

from datetime import datetime

from app.db import 连接, 初始化库


折叠命语 = "重复装载已折叠并入首装"


def 列表() -> list[dict]:
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT * FROM 匣钵影 ORDER BY 编号 DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 详情(编号: int) -> dict | None:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 匣钵影 WHERE 编号=?", (编号,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def 折叠影数() -> int:
    初始化库()
    conn = 连接()
    try:
        return int(conn.execute("SELECT COUNT(*) FROM 匣钵影").fetchone()[0])
    finally:
        conn.close()


def 记折叠(conn, 窑位: str, 入窑编号: str, 重复编号: str) -> None:
    """在调用方事务内追加一条折叠影（只增）。"""
    conn.execute(
        "INSERT INTO 匣钵影(窑位,入窑编号,重复编号,折叠命运,入影于) "
        "VALUES (?,?,?,?,?)",
        (
            窑位,
            入窑编号,
            重复编号,
            折叠命语,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )


def 窑位折叠数(conn, 窑位: str) -> int:
    return int(
        conn.execute(
            "SELECT COUNT(*) FROM 匣钵影 WHERE 窑位=?", (窑位,)
        ).fetchone()[0]
    )
