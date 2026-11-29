"""登录会话。"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta

from app.db import 连接, 初始化库


def 确保用户() -> None:
    初始化库()
    conn = 连接()
    try:
        row = conn.execute("SELECT 账号 FROM 用户 WHERE 账号=?", ("admin",)).fetchone()
        if not row:
            conn.execute(
                "INSERT INTO 用户(账号,密码,显示名) VALUES (?,?,?)",
                ("admin", "123456", "窑长"),
            )
            conn.commit()
    finally:
        conn.close()


def 登录(账号: str, 密码: str) -> str | None:
    确保用户()
    conn = 连接()
    try:
        row = conn.execute(
            "SELECT 账号 FROM 用户 WHERE 账号=? AND 密码=?", (账号, 密码)
        ).fetchone()
        if not row:
            return None
        令牌 = secrets.token_hex(16)
        过期 = (datetime.now() + timedelta(hours=12)).isoformat(timespec="seconds")
        conn.execute("INSERT INTO 会话(令牌,账号,过期于) VALUES (?,?,?)", (令牌, 账号, 过期))
        conn.commit()
        return 令牌
    finally:
        conn.close()


def 读取用户(令牌: str | None) -> str:
    if not 令牌:
        return ""
    conn = 连接()
    try:
        row = conn.execute("SELECT 账号,过期于 FROM 会话 WHERE 令牌=?", (令牌,)).fetchone()
        if not row:
            return ""
        if row["过期于"] < datetime.now().isoformat(timespec="seconds"):
            conn.execute("DELETE FROM 会话 WHERE 令牌=?", (令牌,))
            conn.commit()
            return ""
        return row["账号"]
    finally:
        conn.close()


def 注销(令牌: str | None) -> None:
    if not 令牌:
        return
    conn = 连接()
    try:
        conn.execute("DELETE FROM 会话 WHERE 令牌=?", (令牌,))
        conn.commit()
    finally:
        conn.close()
