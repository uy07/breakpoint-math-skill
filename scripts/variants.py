# -*- coding: utf-8 -*-
"""断点 · 内置变式题库：按知识点生成三档变式题（基础 / 巩固 / 挑战）。

用法：
  python scripts/variants.py --list
  python scripts/variants.py --kp gao-equiv
  python scripts/variants.py --kp gao-equiv --level 2 --seed 42
  python scripts/variants.py --kp gao-equiv --count 2

输出 JSON：{"ok":true,"kpId":...,"variants":[{"lv":1,"level":"基础","q":"...","a":"...","c":"...","hints":["...","...","..."]}]}
注意：q 是题面（可展示给学生）；a/c/hints 是答案/完整解析/三级提示，判分或学生求助时才逐步揭示。
"""
import argparse
import json
import math
import random
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kp_graph as G


def die(msg, code=1):
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False))
    sys.exit(code)


def js_phi(z):
    t = 1.0 / (1.0 + 0.2316419 * abs(z))
    d = 0.3989423 * math.exp(-z * z / 2.0)
    p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274))))
    return 1.0 - p if z >= 0 else p


def js_fixed(x, n):
    n = int(n)
    d = Decimal(str(float(x))) if isinstance(x, float) else Decimal(x)
    return str(d.quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP))


def js_str(x):
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, float):
        if x.is_integer():
            return str(int(x))
        return repr(x)
    return str(x)


_NS = {
    "pow": pow,
    "min": min,
    "max": max,
    "abs": abs,
    "exp": math.exp,
    "sqrt": math.sqrt,
    "js_fixed": js_fixed,
    "js_phi": js_phi,
}


def _receiver_start(e, end):
    """从 `.toFixed` 的点号位置向左扫描，找到接收者表达式的起始下标。"""
    j = end - 1
    while j >= 0:
        c = e[j]
        if c in ")]":
            open_c = "(" if c == ")" else "["
            depth = 0
            while j >= 0:
                if e[j] == c:
                    depth += 1
                elif e[j] == open_c:
                    depth -= 1
                    if depth == 0:
                        break
                j -= 1
            j -= 1
            while j >= 0 and (e[j].isalnum() or e[j] in "_."):
                j -= 1
            if j >= 0 and e[j] not in ")]":
                break
        elif c.isalnum() or c in "_.":
            j -= 1
        else:
            break
    return j + 1


def _replace_tofixed(e):
    while True:
        idx = e.find(".toFixed(")
        if idx < 0:
            return e
        close = e.find(")", idx + len(".toFixed("))
        if close < 0:
            raise ValueError("bad toFixed: " + e)
        digits = e[idx + len(".toFixed("):close].strip()
        start = _receiver_start(e, idx)
        recv = e[start:idx]
        e = e[:start] + "js_fixed(%s, %s)" % (recv, digits) + e[close + 1:]


_TERNARY = re.compile(r"^(.*?)\?\s*('(?:[^'\\]|\\.)*')\s*:\s*('(?:[^'\\]|\\.)*')$")


def to_py_expr(js):
    """把变式题库模板里的 JS 表达式翻译成可安全 eval 的 Python 表达式。"""
    e = js.strip()
    m = _TERNARY.match(e)
    if m:
        cond, a, b = m.groups()
        return "((%s) if (%s) else (%s))" % (a, to_py_expr(cond), b)
    e = re.sub(r"\bMath\.pow\s*\(", "pow(", e)
    e = re.sub(r"\bMath\.min\s*\(", "min(", e)
    e = re.sub(r"\bMath\.max\s*\(", "max(", e)
    e = re.sub(r"\bMath\.abs\s*\(", "abs(", e)
    e = re.sub(r"\bMath\.exp\s*\(", "exp(", e)
    e = re.sub(r"\bMath\.sqrt\s*\(", "sqrt(", e)
    e = re.sub(r"\bPhi\s*\(", "js_phi(", e)
    e = re.sub(r"\bv\.([A-Za-z_]\w*)", r"v['\1']", e)
    e = _replace_tofixed(e)
    return e


def eval_expr(js, v, locals_map=None):
    env = dict(_NS)
    env["v"] = v
    if locals_map:
        env.update(locals_map)
    return eval(to_py_expr(js), {"__builtins__": {}}, env)


_INTERP = re.compile(r"\$\{([^{}]*)\}")


def render_template(tpl, v, locals_map=None):
    def repl(m):
        return js_str(eval_expr(m.group(1), v, locals_map))
    return _INTERP.sub(repl, tpl)


def pick_params(rng, p):
    return {k: rng.randint(int(r[0]), int(r[1])) for k, r in (p or {}).items()}


def render_variant(item, rng):
    v = pick_params(rng, item.get("p"))
    loc = {}
    for name, expr in (item.get("locals") or {}).items():
        loc[name] = eval_expr(expr, v, loc)
    return {
        "lv": item["lv"],
        "level": G.LEVEL_NAME.get(item["lv"], str(item["lv"])),
        "q": render_template(item["q"], v, loc),
        "a": render_template(item["a"], v, loc),
        "c": render_template(item["c"], v, loc),
        "hints": [render_template(h, v, loc) for h in item.get("h", [])],
        "vars": v,
    }


def list_table():
    lines = ["| kpId | 知识点 | 学科 | 大关卡 | 内置变式档位 | 通关需过 level |", "| --- | --- | --- | --- | --- | --- |"]
    for kp in G.KPS:
        no, ch = G.chapter_of(kp["id"])
        lvs = G.variant_levels(kp["id"])
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            kp["id"], kp["n"], G.subject_name(kp["s"]),
            ("第%02d大关 · %s" % (no, ch["n"])) if ch else "未分章",
            " / ".join(G.LEVEL_NAME.get(x, str(x)) for x in lvs) or "（无内置题，用 AI 出题，需过 1→3 档）",
            str(max(lvs)) if lvs else 3,
        ))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="断点内置变式题库：按知识点生成三档变式题")
    ap.add_argument("--list", action="store_true", help="列出 32 个知识点及其内置变式档位")
    ap.add_argument("--kp", help="知识点 id，例如 gao-equiv")
    ap.add_argument("--level", type=int, choices=[1, 2, 3], help="只出某一档（1 基础 / 2 巩固 / 3 挑战）；不传则出全部档位")
    ap.add_argument("--seed", type=int, help="随机种子（同一 seed 结果可复现）")
    ap.add_argument("--count", type=int, default=1, help="每个档位出几套（默认 1）")
    args = ap.parse_args(argv)

    if args.list:
        print(list_table())
        return 0
    if not args.kp:
        die("缺少 --kp <知识点id>；可先用 --list 查看 32 个知识点")
    kp = G.KP.get(args.kp)
    if not kp:
        die("未知知识点 id：%s；可选：%s" % (args.kp, ", ".join(k["id"] for k in G.KPS)))
    items = kp.get("v") or []
    if args.level:
        items = [it for it in items if it["lv"] == args.level]
    if not items:
        die("「%s」在该档位没有内置变式题；请改用 AI 出题（见 references/training-protocol.md）" % kp["n"])
    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 10 ** 6)
    rng = random.Random(seed)
    variants = []
    for _ in range(max(1, args.count)):
        for it in items:
            variants.append(render_variant(it, rng))
    out = {
        "ok": True,
        "kpId": kp["id"],
        "kpName": kp["n"],
        "subject": G.subject_name(kp["s"]),
        "chapter": G.chapter_title(kp["id"]),
        "seed": seed,
        "need": G.max_builtin_level(kp["id"]),
        "variants": variants,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
