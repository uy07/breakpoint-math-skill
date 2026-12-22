# BreakPoint Math

**An Agent Skill that finds the exact step where a math solution breaks.**

You paste a math problem and your own reasoning (typed steps or a photo of your handwriting). BreakPoint Math splits the reasoning into steps, marks each one `✓ ok` / `✕ broken` / `? suspect`, and pins down **one breakpoint**: which step is wrong, which mathematical basis is missing, and what to do next. Then it drills that single weak spot with three tiers of variants, makes you rewrite the original step to prove the fix, and tracks everything on a 32-node mastery map and a 12-chapter progress track.

Built for university students living on the edge of passing **Advanced Mathematics (Calculus), Linear Algebra, and Probability & Statistics** — and for tutors, TAs and course creators who want a structured diagnosis workflow instead of "it's wrong, try again".

> Originally built as **「断点」 (BreakPoint)**, a project for the Alibaba Tianchi × Qoder University Creativity Competition (StudyHack track).
> Live web demo: https://breakpoint-math-ikvnhqhnavy.qoder.zone · Web version source: https://github.com/uy07/BreakPoint-Math
> Agensi listing: https://www.agensi.io/skills/breakpoint-math-skill

---

## The problem it solves

- **Practice apps only say right or wrong.** They tell you the answer is wrong, not "step 2 applied a rule that doesn't hold here."
- **Error notebooks collect questions, not root causes.** The same kind of problem comes back next week because the broken step was never isolated.
- **"Ask an AI what's wrong with my work" gives vague feedback.** Without splitting the reasoning into steps and matching them against structured knowledge, the reply is just "mostly correct, be careful next time."

BreakPoint's core idea: **a breakpoint is not "I don't know this topic."** It is a single step that used a wrong basis — plausible enough that you still get an answer, wrong enough that you believe it.

Classic example: `lim(x→0) (tan x − sin x) / x³`. Substituting `tan x ~ x` and `sin x ~ x` gives `0`. The real answer is `1/2`. Every calculation looks fine — the breakpoint is *"equivalent infinitesimals may only replace multiply/divide factors, not add/subtract terms."*

## The closed loop

```
 1. Confirm problem       restate the question (text or photo)
 2. Collect reasoning     the student's own steps (typed or handwritten image)
 3. Diagnose              split into steps → mark ✓ ok / ✕ broken / ? suspect
                          → locate ONE breakpoint: knowledge point + step + why + bridge
 4. Variant training      3 tiers (Foundation → Consolidation → Challenge)
                          grading · 3-level hint ladder · step-back to prerequisites
                          → pass every tier = level cleared (★ rating)
 5. Rewrite verification  rewrite the broken step on the original problem;
                          re-diagnose the whole chain to prove it is fixed
 → Progress               32-node mastery map · 12-chapter map · wrong-answer chains
                          · upstream tracing · learning path · 8-chapter Markdown report
```

## Inside the package

| Component | Details |
| --- | --- |
| **Knowledge graph** | **32 knowledge points** — Calculus 17, Linear Algebra 8, Probability & Statistics 7 — organized into **12 chapters**, with prerequisite links, **57 mistake patterns** ("broken behaviour → correct basis") and **32 sets of "correct-signal" guard patterns** (one per knowledge point) that prevent a correct step from being flagged as broken |
| **Built-in variant bank** | **69 parameterized question templates** rendered by script: random-yet-clean numbers, computed answers, deterministic and reproducible with `--seed`. Ported from the original JavaScript engine and verified on **2,484 golden samples with 0 mismatches** — see `verification/` |
| **Diagnosis protocol** | step-splitting rules, verdict rules, ready-to-use diagnosis prompt, LaTeX conventions, diagnosis card template, rewrite-verification rules |
| **Training protocol** | three-tier variants, grading rubric (`right` / `equiv` / `wrong`), 3-level hint ladder (direction → key formula → solution skeleton), full analysis reveal, step-back training, mastery & ★ rules |
| **Progress engine** | JSON state machine: last 12 sessions, per-node status (`broken` / `weak` / `fixed` / `ok`), cleared levels with stars, rewrite records, prerequisite locking |
| **Reports** | 8-chapter Markdown learning report: overview, vulnerability overview, text mastery map, evidence chain, wrong-answer chain, upstream tracing & learning path, chapter progress, conclusions |

### File tree

