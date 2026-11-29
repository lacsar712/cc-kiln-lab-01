"""窑火台 Flask 入口：多 HTML 真翻页 + JSON API。"""
from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, jsonify, redirect, request, send_from_directory
from waitress import serve

from app.seed import 确保种子
from app.services import 入窑 as 入窑服
from app.services import 夹具 as 夹具服
from app.services import 会话 as 会话服
from app.services import 坯批 as 坯批服
from app.services import 工艺 as 工艺服
from app.services import 旁路 as 旁路服
from app.services import 统计 as 统计服
from app.services import 说明 as 说明服
from app.services import 贯验 as 贯验服
from app.services import 窑规 as 窑规服
from app.services import 目录 as 目录服
from app.services import 窑位 as 窑位服
from app.services import 硬度尺 as 硬度尺服
from app.services import 报表 as 报表服
from app.services import 匣钵 as 匣钵服

静态目录 = Path(__file__).resolve().parent / "static"
COOKIE = "kiln_session"
端口 = int(os.environ.get("端口", "9000"))

app = Flask(__name__, static_folder=None)


def _账号() -> str:
    return 会话服.读取用户(request.cookies.get(COOKIE))


def _需登录() -> str:
    账号 = _账号()
    if not 账号:
        return ""
    return 账号


def _页(name: str):
    return send_from_directory(静态目录, name)


@app.before_request
def _boot():
    确保种子()


@app.get("/login")
def 登录页():
    return _页("login.html")


@app.post("/api/登录")
def api_登录():
    data = request.get_json(silent=True) or {}
    令牌 = 会话服.登录(str(data.get("账号") or ""), str(data.get("密码") or ""))
    if not 令牌:
        return jsonify({"错误": "账号或密码错误"}), 401
    resp = jsonify({"账号": data.get("账号"), "显示名": "窑长"})
    resp.set_cookie(COOKIE, 令牌, httponly=True, samesite="Lax")
    return resp


@app.post("/api/注销")
def api_注销():
    会话服.注销(request.cookies.get(COOKIE))
    resp = jsonify({"ok": True})
    resp.delete_cookie(COOKIE)
    return resp


@app.get("/api/我")
def api_我():
    账号 = _账号()
    if not 账号:
        return jsonify({"错误": "未登录"}), 401
    return jsonify({"账号": 账号})


def _护():
    if not _账号():
        return jsonify({"错误": "未登录"}), 401
    return None


@app.get("/")
def 首页():
    if not _账号():
        return redirect("/login")
    return _页("index.html")


@app.get("/坯批名册")
@app.get("/工艺曲线")
@app.get("/入窑装载")
@app.get("/旁路匣")
@app.get("/出窑贯验")
@app.get("/窑规")
def 业务页():
    if not _账号():
        return redirect("/login")
    mapping = {
        "/坯批名册": "坯批名册.html",
        "/工艺曲线": "工艺曲线.html",
        "/入窑装载": "入窑装载.html",
        "/旁路匣": "旁路匣.html",
        "/出窑贯验": "出窑贯验.html",
        "/窑规": "窑规.html",
    }
    return _页(mapping[request.path])


@app.get("/api/目录")
def api_目录():
    err = _护()
    if err:
        return err
    return jsonify(目录服.列表())


@app.get("/api/说明")
def api_说明():
    return jsonify(说明服.文案())


@app.get("/api/水位")
def api_水位():
    err = _护()
    if err:
        return err
    return jsonify(统计服.水位())


@app.get("/api/近痕")
def api_近痕():
    err = _护()
    if err:
        return err
    return jsonify(统计服.近痕())


@app.get("/api/坯批")
def api_坯批列表():
    err = _护()
    if err:
        return err
    return jsonify(坯批服.列表(request.args.get("状态")))


@app.get("/api/坯批/<bid>")
def api_坯批详情(bid: str):
    err = _护()
    if err:
        return err
    row = 坯批服.详情(bid)
    if not row:
        return jsonify({"错误": "不存在"}), 404
    return jsonify(row)


