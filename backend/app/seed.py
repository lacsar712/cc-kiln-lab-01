"""首次启动种子：≥5 业务表样例。"""
from __future__ import annotations

from datetime import datetime

from app.db import 连接, 初始化库
from app.services import 会话 as 会话服
from app.services import 窑规 as 窑规服


def 确保种子() -> None:
    初始化库()
    会话服.确保用户()
    窑规服.确保()
    conn = 连接()
    try:
        n = conn.execute("SELECT COUNT(*) FROM 坯批").fetchone()[0]
        if n > 0:
            return
        现 = datetime.now().isoformat(timespec="seconds")
        坯批们 = [
            ("BP-青瓷-01", "青瓷", "高岭泥", 40, "待装", "seed"),
            ("BP-钧红-02", "钧红", "紫金土", 28, "待装", "seed"),
            ("BP-影青-03", "影青", "高岭泥", 36, "待装", "seed"),
            ("BP-黑釉-04", "黑釉", "粗陶泥", 22, "停用", "seed停用"),
        ]
        for row in 坯批们:
            conn.execute(
                "INSERT INTO 坯批(编号,釉系,泥料,件数,状态,备注) VALUES (?,?,?,?,?,?)",
                row,
            )
        工艺们 = [
            ("CRV-青-A", "青瓷缓升", 1240, 45, 2.5, 7.0, "启用", "seed"),
            ("CRV-钧-B", "钧红快峰", 1280, 30, 3.2, 6.8, "启用", "seed"),
            ("CRV-影-C", "影青细保", 1220, 60, 1.8, 7.2, "停用", "seed停用"),
        ]
        for row in 工艺们:
            conn.execute(
                "INSERT INTO 工艺曲线(编号,名称,峰值温度,保温分钟,升温斜率,最低硬度,状态,备注) "
                "VALUES (?,?,?,?,?,?,?,?)",
                row,
            )
        conn.execute(
            "INSERT INTO 入窑批(编号,坯批编号,工艺编号,窑位,装载于,状态,实测峰值,备注) "
            "VALUES (?,?,?,?,?,?,?,?)",
            ("IN-SEED-01", "BP-青瓷-01", "CRV-青-A", "窑位-东一", 现, "在窑", 1245, "seed在窑"),
        )
        # 坯批改在窑会与上面待装冲突——seed 用独立已装批：再插一条待装保留水位
        conn.execute(
            "UPDATE 坯批 SET 状态=? WHERE 编号=?", ("在窑", "BP-青瓷-01")
        )
        conn.execute(
            "INSERT INTO 操作痕(动作,对象,详情,发生于) VALUES (?,?,?,?)",
            ("种子", "窑火台", "初始化样例", 现),
        )
        conn.commit()
    finally:
        conn.close()