```
breakpoint-math-skill/
├── SKILL.md                     # entry point: guardrails, workflow, command cheat sheet
├── README.md
├── LICENSE
├── scripts/
│   ├── variants.py              # built-in variant generator CLI
│   ├── progress.py              # state machine + status + report generator
│   └── kp_graph.py              # shared loader
├── references/
│   ├── knowledge-graph.md       # all 32 knowledge points: prerequisites, mistake rules, guard patterns
│   ├── diagnosis-protocol.md    # step splitting, verdict rules, prompts, card templates
│   ├── training-protocol.md     # variants, grading, hint ladder, pass rules
│   └── report-template.md       # state schema, report chapters, display symbols
├── assets/
│   └── kp-graph.json            # knowledge graph data read by the scripts
└── verification/
    ├── REPORT.md                # parity verification report (2,484 samples, 0 mismatches)
    ├── vectors.json             # 2,484 golden vectors captured from the original JS engine
    └── crosscheck.py            # one-command re-check: python verification/crosscheck.py
```

## Verification

The built-in variant bank is a faithful port of the original JavaScript engine, and the evidence ships with the package:

- **2,484 golden samples** captured from the original JS output across all 69 templates — question/answer/analysis: 552 each, hints: 828 — stored in `verification/vectors.json`.
- `verification/crosscheck.py` re-renders every sample with the shipped Python code and compares character-for-character.
- **Result: 2,484 / 2,484 matched, 0 mismatches.** Method and reproduction steps: `verification/REPORT.md`.

```bash
cd breakpoint-math-skill
python verification/crosscheck.py
# vectors: 2484 (q=552 a=552 c=552 h=828)
# matched: 2484 / 2484
# mismatches: 0
```

## Requirements

- **An agent that supports folder skills** — this package follows the standard `SKILL.md` structure (`SKILL.md` + `scripts/` + `references/` + `assets/` + `verification/`), so it can be installed into any agent that supports folder skills.
- **Python 3.9+** — the scripts use the standard library only. No `pip install`, no network calls, no API keys.
- Diagnosis, question generation and grading are done by the host agent's own model; everything executable works offline.

## Install

This package follows the standard `SKILL.md` structure and can be installed into any agent that supports folder skills. If you purchased it on [Agensi](https://www.agensi.io/skills/breakpoint-math-skill), follow the platform's installation instructions.

In general:

1. Unzip this archive.
2. Copy the `breakpoint-math-skill/` folder into your agent's skills directory — e.g. `~/.qoder-cn/skills/` (Windows: `%USERPROFILE%\.qoder-cn\skills\`) or `.qoder/skills/` inside a project; other agents use their own skills folder (check your agent's documentation).
3. Reload skills in your agent (or restart the session) if it requires it.
4. Invoke the skill by name (`/breakpoint-math-skill`), or just paste a problem with your reasoning — the skill triggers automatically when a request matches.

```
~/.qoder-cn/skills/
└── breakpoint-math-skill/
    ├── SKILL.md   README.md   LICENSE
    ├── scripts/   references/   assets/   verification/
```

## How to use it

Just talk to your agent:

- *"Here's a problem and my reasoning — where does my solution break?"* (paste the problem; type your steps or attach a photo)
- *"Give me some limit exercises to practice."*
- *"Show my progress."* / *"Export my learning diagnostic report."*
- *"Continue from last time."*

What happens next:

1. The agent restates the problem, splits your reasoning into steps and marks each one `✓` / `✕` / `?`.
2. It pins the breakpoint on **one step + one knowledge point**, with the missing mathematical basis, a prerequisite bridge and a next-step suggestion.
3. It serves three tiers of variants from the built-in bank (or generates targeted ones with its own model), grades your answers by **mathematical equivalence** (fractions vs decimals, factoring, different antiderivative constants, etc.), and reveals hints one level at a time — full analysis and reference answer only after hint level 3.
4. After you clear the level (★ rating shown), it prompts you to **rewrite the broken step on the original problem** and re-diagnoses the whole chain to confirm.
5. Everything is stored in `./breakpoint-progress.json` in your working directory; an 8-chapter Markdown report is generated on request.

### What a diagnosis looks like

```
Reasoning chain

1. ✕ tan x ~ x, sin x ~ x
     — equivalent infinitesimals used in an additive expression
       (leading terms cancel, order is lost)
2. ? numerator is 0, so the limit is 0
     — built on a broken step, conclusion cannot be trusted

Breakpoint : step 1 · "Equivalent Infinitesimal Replacement"
             (Calculus · Chapter 01 · Limits & Continuity)
Why        : equivalent replacement only applies to factors; for sums or
             differences, use Taylor expansion to sufficient order or
             factor out first.
Bridge     : prerequisites — Concept of limits & indeterminate forms → ...
Next       : 3 variants (Foundation → Consolidation → Challenge),
             then rewrite step 1 on the original problem.
```

### Scripts (for power users)

