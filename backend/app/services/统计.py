"""总览水位与窑位占用。"""
from __future__ import annotations

from app.db import 连接, 初始化库


def 水位() -> dict:
    初始化库()
    conn = 连接()
    try:
        def _c(sql: str) -> int:
            return int(conn.execute(sql).fetchone()[0])

        在窑 = _c("SELECT COUNT(*) FROM 入窑批 WHERE 状态 IN ('在窑','待检')")
        旁路 = _c("SELECT COUNT(*) FROM 旁路匣 WHERE 状态='待处置'")
        已出 = _c("SELECT COUNT(*) FROM 出窑检")
        待装 = _c("SELECT COUNT(*) FROM 坯批 WHERE 状态='待装'")
        启用工艺 = _c("SELECT COUNT(*) FROM 工艺曲线 WHERE 状态='启用'")
        窑位行 = conn.execute(
            "SELECT 窑位, COUNT(*) AS 数 FROM 入窑批 "
            "WHERE 状态 IN ('在窑','待检') GROUP BY 窑位"
        ).fetchall()
        return {
            "待装坯批": 待装,
            "在窑批": 在窑,
            "旁路待处置": 旁路,
            "已出窑检": 已出,
            "启用工艺": 启用工艺,
            "窑位占用": [dict(r) for r in 窑位行],
            "齐套灯": "绿" if 旁路 == 0 else "琥珀",
        }
    finally:
        conn.close()


def 近痕(限: int = 20) -> list[dict]:
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT * FROM 操作痕 ORDER BY 编号 DESC LIMIT ?", (限,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