@app.post("/api/坯批")
def api_坯批新建():
    err = _护()
    if err:
        return err
    try:
        return jsonify(坯批服.新建(request.get_json(silent=True) or {}))
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.post("/api/坯批/<bid>/停用")
def api_坯批停用(bid: str):
    err = _护()
    if err:
        return err
    try:
        return jsonify(坯批服.停用(bid))
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.get("/api/工艺")
def api_工艺列表():
    err = _护()
    if err:
        return err
    return jsonify(工艺服.列表())


@app.post("/api/工艺")
def api_工艺新建():
    err = _护()
    if err:
        return err
    try:
        return jsonify(工艺服.新建(request.get_json(silent=True) or {}))
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.post("/api/工艺/<cid>/状态")
def api_工艺状态(cid: str):
    err = _护()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    try:
        return jsonify(工艺服.改状态(cid, str(data.get("状态") or "")))
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.get("/api/入窑")
def api_入窑列表():
    err = _护()
    if err:
        return err
    return jsonify(入窑服.列表())


@app.post("/api/入窑")
def api_入窑装载():
    err = _护()
    if err:
        return err
    try:
        return jsonify(入窑服.装载(request.get_json(silent=True) or {}))
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.post("/api/入窑/<lid>/待检")
def api_入窑待检(lid: str):
    err = _护()
    if err:
        return err
    try:
        return jsonify(入窑服.标待检(lid))
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.get("/api/旁路")
def api_旁路列表():
    err = _护()
    if err:
        return err
    return jsonify(旁路服.列表())


@app.post("/api/旁路")
def api_旁路入匣():
    err = _护()
    if err:
        return err
    try:
        return jsonify(旁路服.入匣(request.get_json(silent=True) or {}))
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.get("/api/贯验")
def api_贯验列表():
    err = _护()
    if err:
        return err
    return jsonify(贯验服.列表())


@app.post("/api/贯验")
def api_贯验提交():
    err = _护()
    if err:
        return err
    try:
        return jsonify(贯验服.提交(request.get_json(silent=True) or {}))
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.get("/api/对拍/<lid>")
def api_对拍(lid: str):
    err = _护()
    if err:
        return err
    try:
        return jsonify(贯验服.对拍(lid))
    except ValueError as e:
        return jsonify({"错误": str(e)}), 400


@app.get("/api/窑规")
def api_窑规():
    err = _护()
    if err:
        return err
    return jsonify(窑规服.列表())


@app.post("/api/窑规")
def api_窑规改():
    err = _护()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    try:
        return jsonify(窑规服.改(str(data.get("键") or ""), str(data.get("值") or "")))
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.post("/api/夹具/正常")
def api_夹具正常():
    err = _护()
    if err:
        return err
    try:
        return jsonify(夹具服.装正常())
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.post("/api/夹具/色差旁路")
def api_夹具旁路():
    err = _护()
    if err:
        return err
    try:
        return jsonify(夹具服.造色差旁路())
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.post("/api/夹具/峰值不足")
def api_夹具峰值():
    err = _护()
    if err:
        return err
    return jsonify(夹具服.造峰值不足())


@app.post("/api/夹具/同窑位双装")
def api_夹具双装():
    err = _护()
    if err:
        return err
    try:
        return jsonify(夹具服.造同窑位双装())
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.get("/api/匣钵")
def api_匣钵():
    err = _护()
    if err:
        return err
    return jsonify(匣钵服.列表())




@app.get("/api/窑位")
def api_窑位():
    err = _护()
    if err:
        return err
    return jsonify(窑位服.摘要())


@app.post("/api/硬度预检")
def api_硬度预检():
    err = _护()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    try:
        return jsonify(
            硬度尺服.预检(
                str(data.get("工艺编号") or ""),
                float(data.get("硬度") or 0),
                float(data.get("色差") or 0),
            )
        )
    except ValueError as exc:
        return jsonify({"错误": str(exc)}), 400


@app.get("/api/报表")
def api_报表():
    err = _护()
    if err:
        return err
    return jsonify(报表服.日报())

@app.get("/static/<path:filename>")
def 静态(filename: str):
    return send_from_directory(静态目录, filename)


def main() -> None:
    确保种子()
    serve(app, host="0.0.0.0", port=端口)


if __name__ == "__main__":
    main()