```bash
python scripts/variants.py --list                        # 32 knowledge points, built-in tiers, pass requirement
python scripts/variants.py --kp gao-equiv --seed 42      # generate variants (reproducible)
python scripts/variants.py --kp gao-equiv --level 2 --count 2

python scripts/progress.py status                        # progress overview (Markdown)
python scripts/progress.py report --out report.md        # export the 8-chapter report
python scripts/progress.py diag --json '{...}'           # record a diagnosis
python scripts/progress.py variant --json '{...}'        # record a graded attempt
python scripts/progress.py rewrite --json '{...}'        # record a rewrite verification
python scripts/progress.py reset --yes                   # wipe progress (asks for confirmation)

python verification/crosscheck.py                        # re-run the 2,484-sample parity check
```

## Design principles

- **Diagnose before drilling.** No variants until a breakpoint (step + knowledge point) is located.
- **Never mark a correct step as broken.** Every knowledge point ships with "correct-signal" patterns (e.g. mentions of Taylor expansion, factoring out, `o(x)`) that block false positives.
- **One breakpoint at a time.** At most one `broken` verdict per reasoning chain; downstream steps become `suspect`.
- **Don't leak the answer.** Built-in variants keep answers, full solutions and hints separate from the question text; hints arrive one level at a time.
- **LaTeX everywhere.** Formulas are written as inline `$...$` LaTeX; Unicode math symbols are banned in generated output.
- **Everything is recorded.** Each diagnosis, attempt and rewrite updates a JSON state file; clearing, stars and reports come from the engine, not from vibes.

## FAQ

**Does it need an API key?**
No. The Python scripts are offline and dependency-free; reasoning, question generation and grading are done by the agent you are already talking to.

**Which math subjects are covered?**
The Chinese university curriculum: Advanced Mathematics / Calculus (limits, derivatives, integrals, multivariate, series, ODEs), Linear Algebra, and Probability & Statistics — 32 knowledge points across 12 chapters.

**What language does it talk to students in?**
The skill's protocols, cards and report templates are written in Simplified Chinese (matching the syllabus and target students). The host agent can explain in other languages if asked.

**Can I add my own knowledge points?**
Yes — edit `assets/kp-graph.json`. The schema mirrors existing entries (id, name, prerequisites, keywords, mistake rules, guard patterns, variant templates). Scripts read it at runtime.

**Is this just prompt text?**
No. A large part of the behavior is deterministic code: the parameterized variant bank, the prerequisite graph, the mastery and star state machine, prerequisite locking, upstream scoring, learning-path ordering, session history and report generation. The LLM does what LLMs are good at: step-by-step diagnosis, targeted question writing, and equivalence grading.

**Symbols used in reports:** `✓` ok · `✕` broken · `?` suspect · `✅` correct · `🟰` equivalent (passed) · `❌` wrong · `🏳️` asked for a hint · `🤔` undetermined · `🖐` self-assessed pass.

## License

MIT — see [LICENSE](LICENSE).

---

## 中文摘要

**断点 · 数学学习诊断智能体（Agent Skill）**

面向高数、线性代数、概率论与数理统计的「断点诊断 + 闭环训练」技能：把你的解题思路拆成步骤并逐步判定，定位**断在哪一步、用错了什么依据**（一个知识点 + 一个步骤），再针对这一步出三档变式题（基础 → 巩固 → 挑战），配数学等价判分、三级提示和退阶训练；通关后回到原题重写那一步做二次诊断验证，最后在 32 个知识点 / 12 大关的闯关地图上看到自己补到了哪，并可一键导出八章学习诊断报告。

- **内置**：32 个知识点（高数 17 / 线代 8 / 概率 7）、57 条常见错误规则、32 组「正确迹象」防误判规则、69 个参数化内置变式题模板（脚本渲染、可复现）。
- **验证证据**：原始 JS 引擎产出的 2484 条样本输出与 Python 渲染器逐字符一致（q/a/c 各 552 条、提示 828 条，0 条不一致），见 `verification/REPORT.md`、`vectors.json`、`crosscheck.py`。
- **纯 Python 标准库脚本**：无第三方依赖、不联网、不需要 API Key；诊断 / 判分 / 出题由宿主 agent 的模型完成。
- **安装**：本包遵循标准 SKILL.md 结构，可安装到支持 folder skills 的 agent；在 Agensi（https://www.agensi.io/skills/breakpoint-math-skill ）上购买后按平台方式安装（一般流程：解压 → 把 `breakpoint-math-skill/` 复制到 agent 的 skills 目录 → 重载技能 → 调用 `/breakpoint-math-skill` 或直接粘贴题目和思路）。
- **来源**：阿里云天池 × Qoder 高校创造力大赛 StudyHack 赛道参赛作品「断点」V11 闯关版（网页演示：https://breakpoint-math-ikvnhqhnavy.qoder.zone ，仓库：https://github.com/uy07/BreakPoint-Math ）。

授权：MIT（见 [LICENSE](LICENSE)）。
