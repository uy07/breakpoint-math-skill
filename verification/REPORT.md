# Verification Report — Built-in Variant Bank (JS → Python Parity)

**Result: 2,484 / 2,484 golden samples matched — 0 mismatches.**

| Field | Meaning | Samples | Matched |
| --- | --- | --- | --- |
| `q` | question text | 552 | 552 |
| `a` | final answer | 552 | 552 |
| `c` | full analysis | 552 | 552 |
| `h` | hint lines | 828 | 828 |
| **Total** | | **2,484** | **2,484** |

## What was verified

The original BreakPoint V11 web app (a single 253 KB HTML file) ships a built-in variant bank: **69 parameterized question templates across 32 knowledge points**. Each template has a random parameter range `p`, three parametrized fields — `q` (question), `a` (answer), `c` (analysis) — and a list of hint strings, implemented as JavaScript functions / template literals. In total **221 fields** are parameterized (e.g. `${v.a}/${v.b}` or `Math.pow(...)`, the normal CDF `Phi(...)`, `.toFixed(...)`).

This package re-implements the bank in pure Python (`scripts/variants.py` + `assets/kp-graph.json`) with no Node.js dependency at runtime. To prove the port is faithful, two checks were run:

1. **Template extraction round-trip** — the original JS was executed headlessly (Node runtime). Every function field was lowered to a string template plus optional local expressions; the rebuilt template was then compared against the original function output on random parameter draws: **2,484 checks, 0 failures**.
2. **Cross-language golden vectors** — every sample was recorded as a vector `{kp, lv, field, p, expect}` where `expect` is the exact string produced by the original JS engine:
   - 8 random parameter sets per template for `q` / `a` / `c` → 69 × 3 × 8 = **1,656**
   - 4 random parameter sets per hint line → 207 hints × 4 = **828**
   - Total: **2,484 vectors** stored in `vectors.json`.

   `crosscheck.py` feeds each vector through the shipped Python renderer (`scripts/variants.py` and `assets/kp-graph.json`) and compares the output with `expect` character-for-character (hint vectors pass if the expected string is among the rendered hints). **2,484 / 2,484 matched, 0 mismatches.**

## Reproduce

```bash
cd breakpoint-math-skill
python verification/crosscheck.py
```

Expected output:

```
vectors: 2484 (q=552 a=552 c=552 h=828)
matched: 2484 / 2484
mismatches: 0
```

Exit code `0` on success, `1` if any sample mismatches.

## Files

| File | Description |
| --- | --- |
| `vectors.json` | 2,484 golden vectors (`kp`, `lv`, `field`, `p`, `expect`) captured from the original JS engine |
| `crosscheck.py` | Python cross-checker: reads `vectors.json`, renders via `../scripts/variants.py`, compares with `expect` |

## Notes

- Parameter values `p` are drawn randomly (uniform over each template's declared range); a fresh extraction produces a new sample set with the same structure and the same 2,484 count. The parity property is deterministic because the Python renderer is a faithful port of the JS expression semantics (including `toFixed` round-half-up and the normal-CDF helper).
- Environment used for the recorded run: extraction with Node v24.22.1, cross-check with Python 3.14.5 (standard library only).
- The cross-check covers the built-in variant bank only. AI-generated variants, diagnosis and grading are performed at runtime by the host agent's model and are not part of this deterministic test.

---

**中文摘要**：内置变式题库的跨语言对拍验证——用原始网页版 JS 引擎对 69 个参数化变式模板（32 个知识点、221 个模板化字段）随机抽样生成 2484 条期望输出（q/a/c 各 552 条、提示 h 828 条），逐条与本包 Python 渲染器的输出比对，**2484 / 2484 完全一致，0 条不一致**。复现：`cd breakpoint-math-skill && python verification/crosscheck.py`。
