"""两路争窑并发脚本：同坑双装，核对正式簿与匣钵账册分流。

用法（在 backend 目录、隔离模式）：
  数据目录=/tmp/kiln_race .venv/bin/python -I /workspace/scripts/争窑并发.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading

# -I 隔离时无 cwd 入 sys.path，显式置入 backend。
BACKEND = "/workspace/backend"
sys.path.insert(0, BACKEND)

# 必须在 import app.db 前定好独立数据目录，避免污染开发库。
数据 = tempfile.mkdtemp(prefix="kiln_race_")
os.environ["数据目录"] = 数据
os.environ["夹具目录"] = "/workspace/fixtures"

from app.db import 连接, 初始化库  # noqa: E402
from app.seed import 确保种子  # noqa: E402
from app.services import 入窑 as 入窑服  # noqa: E402
from app.services import 坯批 as 坯批服  # noqa: E402
from app.services import 工艺 as 工艺服  # noqa: E402
from app.services import 窑位 as 窑位服  # noqa: E402
from app.services import 匣钵 as 匣钵服  # noqa: E402
from app.services import 统计 as 统计服  # noqa: E402

窑位 = "窑位-脚本争窑"


def 备料() -> None:
    确保种子()
    for i in (1, 2):
        坯批服.新建(
            {"编号": f"BP-RACE-{i}", "釉系": "青瓷", "泥料": "高岭泥", "件数": 9}
        )
    工艺服.新建(
        {"编号": "CRV-RACE", "名称": "争窑脚本峰", "峰值温度": 1240,
         "保温分钟": 40, "升温斜率": 2.1, "最低硬度": 7.0}
    )


def main() -> int:
    初始化库()
    备料()
    屏障 = threading.Barrier(2)
    回执: dict[str, dict] = {}
    错: dict[str, BaseException] = {}

    def 一路(键: str, 号: str) -> None:
        try:
            屏障.wait()
            回执[键] = 入窑服.装载(
                {"编号": 号, "坯批编号": f"BP-RACE-{键}", "工艺编号": "CRV-RACE",
                 "窑位": 窑位, "实测峰值": 1244}
            )
        except BaseException as exc:  # noqa: BLE001
            错[键] = exc

    t1 = threading.Thread(target=一路, args=("1", "IN-RACE-1"))
    t2 = threading.Thread(target=一路, args=("2", "IN-RACE-2"))
    t1.start(); t2.start(); t1.join(); t2.join()

    conn = 连接()
    活跃 = [dict(r) for r in conn.execute(
        "SELECT 编号 FROM 入窑批 WHERE 窑位=? AND 状态 IN ('在窑','待检')", (窑位,)
    ).fetchall()]
    指纹 = [dict(r) for r in conn.execute(
        "SELECT 入窑编号,状态 FROM 窑位指纹 WHERE 窑位=?", (窑位,)
    ).fetchall()]
    影 = [dict(r) for r in conn.execute(
        "SELECT 入窑编号,重复编号,折叠命运 FROM 匣钵影 WHERE 窑位=?", (窑位,)
    ).fetchall()]
    conn.close()

    print("== 两路回执 ==")
    for k, v in 回执.items():
        print(f"  路{k}: 回执编号={v['编号']} 折叠={v.get('折叠')} 命运={v.get('折叠命运')}")
    print("硬错误:", {k: str(v) for k, v in 错.items()} or "无")
    print("== 正式簿（入窑批）活跃收据 ==", [r["编号"] for r in 活跃])
    print("== 窑位指纹（快照锁） ==", 指纹)
    print("== 匣钵账册（折叠影） ==", 影)
    print("== 窑位占用摘要 ==")
    占 = [r for r in 窑位服.列表占用() if r["窑位"] == 窑位]
    for r in 占:
        print(f"  {r['窑位']} -> {r['编号']} | {r['折叠命运']}")
    print("== 水位 ==", {k: 统计服.水位()[k] for k in
          ("在窑批", "旁路待处置", "折叠影数", "齐套灯")})

    ok = (
        not 错
        and len(活跃) == 1
        and len(指纹) == 1 and 指纹[0]["状态"] == "占"
        and len(影) == 1 and 影[0]["入窑编号"] == 活跃[0]["编号"]
        and 回执["1"]["编号"] == 回执["2"]["编号"] == 活跃[0]["编号"]
        and len(占) == 1
    )
    print("\n核对结果：", "通过 ✅ 正式簿仅一收据，匣册仅一折叠影，分流清楚" if ok
          else "失败 ❌ 出现双装/覆盖/串账")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
