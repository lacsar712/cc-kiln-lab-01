"""入窑装载：坯批+工艺→窑位批，含窑位互斥、峰值门槛与同窑位装载幂等。

同窑位幂等（甲方案·窑火快照表锁，单写口）：
- 窑位指纹表对每个窑位至多保留一条“占”态首装指纹（部分唯一索引即锁）；
- 装载以 BEGIN IMMEDIATE 取写锁，先查指纹：命中即把本次重复装载折叠进首行，
  同事务在匣钵账册留只读折叠影，正式簿绝不并排第二张收据；
- 未命中才插入首装，并写入“占”态指纹。坯批与入窑同事务。
"""
from __future__ import annotations

import sqlite3
import time
from datetime import datetime

from app.db import 连接, 初始化库
from app.services import 匣钵 as 匣钵服
from app.services import 坯批 as 坯批服
from app.services import 工艺 as 工艺服
from app.services import 窑规 as 窑规服


折叠命语 = 匣钵服.折叠命语


def _附折叠(conn, row: dict) -> dict:
    """给入窑行附上同窑位折叠旁注（中文命运），不改变正式簿字段。"""
    数 = 匣钵服.窑位折叠数(conn, row["窑位"])
    if 数 > 0:
        row["折叠"] = True
        row["折叠次数"] = 数
        row["折叠命运"] = f"{折叠命语}（共{数}笔）"
    else:
        row["折叠"] = False
        row["折叠次数"] = 0
        row["折叠命运"] = "首装在窑，无折叠"
    return row


def 列表() -> list[dict]:
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute("SELECT * FROM 入窑批 ORDER BY 装载于 DESC").fetchall()
        return [_附折叠(conn, dict(r)) for r in rows]
    finally:
        conn.close()


def 详情(编号: str) -> dict | None:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 入窑批 WHERE 编号=?", (编号,)).fetchone()
        return _附折叠(conn, dict(row)) if row else None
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
        # 即时取写锁：两路争窑时在此串行，杜绝各自落完整收据。
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute(
            "SELECT 1 FROM 入窑批 WHERE 编号=?", (编号,)
        ).fetchone():
            conn.rollback()
            raise ValueError("入窑批编号已存在")

        # 快照表锁：同窑位若已有占态首装指纹，本次即重复装载，折叠并入首行。
        指纹 = conn.execute(
            "SELECT 入窑编号 FROM 窑位指纹 WHERE 窑位=? AND 状态='占'",
            (窑位,),
        ).fetchone()
        现在 = datetime.now().isoformat(timespec="seconds")
        if 指纹:
            首装编号 = 指纹["入窑编号"]
            首行 = conn.execute(
                "SELECT * FROM 入窑批 WHERE 编号=?", (首装编号,)
            ).fetchone()
            if not 首行:
                # 指纹悬挂（理论不可达）：保守回滚，绝不并排第二张。
                conn.rollback()
                raise ValueError(f"窑位 {窑位} 首装指纹缺失，拒重复装载")
            匣钵服.记折叠(conn, 窑位, 首装编号, 编号)
            conn.execute(
                "INSERT INTO 操作痕(动作,对象,详情,发生于) VALUES (?,?,?,?)",
                ("同窑位折叠", 首装编号, f"{编号}@{窑位} 并入首装", 现在),
            )
            conn.commit()
            折叠 = _附折叠(conn, dict(首行))
            折叠["折叠"] = True
            return 折叠

        try:
            conn.execute(
                "INSERT INTO 入窑批(编号,坯批编号,工艺编号,窑位,装载于,状态,实测峰值,备注) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (编号, 坯批编号, 工艺编号, 窑位, 现在, "在窑",
                 实测峰值 or 工["峰值温度"], 备注),
            )
            # 首装指纹占位：部分唯一索引保证同窑位只有一条占态。
            conn.execute(
                "INSERT INTO 窑位指纹(窑位,入窑编号,状态,首装于) VALUES (?,?,?,?)",
                (窑位, 编号, "占", 现在),
            )
            # 坯批与入窑同事务。
            conn.execute(
                "UPDATE 坯批 SET 状态=? WHERE 编号=?", ("在窑", 坯批编号)
            )
            conn.execute(
                "INSERT INTO 操作痕(动作,对象,详情,发生于) VALUES (?,?,?,?)",
                ("入窑装载", 编号, f"{坯批编号}@{窑位}", 现在),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            # 争窑兜底：唯一索引拦截并发双装，折叠回首行而非硬失败。
            conn.rollback()
            conn.execute("BEGIN IMMEDIATE")
            指纹 = conn.execute(
                "SELECT 入窑编号 FROM 窑位指纹 WHERE 窑位=? AND 状态='占'",
                (窑位,),
            ).fetchone()
            if not 指纹:
                raise
            首装编号 = 指纹["入窑编号"]
            首行 = conn.execute(
                "SELECT * FROM 入窑批 WHERE 编号=?", (首装编号,)
            ).fetchone()
            匣钵服.记折叠(conn, 窑位, 首装编号, 编号)
            conn.execute(
                "INSERT INTO 操作痕(动作,对象,详情,发生于) VALUES (?,?,?,?)",
                ("同窑位折叠", 首装编号, f"{编号}@{窑位} 争窑并入首装",
                 datetime.now().isoformat(timespec="seconds")),
            )
            conn.commit()
            折叠 = _附折叠(conn, dict(首行))
            折叠["折叠"] = True
            return 折叠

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


def 释放窑位(conn, 窑位: str) -> None:
    """入窑批走到终态（旁路/已出）时删除占态指纹，窑位可再装。

    窑位指纹以窑位为主键、部分唯一索引只约束状态='占'；
    终态直接删行，轮回再装即可重新插入占态指纹。
    """
    conn.execute(
        "DELETE FROM 窑位指纹 WHERE 窑位=? AND 状态='占'",
        (窑位,),
    )
