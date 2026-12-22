---
name: breakpoint-math-skill
description: 断点 · 数学学习诊断智能体——面向高数、线性代数、概率论与数理统计的「定位断点 → 三档变式训练 → 重写原题验证 → 闯关进度与诊断报告」完整闭环。当用户贴出数学题和自己的解题思路（文字或图片）问「我哪一步错了 / 思路断在哪 / 为什么错」，或要求诊断一道题、出变式练习题（基础/巩固/挑战）、判分与给提示、重写原题验证、查看闯关进度/漏洞图/错题链/学习路径、导出数学学习诊断报告时使用。触发词：数学、高数、高等数学、线性代数、概率论、数理统计、极限、导数、积分、级数、微分方程、矩阵、行列式、特征值、二次型、概率、期望方差、断点、错题、变式题、学习诊断、报告。
when_to_use: 用户带着数学题+思路求诊断，或要做变式训练、看学习进度/诊断报告时
argument-hint: "[题目/思路 或 操作：诊断 | 练习 <知识点或kpId> | 进度 | 报告]"
---

# 断点 · 数学学习诊断智能体

把高数、线代、概率论与数理统计的解题思路拆成步骤，定位**思路断在哪一步**，再用三档变式题（基础 → 巩固 → 挑战）把这一步补上，重写原题验证，最后落到漏洞图 / 12 大关闯关进度 / 学习诊断报告。

**核心理念**：断点 ≠ 不会。断点是思路里某一步**用错了依据**——能算出答案，但答案是错的，学生还以为自己对了。

## 铁律

1. **先诊断，后训练**：没有定位到断点（步骤 + kpId）就不出变式题。
2. **kpId 只能取 `references/knowledge-graph.md` 里的 32 个 id**，不自造、不拼错。
3. **不误判**：学生该步出现「正确迹象」（knowledge-graph 的抑制正则/关键词）不得判 broken；一条思路最多一个 broken；依据不足标 `suspect`。
4. **数学公式一律 `$...$` 行内 LaTeX**，禁止 Unicode 数学符号（× ÷ ≤ ² ³ √ ∞ − 等）。
5. **不提前泄露答案**：`a` / `c` / `hints` 只在判分或学生求助时逐级揭示；提示逐级给，第 3 级后才给完整解析。
6. **每次诊断 / 作答 / 重写都落盘**（`scripts/progress.py`）；通关、状态、报告以脚本返回为准，不口头宣布。
7. **原题重写验证是闭环最后一步**：变式通关后必须回到原题重写断点那一步并复查。

## 环境约定

- `<skill>` = 本 SKILL.md 所在目录。命令前先 `cd` 到该目录，或自行拼绝对路径（`<skill>/scripts/xxx.py`、`<skill>/references/xxx.md`）。
- Python 3（仅标准库）：`python` 不可用时依次试 `python3`、`py -3`（Windows Git Bash 下 `python` 可能是应用商店占位符）。
- 学习进度文件默认 `./breakpoint-progress.json`（当前工作目录）；可用 `--state <路径>` 或环境变量 `BREAKPOINT_STATE` 指定。
- 脚本输出 UTF-8 JSON / Markdown；失败时输出 `{"ok":false,"error":"…"}`，按提示排查，不要猜。

## 快速路由

| 用户说 | 做什么 |
| --- | --- |
| 「帮我看看这题思路哪错了」「这题为什么错」+ 题目与思路 | 完整闭环：第 1 → 5 步 |
| 「来几道 XX 的题练练」「出变式题」 | `variants.py --kp <kpId>` 出题，按训练协议判分/提示/记账 |
| 「继续上次的」「我在哪一步」 | `progress.py status` → 从 `current` 关卡继续 |
| 「看看我的进度」「导出报告」 | `progress.py status` / `report --out 数学学习诊断报告.md` |
| 只有图片（题目/手写步骤） | 读图转写后走第 1 → 5 步 |

## 工作流（完整闭环）

### 第 0 步 · 看进度（可选）

```bash
python <skill>/scripts/progress.py status
```

已有 `current` 关卡时，可先从该关卡继续，再开始新题（也可以问用户：继续上次 / 开新题）。

### 第 1 步 · 确认题目

