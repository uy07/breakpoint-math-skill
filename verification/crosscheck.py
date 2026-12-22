# -*- coding: utf-8 -*-
"""断点 · 变式题库跨语言对拍：用原始 JS 引擎产出的 2484 条期望输出，验证本包的 Python 渲染器。

用法（在任意目录）：
  python verification/crosscheck.py

vectors.json 结构：[{"kp": kpId, "lv": 1|2|3, "field": "q"|"a"|"c"|"h", "p": {参数}, "expect": "原始 JS 引擎输出"}]
- q/a/c：用同一组参数 p 渲染模板，结果必须与 expect 完全一致（逐字符）。
- h：三级提示为纯文本模板，但同一变式有多个提示，按同一组 p 渲染全部提示后检查 expect 在其中。
全部一致退出码 0，否则 1。
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import variants as V  # noqa: E402
import kp_graph as G  # noqa: E402

VECTORS = HERE / "vectors.json"


def main():
    vectors = json.loads(VECTORS.read_text(encoding="utf-8"))
    counts = {"q": 0, "a": 0, "c": 0, "h": 0}
    mism = []
    for v in vectors:
        kp = G.KP.get(v["kp"])
        item = next((it for it in (kp["v"] if kp else []) if it["lv"] == v["lv"]), None)
        if item is None:
            mism.append((v, "<variant not found>"))
            continue
        loc = {}
        for name, expr in (item.get("locals") or {}).items():
            loc[name] = V.eval_expr(expr, v["p"], loc)
        if v["field"] == "h":
            outs = [V.render_template(h, v["p"], loc) for h in (item.get("h") or [])]
            ok = v["expect"] in outs
            got = outs if not ok else v["expect"]
        else:
            got = V.render_template(item[v["field"]], v["p"], loc)
            ok = got == v["expect"]
        counts[v["field"]] = counts.get(v["field"], 0) + 1
        if not ok:
            mism.append((v, got))
    print("vectors: %d (q=%d a=%d c=%d h=%d)" % (
        len(vectors), counts["q"], counts["a"], counts["c"], counts["h"]))
    print("matched: %d / %d" % (len(vectors) - len(mism), len(vectors)))
    print("mismatches: %d" % len(mism))
    for v, got in mism[:10]:
        print("  MISMATCH", json.dumps(v, ensure_ascii=False)[:200], "->", str(got)[:120])
    return 0 if not mism else 1


if __name__ == "__main__":
    sys.exit(main())
