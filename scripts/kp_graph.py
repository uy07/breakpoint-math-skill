# -*- coding: utf-8 -*-
"""断点 · 知识点图谱共享加载器（被 variants.py / progress.py 引用）。"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GRAPH_PATH = ROOT / "assets" / "kp-graph.json"

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass
if hasattr(sys.stdin, "reconfigure"):
    try:
        sys.stdin.reconfigure(encoding="utf-8")
    except Exception:
        pass

GRAPH = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
SUBJECTS = GRAPH["subjects"]
CHAPTERS = GRAPH["chapters"]
KPS = GRAPH["kps"]
KP = {k["id"]: k for k in KPS}
SUBJECT_ORDER = ["gao", "xd", "gl"]

STATUS = {
    "broken": {"t": "当前断点", "icon": "🔴", "c": "#ef4444"},
    "weak": {"t": "有漏洞", "icon": "🟠", "c": "#f59e0b"},
    "fixed": {"t": "已修复", "icon": "🟢", "c": "#10b981"},
    "ok": {"t": "掌握良好", "icon": "🟢", "c": "#22c55e"},
    "none": {"t": "未检测", "icon": "⚪", "c": "#94a3b8"},
}
STATUS_ORDER = {"broken": 0, "weak": 1, "fixed": 2, "ok": 3, "none": 4}

LV_STATUS = {
    "cleared": "已通关",
    "current": "闯关中 · 未通关",
    "broken": "有断点 · 未通关",
    "weak": "薄弱 · 未通关",
    "near": "已修复 · 待通关",
    "none": "未开始",
}
LV_ORDER = {"current": 0, "broken": 1, "weak": 2, "near": 3, "none": 4, "cleared": 5}


def subject_name(sub):
    return SUBJECTS.get(sub, {}).get("n", sub)


def kp_name(kp_id):
    k = KP.get(kp_id)
    return k["n"] if k else kp_id


def status_text(st):
    return STATUS.get(st, STATUS["none"])["t"]


def chapter_of(kp_id):
    """返回 (第几大关 1-based, chapter dict)；找不到返回 (0, None)。"""
    for i, c in enumerate(CHAPTERS, 1):
        if kp_id in c["kps"]:
            return i, c
    return 0, None


def chapter_title(kp_id):
    no, ch = chapter_of(kp_id)
    if not ch:
        return "未分章"
    return "第%02d大关 · %s" % (no, ch["n"])


def variant_levels(kp_id):
    k = KP.get(kp_id)
    return [v["lv"] for v in (k["v"] if k else [])]


def max_builtin_level(kp_id):
    lv = variant_levels(kp_id)
    return max(lv) if lv else 0


def depths():
    d = {}

    def calc(kp_id):
        if kp_id in d:
            return d[kp_id]
        kp = KP[kp_id]
        d[kp_id] = 0
        if not kp["pre"]:
            return 0
        m = 0
        for p in kp["pre"]:
            if p in KP:
                m = max(m, calc(p))
        d[kp_id] = m + 1
        return d[kp_id]

    for kp in KPS:
        calc(kp["id"])
    return d


LEVEL_NAME = {1: "基础", 2: "巩固", 3: "挑战"}


def level_to_int(val, default=1):
    if isinstance(val, bool):
        return default
    if isinstance(val, int):
        return val
    if isinstance(val, float):
        return int(val)
    s = str(val or "").strip()
    if s.isdigit():
        return int(s)
    for k, v in LEVEL_NAME.items():
        if v in s:
            return k
    return default