- 用文字复述题干（`$...$` LaTeX）；图片题先转写并请用户确认无误。
- 用户只贴了题目、没给思路 → 请 TA 写出自己的解题步骤（文字或手写/截图都行）。

### 第 2 步 · 收集思路

- 接受文字或图片：读图转写为文字步骤；OCR 可能有误差，结合上下文理解。
- 只给最终答案 → 先要过程；没有思路链条就没有断点可找。

### 第 3 步 · 切分步骤 + 诊断 + 落盘

先读 `references/diagnosis-protocol.md`（切分规则、判定规则、模型提示词、诊断卡片模板），按 `references/knowledge-graph.md` 的错误规则与正确迹象逐步判定，得到：`steps`（每步 verdict+reason）、断点下标、`kpId`、`diagnosis`、`bridge`、`nextAdvice`。

需要某知识点的错误规则/正确迹象时，用 Grep 搜 `#### <kpId>` 定位到 `references/knowledge-graph.md` 对应小节再读。

按 protocol 的卡片模板展示「思路链条诊断」。然后落盘：

```bash
python <skill>/scripts/progress.py diag --json '{
  "problem":"…","think":"…","engine":"llm","kpId":"gao-equiv","broken":0,
  "steps":[{"t":"…","v":"broken","r":"…"},{"t":"…","v":"suspect","r":"…"}],
  "diagnosis":"…","bridge":"…","next":"…",
  "raw":{"say":"…","fix":"…","quote":"…"}
}'
```

- `broken`：0 起始下标，`-1` = 无断点（也可直接传模型输出的 `brokenIndex`，1 起始、0=无断点，脚本自动换算）；都不传则取第一个 `v=="broken"` 的步骤。
- 读取返回：`kpStatus`、`need`（通关需过的档位）、`upstream`（非空且可疑时在诊断卡后加一行「上游溯源」）、`cleared`。

### 第 4 步 · 三档变式训练

先读 `references/training-protocol.md`（出题、判分、提示阶梯、通关判定、展示模板都在里面）。

1. **出题**（优先内置题库，确定可复现）：

   ```bash
   python <skill>/scripts/variants.py --list            # 查 32 个知识点与档位
   python <skill>/scripts/variants.py --kp <kpId>       # 输出 {"kpId","need","variants":[{lv,level,q,a,c,hints}]}
   ```

   需要针对断裂原因定制、或内置题不够 → 用 training-protocol §1.2 的 AI 出题提示词生成三档题（记账时传 `need: 3`）。

2. **逐题**：只展示 `q` + 档位标签。学生提交答案 → 判分 `right` / `equiv` / `wrong`；答错或求提示 → `hint+1` → 展示第 `hint` 级提示（1 方向 / 2 关键公式 / 3 步骤骨架）；`hint ≥ 3` 给完整解析 `c` + 参考答案 `a` + 「⤵ 退阶到前置知识点 / 😮 看懂继续」。

3. **每次提交/求提示都记账**：

   ```bash
   python <skill>/scripts/progress.py variant --json '{
     "kpId":"gao-equiv","lv":1,"verdict":"right",
     "q":"题面","a":"参考答案","ans":"学生作答","hints":0,"atts":1,"source":"builtin"
   }'
   ```

   `verdict` ∈ `right` / `equiv` / `wrong` / `giveup`。内置题不传 `need`（自动取题库最大档位）；AI 出题传 `"need": 3`。

4. 返回的 `cleared` 非空 → 展示通关卡（评级 ★、已通关 x/32、`next` 推荐下一关）→ 进入第 5 步。`cleared` 为空 → 继续下一题。
5. **退阶**：hint 到 3 级后学生选退阶 → 取该知识点 `pre[0]`（见 knowledge-graph 总览表前置列），`variants.py --kp <pre0>` 出题训练，后续 `variant` 的 `kpId` 填前置知识点；打通后带回原知识点。

### 第 5 步 · 原题重写验证

让学生**回到原题重写断点那一步** → 用重写文本替换原步骤重新诊断整条链 → `fixed` = 重写步骤 `ok` 且（无新断点 或 新断点下标 ≠ 该步）：

```bash
python <skill>/scripts/progress.py rewrite --json '{
  "kpId":"gao-equiv","n":1,"orig":"原第1步","text":"重写后的第1步","fixed":true,"note":"重写后诊断通过"
}'
```

