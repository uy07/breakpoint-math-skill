# -*- coding: utf-8 -*-
"""断点 · 学习进度状态机与报告。

记录：诊断会话（diag）、变式训练作答（variant）、原题重写验证（rewrite）；
查询：进度总览（status）、导出 Markdown 学习诊断报告（report）；
重置：reset --yes。

状态文件默认是当前目录的 breakpoint-progress.json（可用 --state 或环境变量 BREAKPOINT_STATE 指定）。
所有子命令成功时输出 JSON（status 默认输出 Markdown 文本，加 --json 输出机器可读摘要）。
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kp_graph as G

STATE_VERSION = 1
MAX_SESSIONS = 12
DEFAULT_STATE = "breakpoint-progress.json"
VIC = {
    "ok": "✓", "broken": "✕", "suspect": "?",
    "right": "✅", "equiv": "🟰", "wrong": "❌", "unknown": "🤔", "giveup": "🏳️", "solved": "✅", "self": "🖐",
}


def now_ms():
    return int(time.time() * 1000)


def fmt_time(ms, sec=False):
    if not ms:
        return "—"
    d = datetime.fromtimestamp(ms / 1000.0)
    return d.strftime("%Y-%m-%d %H:%M:%S" if sec else "%Y-%m-%d %H:%M")


def die(msg, code=1):
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False))
    sys.exit(code)


def dump(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def resolve_state_path(cli_path):
    return Path(cli_path or os.environ.get("BREAKPOINT_STATE") or DEFAULT_STATE)


def new_state():
    t = now_ms()
    return {"version": STATE_VERSION, "created": t, "updated": t, "current": "", "kps": {}, "cleared": {}, "sessions": []}


def load_state(path):
    if path.exists():
        try:
            st = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            die("进度文件解析失败（%s）：%s" % (path, e))
        if not isinstance(st, dict):
            die("进度文件格式不对：%s" % path)
    else:
        st = new_state()
    st.setdefault("version", STATE_VERSION)
    st.setdefault("created", now_ms())
    st.setdefault("updated", now_ms())
    st.setdefault("current", "")
    st.setdefault("kps", {})
    st.setdefault("cleared", {})
    st.setdefault("sessions", [])
    return st


def save_state(path, st):
    st["updated"] = now_ms()
    path.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")


def kp_state(st, kp_id):
    s = st["kps"].get(kp_id)
    if not isinstance(s, dict):
        s = {"st": "none", "err": 0, "att": 0, "ok": 0, "last": 0, "lv": 0}
        st["kps"][kp_id] = s
    for k, v in (("st", "none"), ("err", 0), ("att", 0), ("ok", 0), ("last", 0), ("lv", 0)):
        s.setdefault(k, v)
    return s


def read_payload(args):
    raw = None
    if getattr(args, "file", None):
        p = Path(args.file)
        if not p.exists():
            die("找不到 payload 文件：%s" % args.file)
        raw = p.read_text(encoding="utf-8-sig")
    elif getattr(args, "json", None):
        raw = args.json
    else:
        raw = sys.stdin.read()
    if not raw or not raw.strip():
        die("没有收到 payload：请用 --file <json文件>、--json '<json>' 或标准输入传入 JSON")
    try:
        data = json.loads(raw.lstrip("\ufeff"))
    except Exception as e:
        die("payload 不是合法 JSON：%s" % e)
    if not isinstance(data, dict):
        die("payload 顶层必须是 JSON 对象")
    return data


def get_kp_id(p):
    kp_id = p.get("kpId") or p.get("kp_id") or p.get("kp")
    if not kp_id or kp_id not in G.KP:
        die("kpId 无效：%r；必须取 references/knowledge-graph.md 里的 32 个 id 之一" % (kp_id,))
    return kp_id


# ---------------- 进度计算（对齐网页版 V11 规则） ----------------

def is_cleared(st, kp_id):
    return kp_id in st["cleared"]


def is_pass(verdict):
    return verdict in ("right", "equiv", "solved")


def pre_missing(st, kp_id):
    return [p for p in G.KP[kp_id]["pre"] if not is_cleared(st, p)]


def is_locked(st, kp_id):
    return (not is_cleared(st, kp_id)) and len(pre_missing(st, kp_id)) > 0


def lv_state(st, kp_id):
    if is_cleared(st, kp_id):
        return "cleared"
    if st.get("current") == kp_id:
        return "current"
    name = (st["kps"].get(kp_id) or {}).get("st", "none")
    if name == "broken":
        return "broken"
    if name == "weak":
        return "weak"
    if name in ("fixed", "ok"):
        return "near"
    return "none"


def chapter_progress(st, c):
    total = len(c["kps"])
    done = sum(1 for i in c["kps"] if is_cleared(st, i))
    return done, total


def chapter_state(st, c):
    done, total = chapter_progress(st, c)
    if total and done == total:
        return "已通关"
    if st.get("current") in c["kps"]:
        return "闯关中"
    has_st = any((st["kps"].get(i) or {}).get("st", "none") != "none" for i in c["kps"])
    bad = any((not is_cleared(st, i)) and (st["kps"].get(i) or {}).get("st") in ("broken", "weak") for i in c["kps"])
    if bad:
        return "有待修复"
    return "进行中" if has_st else "未开启"


def chapter_stars(st, c):
    return sum((st["cleared"].get(i) or {}).get("stars", 0) for i in c["kps"])


def cleared_count(st):
    return sum(1 for k in G.KPS if is_cleared(st, k["id"]))


def detected_kps(st):
    ks = [k for k in G.KPS if (st["kps"].get(k["id"]) or {}).get("st", "none") != "none"]
    ks.sort(key=lambda k: (G.STATUS_ORDER[st["kps"][k["id"]]["st"]], -int(st["kps"][k["id"]].get("err", 0))))
    return ks


def report_stats(st):
    ks = detected_kps(st)
    hist = st["sessions"]
    allvars = [v for r in hist for v in r.get("vars", [])]
    return {
        "nKp": len(ks),
        "nBroken": sum(1 for k in ks if st["kps"][k["id"]]["st"] in ("broken", "weak")),
        "nFixed": sum(1 for k in ks if st["kps"][k["id"]]["st"] in ("fixed", "ok")),
        "att": sum(int(st["kps"][k["id"]].get("att", 0)) for k in ks),
        "err": sum(int(st["kps"][k["id"]].get("err", 0)) for k in ks),
        "nSess": len(hist),
        "nVar": len(allvars),
        "nVarOk": sum(1 for v in allvars if is_pass(v.get("verdict"))),
    }


def up_base(st_name):
    return {"broken": 10, "weak": 6, "none": 2, "ok": 0, "fixed": -2}.get(st_name, 2)


def trace_upstream(st, kp_id, max_depth=3):
    seen = {kp_id}
    out = []

    def walk(pid, depth):
        kp = G.KP.get(pid)
        if not kp or depth >= max_depth:
            return
        for pre in kp["pre"]:
            if pre not in G.KP or pre in seen:
                continue
            seen.add(pre)
            s = st["kps"].get(pre) or {"st": "none", "err": 0}
            score = up_base(s.get("st", "none")) + int(s.get("err", 0)) * 2 - (depth + 1) * 0.8
            out.append({
                "id": pre, "name": G.kp_name(pre), "depth": depth + 1,
                "st": s.get("st", "none"), "statusText": G.status_text(s.get("st", "none")),
                "err": int(s.get("err", 0)), "score": round(score, 2),
            })
            walk(pre, depth + 1)

    walk(kp_id, 0)
    out.sort(key=lambda x: -x["score"])
    return out


def learn_path(st):
    targets = [i for i, s in st["kps"].items() if s.get("st") in ("broken", "weak") and i in G.KP]
    seen = {}

    def add(i):
        if i not in G.KP or i in seen:
            return
        seen[i] = True
        for p in G.KP[i]["pre"]:
            add(p)

    for t in targets:
        add(t)
    d = G.depths()
    rank = {"broken": 0, "weak": 1, "none": 2, "ok": 3, "fixed": 4}
    items = []
    for i in seen:
        s = st["kps"].get(i) or {"st": "none", "err": 0}
        items.append({"id": i, "name": G.kp_name(i), "target": i in targets, "depth": d.get(i, 0),
                      "st": s.get("st", "none"), "err": int(s.get("err", 0))})
    items = [it for it in items if it["target"] or it["st"] not in ("ok", "fixed")]
    items.sort(key=lambda it: (it["depth"], rank[it["st"]]))
    return items


def level_next(st, kp_id, limit=3):
    cands = [k for k in G.KPS if k["id"] != kp_id and not is_cleared(st, k["id"]) and not is_locked(st, k["id"])]
    direct = [k for k in cands if kp_id in k["pre"]]
    ready = [k for k in cands if all(is_cleared(st, p) for p in k["pre"])]
    _, ch = G.chapter_of(kp_id)
    same = [k for k in cands if ch and k["id"] in ch["kps"]]
    out = []

    def add(arr):
        for k in arr:
            if len(out) < limit and k not in out:
                out.append(k)

    add(direct)
    add([k for k in same if all(is_cleared(st, p) for p in k["pre"])])
    add(ready)
    add(same)
    if not out:
        add([k for k in G.KPS if not is_cleared(st, k["id"]) and not is_locked(st, k["id"])])
    return [{"id": k["id"], "name": k["n"]} for k in out]


def unfinished_levels(st):
    items = []
    for k in G.KPS:
        if is_cleared(st, k["id"]):
            continue
        ls = lv_state(st, k["id"])
        if ls == "none":
            continue
        no, ch = G.chapter_of(k["id"])
        items.append({"kp": k, "ch": ch, "no": no, "ls": ls, "st": st["kps"].get(k["id"]) or {}})
    items.sort(key=lambda x: (G.LV_ORDER[x["ls"]], x["no"]))
    return items


def ensure_latest_session(st, kp_id):
    if not st["sessions"]:
        t = now_ms()
        st["sessions"].append({
            "id": t, "time": fmt_time(t), "drill": True, "problem": "", "think": "", "engine": "drill",
            "steps": [], "broken": -1, "kpId": kp_id, "diagnosis": "", "bridge": "", "next": "",
            "raw": {}, "rw": [], "vars": [], "notes": [],
        })
    return st["sessions"][-1]


# ---------------- 子命令 ----------------

def cmd_diag(st, p):
    kp_id = get_kp_id(p)
    steps_in = p.get("steps")
    if not isinstance(steps_in, list) or not steps_in:
        die("diag 需要非空的 steps 数组：[{t/v/r}] 或 [{text/verdict/reason}]")
    steps = []
    for s in steps_in:
        if isinstance(s, str):
            steps.append({"t": s, "v": "ok", "r": ""})
        elif isinstance(s, dict):
            steps.append({
                "t": str(s.get("t", s.get("text", ""))),
                "v": str(s.get("v", s.get("verdict", "ok"))),
                "r": str(s.get("r", s.get("reason", ""))),
            })
        else:
            die("steps 的元素必须是字符串或对象")
    for s in steps:
        if s["v"] not in ("ok", "broken", "suspect"):
            die("step verdict 只能是 ok / broken / suspect，收到：%r" % s["v"])
    if p.get("broken") is not None:
        try:
            broken = int(p["broken"])  # 0 起始下标；-1 表示无断点
        except Exception:
            broken = -1
    elif p.get("brokenIndex") is not None:
        try:
            b = int(p["brokenIndex"])  # 模型约定：1 起始，0 表示无断点
            broken = b - 1 if b > 0 else -1
        except Exception:
            broken = -1
    else:
        broken = next((i for i, s in enumerate(steps) if s["v"] == "broken"), -1)
    if broken >= len(steps):
        broken = len(steps) - 1
    if broken < 0:
        broken = -1
    raw = p.get("raw") if isinstance(p.get("raw"), dict) else {}
    t = now_ms()
    sess = {
        "id": t, "time": fmt_time(t), "problem": str(p.get("problem", "")), "think": str(p.get("think", "")),
        "engine": str(p.get("engine") or "llm"), "steps": steps, "broken": broken, "kpId": kp_id,
        "diagnosis": str(p.get("diagnosis", "")), "bridge": str(p.get("bridge", "")),
        "next": str(p.get("next", p.get("nextAdvice", ""))), "raw": raw,
        "rw": [], "vars": [], "notes": p.get("notes") if isinstance(p.get("notes"), list) else [],
    }
    st["sessions"].append(sess)
    if len(st["sessions"]) > MAX_SESSIONS:
        st["sessions"] = st["sessions"][-MAX_SESSIONS:]
    st["current"] = kp_id
    s = kp_state(st, kp_id)
    if broken >= 0:
        s["st"] = "broken"
        s["err"] += 1
        s["last"] = t
    dump({
        "ok": True, "sessionId": sess["id"], "kpId": kp_id, "kpName": G.kp_name(kp_id),
        "subject": G.subject_name(G.KP[kp_id]["s"]), "chapter": G.chapter_title(kp_id),
        "broken": broken, "kpStatus": s["st"], "statusText": G.status_text(s["st"]),
        "need": G.max_builtin_level(kp_id) or 3,
        "upstream": trace_upstream(st, kp_id, 3)[:3],
        "cleared": is_cleared(st, kp_id),
    })
    return st


def cmd_variant(st, p):
    kp_id = get_kp_id(p)
    verdict = str(p.get("verdict", "")).strip().lower()
    if verdict not in ("right", "equiv", "wrong", "giveup"):
        die("verdict 只能是 right / equiv / wrong / giveup，收到：%r" % p.get("verdict"))
    lv = G.level_to_int(p.get("lv", p.get("level", 1)), 1)
    lv = min(3, max(1, lv))
    try:
        hints = int(p.get("hints", 0) or 0)
        atts = int(p.get("atts", 1) or 1)
    except Exception:
        hints, atts = 0, 1
    t = now_ms()
    sess = ensure_latest_session(st, kp_id)
    s = kp_state(st, kp_id)
    s["att"] += 1
    s["last"] = t
    sess["vars"].append({
        "kpId": kp_id, "lv": lv, "q": str(p.get("q", "")), "a": str(p.get("a", "")),
        "hints": hints, "atts": atts, "verdict": verdict, "ans": str(p.get("ans", "")),
        "source": str(p.get("source", "") or ""), "t": t, "time": fmt_time(t),
    })
    if is_pass(verdict):
        s["ok"] += 1
        s["lv"] = max(int(s.get("lv", 0)), lv)
    else:
        s["err"] += 1
        if s["st"] != "broken":
            s["st"] = "weak"
    st["current"] = kp_id
    need = p.get("need")
    need = int(need) if need else (G.max_builtin_level(kp_id) or 3)
    passed = sorted({v["lv"] for v in sess["vars"]
                     if v.get("kpId") == kp_id and is_pass(v.get("verdict")) and int(v.get("lv", 0)) >= 1})
    cleared_info = None
    if need >= 1 and all(L in passed for L in range(1, need + 1)):
        stars = 3 if s["err"] <= 1 else (2 if s["err"] <= 3 else 1)
        is_new = not is_cleared(st, kp_id)
        st["cleared"][kp_id] = {"at": t, "stars": stars, "err": s["err"], "ok": s["ok"]}
        s["st"] = "fixed" if s["err"] > 0 else "ok"
        cleared_info = {
            "new": is_new, "stars": stars, "need": need,
            "clearedCount": cleared_count(st), "total": len(G.KPS),
            "next": level_next(st, kp_id, 2),
        }
    dump({
        "ok": True, "kpId": kp_id, "kpName": G.kp_name(kp_id), "verdict": verdict, "lv": lv,
        "kpStatus": s["st"], "statusText": G.status_text(s["st"]), "masteryLv": s["lv"],
        "passedLevels": passed, "need": need,
        "cleared": cleared_info,
        "stats": {"err": s["err"], "ok": s["ok"], "att": s["att"]},
        "current": st["current"],
    })
    return st


def cmd_rewrite(st, p):
    kp_id = get_kp_id(p)
    fixed = bool(p.get("fixed"))
    t = now_ms()
    sess = ensure_latest_session(st, kp_id)
    sess.setdefault("rw", []).append({
        "n": p.get("n", 1), "orig": str(p.get("orig", "")), "text": str(p.get("text", "")),
        "fixed": fixed, "note": str(p.get("note", "")), "t": t,
    })
    s = kp_state(st, kp_id)
    if fixed:
        s["ok"] += 1
        s["last"] = t
        if s["st"] == "broken":
            s["st"] = "fixed"
    dump({
        "ok": True, "kpId": kp_id, "kpName": G.kp_name(kp_id), "fixed": fixed,
        "kpStatus": s["st"], "statusText": G.status_text(s["st"]),
    })
    return st


def summary(st):
    cur = st.get("current") if st.get("current") in G.KP else ""
    weak = [k for k in detected_kps(st) if st["kps"][k["id"]]["st"] in ("broken", "weak")]
    fixed = [k for k in detected_kps(st) if st["kps"][k["id"]]["st"] in ("fixed", "ok")]
    return {
        "ok": True,
        "current": {"id": cur, "name": G.kp_name(cur), "chapter": G.chapter_title(cur),
                    "status": G.LV_STATUS[lv_state(st, cur)], "statusText": G.status_text((st["kps"].get(cur) or {}).get("st", "none"))} if cur else None,
        "cleared": cleared_count(st),
        "total": len(G.KPS),
        "detected": len(detected_kps(st)),
        "weak": [{"id": k["id"], "name": k["n"], "status": G.status_text(st["kps"][k["id"]]["st"]),
                  "err": st["kps"][k["id"]]["err"]} for k in weak],
        "fixed": [{"id": k["id"], "name": k["n"]} for k in fixed],
        "recommendedNext": level_next(st, cur, 3) if cur else [],
        "chapters": [{"no": i + 1, "name": c["n"], "subject": G.subject_name(c["s"]),
                      "done": chapter_progress(st, c)[0], "total": chapter_progress(st, c)[1],
                      "state": chapter_state(st, c)} for i, c in enumerate(G.CHAPTERS)],
    }


def status_markdown(st):
    L = []
    cur = st.get("current") if st.get("current") in G.KP else ""
    det = detected_kps(st)
    weak = [k for k in det if st["kps"][k["id"]]["st"] in ("broken", "weak")]
    fixed = [k for k in det if st["kps"][k["id"]]["st"] in ("fixed", "ok")]
    L.append("# 断点 · 学习进度")
    L.append("")
    head = "- 已通关：**%d / %d** 小关 ｜ 已检测：%d / %d 个知识点" % (cleared_count(st), len(G.KPS), len(det), len(G.KPS))
    if cur:
        head += " ｜ 当前关卡：%s · %s（%s）" % (G.chapter_title(cur), G.kp_name(cur), G.LV_STATUS[lv_state(st, cur)])
    L.append(head)
    L.append("- 当前断点/漏洞：%s ｜ 已修复/掌握良好：%s" % (
        "、".join("%s（%s，错 %d 次）" % (k["n"], G.status_text(st["kps"][k["id"]]["st"]), st["kps"][k["id"]]["err"]) for k in weak) or "无",
        "、".join(k["n"] for k in fixed) or "无"))
    L.append("")
    L.append("## 12 大关卡总览")
    L.append("")
    L.append("| # | 大关卡 | 学科 | 小关卡 | 已通关 | 状态 |")
    L.append("| --- | --- | --- | --- | --- | --- |")
    for i, c in enumerate(G.CHAPTERS):
        done, total = chapter_progress(st, c)
        L.append("| %d | %s | %s | %d | %d | %s |" % (i + 1, c["n"], G.subject_name(c["s"]), total, done, chapter_state(st, c)))
    L.append("")
    L.append("## 尚未通关的关卡（当前弱项）")
    L.append("")
    un = unfinished_levels(st)
    if not un:
        L.append("- 暂无（还没有诊断记录，或已检测的关卡都已通关）")
    for x in un:
        pre = [G.kp_name(p) for p in x["kp"]["pre"] if not is_cleared(st, p)]
        no = x["no"]
        title = ("第%02d大关 · %s · " % (no, x["ch"]["n"])) if x["ch"] else ""
        L.append("- 【%s】%s%s（出错 %d 次%s）" % (
            G.LV_STATUS[x["ls"]], title, x["kp"]["n"], x["st"].get("err", 0),
            ("；前置未通关：" + "、".join(pre)) if pre else ""))
    L.append("")
    L.append("## 已通关关卡")
    L.append("")
    cl = [k for k in G.KPS if is_cleared(st, k["id"])]
    if not cl:
        L.append("- 暂无。完成一关的变式训练（内置题库需过全部档位；AI 出题需过 基础→巩固→挑战）后会自动记入这里。")
    for k in cl:
        c = st["cleared"][k["id"]]
        L.append("- %s · %s（%s，%s）" % (G.chapter_title(k["id"]), k["n"], "★" * int(c.get("stars", 1)), fmt_time(c.get("at"))))
    L.append("")
    nxt = level_next(st, cur, 3) if cur else []
    if nxt:
        L.append("## 推荐下一关")
        L.append("")
        for k in nxt:
            L.append("- %s · %s（%s）" % (G.chapter_title(k["id"]), k["name"], k["id"]))
        L.append("")
    return "\n".join(L)


def md_wrong_chain(st):
    L = ["## 五、错题链", ""]
    mp = {}
    for r in st["sessions"]:
        for v in r.get("vars", []):
            kid = v.get("kpId") or r.get("kpId") or ""
            if kid not in G.KP:
                continue
            mp.setdefault(kid, {"kp": G.KP[kid], "records": []})["records"].append({"v": v, "time": r.get("time", "")})
    lst = [m for m in mp.values() if any(not is_pass(x["v"].get("verdict")) for x in m["records"])]
    lst.sort(key=lambda m: -sum(1 for x in m["records"] if not is_pass(x["v"].get("verdict"))))
    if not lst:
        L.append("（暂无错题记录。变式训练答错或主动求提示后，这里会按知识点把错题串成链。）")
        return L
    L.append("> 每个链环 = 一次错题：错在哪 → 正确答案是什么 → 后来有没有重练通过。按知识点聚合，用来区分「同一个漏洞反复错」和「一次补上」。")
    L.append("")
    for i, m in enumerate(lst, 1):
        k = m["kp"]
        s = st["kps"].get(k["id"]) or {"st": "none", "err": 0, "ok": 0, "lv": 0}
        lv = int(s.get("lv", 0))
        bar = " → ".join(("✅ " if lv > j else "⬜ ") + t for j, t in enumerate(["基础", "巩固", "挑战"]))
        L.append("### %d. %s · %s（%s）" % (i, G.subject_name(k["s"]), k["n"], G.status_text(s.get("st", "none"))))
        L.append("")
        L.append("**掌握度**：%s（当前 Lv%d）" % (bar, lv))
        L.append("")
        for j, x in enumerate(m["records"], 1):
            v = x["v"]
            vd = {"giveup": "🏳️ 主动求提示", "wrong": "❌ 错误", "unknown": "🤔 未判定"}.get(
                v.get("verdict"), "✅ 通过")
            L.append("- **%d** [%s] %s" % (j, x["time"] or "—", str(v.get("q", "")).replace("\n", " ")))
            L.append("  - 判定：%s（提示第 %s 级，尝试 %s 次）" % (vd, v.get("hints", 0), v.get("atts", 0)))
            if v.get("ans"):
                L.append("  - 学生作答：%s" % str(v["ans"]).replace("\n", " "))
            if v.get("a"):
                L.append("  - 正确答案：%s" % str(v["a"]).replace("\n", " "))
        L.append("")
        ok_n = sum(1 for x in m["records"] if is_pass(x["v"].get("verdict")))
        bad_n = len(m["records"]) - ok_n
        L.append("**链路结论**：错 %d 次 / 通过 %d 次；%s" % (
            bad_n, ok_n,
            "✅ 已闭环。" if ok_n > 0 and s.get("st") in ("fixed", "ok") else "⚠ 仍未闭环——建议从漏洞图点进「%s」做专项训练。" % k["n"]))
        L.append("")
    return L


def md_upstream_path(st):
    L = ["## 六、上游溯源与学习路径", "", "### 上游溯源"]
    rows = [(G.KP[i], trace_upstream(st, i, 3)[:3]) for i, s in st["kps"].items()
            if s.get("st") in ("broken", "weak") and i in G.KP]
    if not rows:
        L.append("- 暂无断点记录。")
    for kp, up in rows:
        t = "、".join("「%s」（%d 层，出错 %d 次）" % (u["name"], u["depth"], u["err"]) for u in up) or "（无前置依赖）"
        L.append("- 「%s」断点 → 最可疑上游：%s。" % (kp["n"], t))
    L.append("")
    L.append("### 推荐学习路径")
    path = learn_path(st)
    if not path:
        L.append("- 暂无薄弱知识点。")
    for i, it in enumerate(path, 1):
        L.append("%d. 「%s」（%s · 状态：%s）" % (i, it["name"], "断点" if it["target"] else "前置", G.status_text(it["st"])))
    L.append("")
    return L


def md_level_section(st):
    L = ["## 七、闯关关卡进度", ""]
    cur = st.get("current") if st.get("current") in G.KP else ""
    L.append("> 32 个知识点组织成 12 个大关卡 / 32 个小关卡：诊断出问题会自动代入对应小关卡；基础/巩固/挑战全部通过才算通关。")
    L.append("")
    L.append("### 当前关卡")
    if cur:
        s = st["kps"].get(cur) or {}
        L.append("- **%s · %s**（%s）" % (G.chapter_title(cur), G.kp_name(cur), G.LV_STATUS[lv_state(st, cur)]))
        _, ch = G.chapter_of(cur)
        done, total = chapter_progress(st, ch) if ch else (0, 0)
        L.append("- 本大关进度：已通关 %d / %d 小关；本关出错 %d 次、做对 %d 次、掌握度 Lv%d。" % (
            done, total, s.get("err", 0), s.get("ok", 0), s.get("lv", 0)))
        c = st["cleared"].get(cur)
        if c:
            L.append("- 通关评级：%s（%s）" % ("★" * int(c.get("stars", 1)), fmt_time(c.get("at"))))
        else:
            L.append("- 状态：尚未通关，进度已自动保存；可继续训练或导出本报告查看弱项。")
    else:
        L.append("- 还没有进入关卡。输入一道题并写出思路，诊断后会自动代入对应小关卡。")
    L.append("")
    L.append("### 大关卡总览")
    L.append("")
    L.append("| # | 大关卡 | 学科 | 小关卡 | 已通关 | 状态 |")
    L.append("| --- | --- | --- | --- | --- | --- |")
    for i, c in enumerate(G.CHAPTERS):
        done, total = chapter_progress(st, c)
        L.append("| %d | %s | %s | %d | %d | %s |" % (i + 1, c["n"], G.subject_name(c["s"]), total, done, chapter_state(st, c)))
    L.append("")
    L.append("### 尚未通关的关卡（当前弱项）")
    un = unfinished_levels(st)
    if not un:
        L.append("- 所有已检测的小关卡都已通关 🎉")
    for x in un:
        pre = [G.kp_name(p) for p in x["kp"]["pre"] if not is_cleared(st, p)]
        title = ("第%02d大关 · %s · " % (x["no"], x["ch"]["n"])) if x["ch"] else ""
        L.append("- 【%s】%s%s（出错 %d 次%s）" % (
            G.LV_STATUS[x["ls"]], title, x["kp"]["n"], x["st"].get("err", 0),
            ("；前置未通关：" + "、".join(pre)) if pre else ""))
    L.append("")
    L.append("### 已通关关卡")
    cl = [k for k in G.KPS if is_cleared(st, k["id"])]
    if not cl:
        L.append("- 暂无。完成一关的变式训练（基础/巩固/挑战全过）后会自动记入这里。")
    for k in cl:
        c = st["cleared"][k["id"]]
        L.append("- %s · %s（%s，%s）" % (G.chapter_title(k["id"]), k["n"], "★" * int(c.get("stars", 1)), fmt_time(c.get("at"))))
    L.append("")
    return L


def md_report(st):
    L = []
    stats = report_stats(st)
    ks = detected_kps(st)
    hist = st["sessions"]
    L.append("# 数学学习诊断报告")
    L.append("")
    L.append("> 生成时间：%s ｜ 数据来源：断点诊断学习记录（最近 %d 次会话）" % (fmt_time(now_ms(), sec=True), len(hist)))
    L.append("")
    L.append("## 一、概览")
    L.append("")
    L.append("| 指标 | 数值 |")
    L.append("| --- | --- |")
    L.append("| 诊断会话数 | %d |" % stats["nSess"])
    L.append("| 已检测知识点 | %d / %d |" % (stats["nKp"], len(G.KPS)))
    L.append("| 存在漏洞（断点/薄弱） | %d |" % stats["nBroken"])
    L.append("| 已打通 / 掌握良好 | %d |" % stats["nFixed"])
    L.append("| 变式题训练记录 | %d 条（通过 %d 条） |" % (stats["nVar"], stats["nVarOk"]))
    L.append("| 累计作答 / 出错 | %d / %d |" % (stats["att"], stats["err"]))
    L.append("")
    L.append("## 二、知识点漏洞总览")
    L.append("")
    if ks:
        L.append("| 学科 | 知识点 | 状态 | 出错 | 做对 | 说明 |")
        L.append("| --- | --- | --- | --- | --- | --- |")
        for k in ks:
            s = st["kps"][k["id"]]
            L.append("| %s | %s | %s | %d | %d | %s |" % (
                G.subject_name(k["s"]), k["n"], G.status_text(s["st"]), s["err"], s["ok"],
                str(k.get("d", "")).replace("|", "／").replace("\n", " ")))
    else:
        L.append("（尚无知识点检测记录）")
    L.append("")
    L.append("## 三、知识点漏洞图（文本版）")
    L.append("")
    L.append("> 图例：%s；小格 = 基础/巩固/挑战通关进度。网页版的 SVG 漏洞图在命令行里以列表呈现。" % "，".join(
        "%s=%s" % (G.STATUS[k]["icon"], G.STATUS[k]["t"]) for k in ("broken", "weak", "fixed", "ok", "none")))
    L.append("")
    if ks:
        for sub in G.SUBJECT_ORDER:
            sub_ks = [k for k in ks if k["s"] == sub]
            if not sub_ks:
                continue
            L.append("### %s" % G.subject_name(sub))
            L.append("")
            for k in sub_ks:
                s = st["kps"][k["id"]]
                tot = G.max_builtin_level(k["id"]) or 3
                lv = int(s.get("lv", 0))
                bars = "".join("■" if lv > j else "□" for j in range(tot))
                L.append("- %s **%s**（%s）· 出错 %d 次 · 做对 %d 次 · 掌握度 Lv%d %s" % (
                    G.STATUS[s["st"]]["icon"], k["n"], G.status_text(s["st"]), s["err"], s["ok"], lv, bars))
            L.append("")
    else:
        L.append("（暂无漏洞图数据）")
        L.append("")
    L.append("## 四、断点证据链")
    L.append("")
    if not hist:
        L.append("（尚无诊断会话记录。输入一道题并说出你的思路后，这里会记录每一次「断在哪一步」的完整证据链。）")
        L.append("")
    for idx, r in enumerate(hist):
        n = idx + 1
        kp = G.KP.get(r.get("kpId")) if r.get("kpId") else None
        label = "专项训练" if r.get("drill") else ("AI 模型推理" if r.get("engine") == "llm" else "离线启发式引擎")
        L.append("### 会话 %d：%s（%s）" % (n, r.get("time", ""), label))
        L.append("")
        if r.get("problem"):
            L.append("**题目**：%s" % str(r["problem"]).replace("\n", " "))
            L.append("")
        if kp:
            if r.get("broken", -1) >= 0:
                suffix = "（思路第 %d 步断裂）" % (r["broken"] + 1)
            elif r.get("drill"):
                suffix = "（专项训练）"
            else:
                suffix = "（思路链条完整，未发现断裂）"
            L.append("**定位断点知识点**：%s%s" % (kp["n"], suffix))
        else:
            L.append("**定位断点知识点**：%s" % (("思路第 %d 步断裂" % (r["broken"] + 1)) if r.get("broken", -1) >= 0 else "未发现断裂"))
        L.append("")
        L.append("**逐步判定**：")
        L.append("")
        for i, s in enumerate(r.get("steps") or [], 1):
            L.append("%d. %s %s%s" % (i, VIC.get(s.get("v"), "?"), str(s.get("t", "")).replace("\n", " "),
                                      ("　——　" + str(s.get("r", "")).replace("\n", " ")) if s.get("r") else ""))
        L.append("")
        if (r.get("rw") or []):
            L.append("**重写验证（闭环）**：")
            L.append("")
            for i, x in enumerate(r["rw"], 1):
                L.append("- 第 %d 次 · 重写第 %s 步：%s　%s" % (
                    i, x.get("n", "?"), "✅ 已修复" if x.get("fixed") else "❌ 还没修对", str(x.get("note", "")).replace("\n", " ")))
                L.append("  - 重写内容：%s" % str(x.get("text", "")).replace("\n", " "))
            L.append("")
        raw = r.get("raw") or {}
        if raw.get("say") or raw.get("fix"):
            if raw.get("say"):
                L.append("**断裂原因**：%s" % raw["say"])
                L.append("")
            if raw.get("fix"):
                L.append("**正确做法**：%s" % raw["fix"])
                L.append("")
            if raw.get("quote") is not None:
                L.append("**证据引用**（学生原话）：> %s" % str(raw["quote"]).replace("\n", " "))
                L.append("")
        if r.get("diagnosis"):
            L.append("**诊断**：%s" % r["diagnosis"])
            L.append("")
        if r.get("bridge"):
            L.append("**知识桥接**：%s" % r["bridge"])
            L.append("")
        if r.get("next"):
            L.append("**下一步建议**：%s" % r["next"])
            L.append("")
        if raw.get("note"):
            L.append("**说明**：%s" % raw["note"])
            L.append("")
        if (r.get("vars") or []):
            L.append("**变式训练记录**：")
            L.append("")
            for v in r["vars"]:
                kpv = G.KP.get(v.get("kpId")) if v.get("kpId") else None
                vd = {"giveup": "主动求提示", "right": "正确", "equiv": "等价通过", "wrong": "错误", "unknown": "未判定"}.get(
                    v.get("verdict"), "通过")
                L.append("- %s [%s] %s → **%s**（提示用到第 %s 级，尝试 %s 次）" % (
                    VIC.get(v.get("verdict"), "·"), kpv["n"] if kpv else "变式",
                    str(v.get("q", "")).replace("\n", " "), vd, v.get("hints", 0), v.get("atts", 0)))
                if v.get("a"):
                    L.append("  - 参考答案：%s" % v["a"])
                if v.get("ans"):
                    L.append("  - 学生作答：%s" % str(v["ans"]).replace("\n", " "))
            L.append("")
        if r.get("notes"):
            L.append("**过程备注**：")
            for t in r["notes"]:
                L.append("- %s" % t)
            L.append("")
    L.extend(md_wrong_chain(st))
    L.extend(md_upstream_path(st))
    L.extend(md_level_section(st))
    L.append("## 八、结论与建议")
    L.append("")
    if not ks:
        L.append("还没有足够的检测数据。建议：找一道近期做错的题，完整写出你的思路，让诊断定位断点后做变式训练，再回来导出报告。")
    else:
        weak = [k for k in ks if st["kps"][k["id"]]["st"] in ("broken", "weak")]
        fixed = [k for k in ks if st["kps"][k["id"]]["st"] in ("fixed", "ok")]
        idx = 1
        if weak:
            L.append("%d. **优先补齐**：%s。这些知识点当前仍有漏洞，建议逐个进入专项训练（可先跑 `variants.py --kp <kpId>` 出题）。" % (
                idx, "、".join(k["n"] for k in weak)))
            for k in weak:
                pre = [G.kp_name(p) for p in k["pre"] if p in G.KP]
                if pre:
                    L.append("   - 「%s」依赖前置：%s。若反复出错，先退回前置知识点巩固。" % (k["n"], "、".join(pre)))
            idx += 1
        if fixed:
            L.append("%d. **已打通**：%s。建议一周后重做 1 道同类题防遗忘。" % (idx, "、".join(k["n"] for k in fixed)))
            idx += 1
        L.append("%d. **学习方法**：每次做错题，先自己写出思路步骤再对照诊断结果，重点看「✕ 断点」那一步的依据是否成立，而不是只看最终答案。" % idx)
    L.append("")
    L.append("---")
    L.append("*由「断点 · 数学学习诊断智能体」自动生成*")
    return "\n".join(L)


def cmd_status(st, args):
    if args.json:
        dump(summary(st))
    else:
        print(status_markdown(st))
    return st


def cmd_report(st, args):
    text = md_report(st)
    if args.out:
        out = Path(args.out)
        out.write_text(text, encoding="utf-8")
        dump({"ok": True, "out": str(out.resolve()), "chars": len(text)})
    else:
        print(text)
    return st


def cmd_reset(path, args):
    if not args.yes:
        die("重置会删除学习进度文件 %s；确认请加 --yes" % path)
    if path.exists():
        path.unlink()
    dump({"ok": True, "removed": str(path)})


def add_payload_args(p):
    p.add_argument("--file", help="payload JSON 文件路径")
    p.add_argument("--json", help="payload JSON 字符串")
    p.add_argument("--state", help="进度文件路径（默认 ./breakpoint-progress.json）")


def main(argv=None):
    ap = argparse.ArgumentParser(description="断点 · 学习进度状态机与学习诊断报告")
    sub = ap.add_subparsers(dest="cmd")

    p_diag = sub.add_parser("diag", help="记录一次断点诊断（追加会话、标记断点知识点）")
    add_payload_args(p_diag)

    p_var = sub.add_parser("variant", help="记录一次变式题作答判定（含通关判定）")
    add_payload_args(p_var)

    p_rw = sub.add_parser("rewrite", help="记录一次原题重写验证结果")
    add_payload_args(p_rw)

    p_status = sub.add_parser("status", help="查看学习进度总览")
    p_status.add_argument("--state", help="进度文件路径（默认 ./breakpoint-progress.json）")
    p_status.add_argument("--json", action="store_true", help="输出机器可读摘要 JSON")

    p_rep = sub.add_parser("report", help="导出 Markdown 学习诊断报告")
    p_rep.add_argument("--state", help="进度文件路径（默认 ./breakpoint-progress.json）")
    p_rep.add_argument("--out", help="写入文件（如 数学学习诊断报告.md）；不传则打印到标准输出")

    p_reset = sub.add_parser("reset", help="清空学习进度（需 --yes 确认）")
    p_reset.add_argument("--state", help="进度文件路径（默认 ./breakpoint-progress.json）")
    p_reset.add_argument("--yes", action="store_true")

    args = ap.parse_args(argv)
    if not args.cmd:
        ap.print_help()
        return 0
    path = resolve_state_path(getattr(args, "state", None))
    if args.cmd == "reset":
        cmd_reset(path, args)
        return 0
    st = load_state(path)
    if args.cmd == "diag":
        st = cmd_diag(st, read_payload(args))
        save_state(path, st)
    elif args.cmd == "variant":
        st = cmd_variant(st, read_payload(args))
        save_state(path, st)
    elif args.cmd == "rewrite":
        st = cmd_rewrite(st, read_payload(args))
        save_state(path, st)
    elif args.cmd == "status":
        cmd_status(st, args)
    elif args.cmd == "report":
        cmd_report(st, args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