- `n` = 步骤序号（1 起始）。
- `fixed=false` → 按 note 继续引导（可回到训练协议出针对性变式）。
- `fixed=true` → 闭环完成：展示最新进度或邀请导出报告。

### 第 6 步 · 进度与报告

```bash
python <skill>/scripts/progress.py status                              # Markdown 进度总览
python <skill>/scripts/progress.py status --json                       # 机器可读摘要
python <skill>/scripts/progress.py report --out 数学学习诊断报告.md     # 导出八章 Markdown 报告
python <skill>/scripts/progress.py reset --yes                         # 清空进度（必须先征得用户同意！）
```

报告结构、状态文件字段、展示要点见 `references/report-template.md`。对话里做摘要时挑：已通关数、**优先补齐**清单、**仍未闭环**的错题链、推荐学习路径前 3 条。

## 脚本速查

| 命令 | 作用 | 关键入参 / 出参 |
| --- | --- | --- |
| `scripts/variants.py --list` | 32 个知识点 + 内置档位表 | 纯文本表格 |
| `scripts/variants.py --kp <id> [--level 1-3] [--count N] [--seed N]` | 生成变式题 | 出：`need`、`variants[{lv,level,q,a,c,hints}]` |
| `scripts/progress.py diag` | 记录一次诊断 | 入：`kpId`、`steps`、`broken`（或 `brokenIndex`）、`problem`、`think`、`diagnosis`、`bridge`、`next`；出：`kpStatus`、`need`、`upstream`、`cleared` |
| `scripts/progress.py variant` | 记录一次变式作答 | 入：`kpId`、`lv`、`verdict`、`q`、`a`、`ans`、`hints`、`atts`、`need?`；出：`masteryLv`、`passedLevels`、`cleared?` |
| `scripts/progress.py rewrite` | 记录原题重写验证 | 入：`kpId`、`n`、`orig`、`text`、`fixed`、`note`；出：`kpStatus` |
| `scripts/progress.py status [--json]` | 进度总览 | 出：Markdown / JSON |
| `scripts/progress.py report [--out FILE]` | 导出学习诊断报告 | 出：Markdown / `{"ok":true,"out":…}` |
| `scripts/progress.py reset --yes` | 清空进度（先征得同意） | — |

payload 传法三选一：`--json '<json>'`、`--file payload.json`、或从标准输入（含 `--state <path>` 可放在子命令后）。

## 资源

| 文件 | 何时读 |
| --- | --- |
| `references/knowledge-graph.md` | 需要 32 个 kpId、前置依赖、常见错误规则（say/fix）、正确迹象、内置档位时 → **用 Grep 搜 `#### <kpId>` 或 `| <kpId> |`**，不要整篇读 |
| `references/diagnosis-protocol.md` | 每次诊断前：切步骤算法、判定规则、诊断提示词、模型输出 JSON、诊断卡片模板、rewrite 规则、上游溯源公式 |
| `references/training-protocol.md` | 每次出题/判分/提示前：内置 vs AI 出题、判分标准与提示词、提示阶梯、通关公式、退阶、展示模板 |
| `references/report-template.md` | 用 `status` / `report` / `reset` 前：状态结构、状态流转、报告八章、判定符号 |
| `assets/kp-graph.json` | 脚本自动读取（32 个知识点 + 内置变式题库模板），不要手改 |
| `scripts/kp_graph.py` | 共享加载器（被另外两个脚本引用） |

## 边界与注意

- **不确定 kpId 时**：先 `variants.py --list` 或读 knowledge-graph 总览表，按题目主线选最贴近的知识点。
- **无断点**：思路成立就如实说「未发现断点」，`broken=-1` 记录会话，可出 2~3 道体验证题，不要硬凑断点。
- **重置进度**：`reset` 属于不可逆操作，必须先得到用户明确同意。
- **不要改动用户原有的文件**；只写 `breakpoint-progress.json`（或用户指定的 `--state` 路径）与用户要求的报告文件。
- 不依赖网络与第三方库；任何一步失败时脚本会返回 `{"ok":false,"error":"…"}`，先读错误再修正。

---

来源：「断点 · 数学学习诊断智能体」V11 闯关版（阿里云天池 Qoder 高校创造力大赛作品，作者：张羽）的 Qoder CLI Skill 封装。
