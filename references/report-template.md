# 进度与报告：状态文件、`status` 与 `report`

> `scripts/progress.py` 把诊断、变式、重写全部落盘到一个状态文件（默认 `./breakpoint-progress.json`，可用 `--state <path>` 或环境变量 `BREAKPOINT_STATE` 改写）。本文件说明状态结构、报告八章、以及如何在对话里展示。

## 1. 命令速查

```bash
python scripts/progress.py status                      # Markdown 进度总览（可直接展示）
python scripts/progress.py status --json               # 机器可读摘要
python scripts/progress.py report                      # 打印 Markdown 学习诊断报告
python scripts/progress.py report --out 数学学习诊断报告.md   # 写入文件
python scripts/progress.py reset --yes                 # 清空进度（危险操作：先征得学生同意）
```

- 进度文件没有时 `status` / `report` 也能运行（显示空状态提示），不会报错。
- `reset` 必须带 `--yes`，否则返回错误；**必须先征得学生同意**才执行。

## 2. 状态文件结构（`breakpoint-progress.json`）

```json
{
  "version": 1, "created": 0, "updated": 0,
  "current": "gao-equiv",
  "kps": {
    "gao-equiv": {"st": "broken", "err": 2, "att": 3, "ok": 1, "last": 0, "lv": 1}
  },
  "cleared": {
    "gao-equiv": {"at": 0, "stars": 2, "err": 4, "ok": 6}
  },
  "sessions": [ {"id":0,"time":"YYYY-MM-DD HH:MM","drill":false,"engine":"llm",
    "problem":"…","think":"…","steps":[{"t":"…","v":"ok|broken|suspect","r":"…"}],
    "broken":0,"kpId":"gao-equiv","diagnosis":"…","bridge":"…","next":"…","raw":{},
    "rw":[{"n":1,"orig":"…","text":"…","fixed":true,"note":"…","t":0}],
    "vars":[{"kpId":"gao-equiv","lv":1,"q":"…","a":"…","hints":0,"atts":1,"verdict":"right","ans":"…","t":0,"time":"…"}],
    "notes":[]} ]
}
```

- `kps[id].st`：`none` 未检测 / `broken` 当前断点 / `weak` 有漏洞 / `fixed` 已修复 / `ok` 掌握良好。
- 关卡状态 `lv_state(id)`：`cleared` 已通关 / `current` 闯关中·未通关 / `broken` 有断点·未通关 / `weak` 薄弱·未通关 / `near` 已修复·待通关 / `none` 未开始。`current` = 最近一次诊断/作答的知识点。
- `sessions` 保留最近 12 次；没有诊断直接做变式题的会话标 `"drill": true`。
- 手动改状态文件不是常规操作；所有变更走 `diag` / `variant` / `rewrite` 子命令。

## 3. 状态流转

| 事件 | 命令 | 状态变化 |
| --- | --- | --- |
| 诊断到断点（`broken ≥ 0`） | `diag` | `st = broken`，`err += 1`，`current = kpId` |
| 诊断无断点（`broken = -1`） | `diag` | 状态不变，`current = kpId`（会话仍记录） |
| 变式答对/等价 | `variant` | `ok += 1`，`lv = max(lv, lv题)`；满足通关条件 → `cleared` + `st = fixed(有错题)/ok(零错)` |
| 变式答错 / 求提示 | `variant` | `err += 1`；若 `st ≠ broken` → `weak` |
| 重写验证通过 | `rewrite` | `ok += 1`；若 `st == broken` → `fixed` |

## 4. `status` 展示（Markdown，可直接贴给学生）

`progress.py status` 输出固定结构，内容随状态变化：

```
# 断点 · 学习进度

- 已通关：**1 / 32** 小关 ｜ 已检测：2 / 32 个知识点 ｜ 当前关卡：第01大关 · 极限与连续 · 等价无穷小替换（已通关）
- 当前断点/漏洞：极限概念与未定式（有漏洞，错 2 次） ｜ 已修复/掌握良好：等价无穷小替换

## 12 大关卡总览（表：# / 大关卡 / 学科 / 小关卡 / 已通关 / 状态）
## 尚未通关的关卡（当前弱项）    ← 按 闯关中→有断点→薄弱→待通关 排序，标注前置未通关
## 已通关关卡                    ← 评级 ★ 与时间
## 推荐下一关                    ← 3 个建议（直接后继优先）
```

大关状态：`已通关` / `闯关中`（当前所在） / `有待修复`（含未通关的 broken/weak） / `进行中` / `未开启`。

## 5. `report` 八章结构（与网页版导出报告一致）

| 章节 | 内容 | 数据来源 |
| --- | --- | --- |
| 一、概览 | 诊断会话数 / 已检测知识点 x/32 / 存在漏洞 / 已打通 / 变式训练记录数（通过数）/ 累计作答与出错 | 汇总 |
| 二、知识点漏洞总览 | 表：学科、知识点、状态、出错、做对、说明 | `kps`（按状态排序） |
| 三、知识点漏洞图（文本版） | 按学科分组：状态图标、出错/做对、`Lv` 与 `■/□` 掌握度格（网页版 SVG 图的命令行替代） | `kps` + `lv` |
| 四、断点证据链 | 逐会话（旧→新）：题目、定位知识点与断裂步、逐步判定（✓/✕/?）、重写验证、断裂原因/正确做法/引用、诊断/桥接/下一步、变式训练记录 | `sessions` |
| 五、错题链 | 按知识点聚合所有「有过差评记录」的变式题：掌握度进度条、每题判定/作答/正确答案、链路结论（已闭环/仍未闭环） | `sessions[].vars` |
| 六、上游溯源与学习路径 | 断点知识点的最可疑上游（层数、出错次数）；推荐学习路径（断点/前置 · 状态） | 溯源/路径公式 |
| 七、闯关关卡进度 | 当前关卡（评级/次数/掌握度）、12 大关总览表、尚未通关的关卡、已通关关卡 | `current`/`kps`/`cleared` |
| 八、结论与建议 | 优先补齐（弱项及前置提醒）、已打通（防遗忘）、学习方法 | 推导 |

- 报告头部含生成时间与数据来源说明；结尾署名 `*由「断点 · 数学学习诊断智能体」自动生成*`。
- 导出后告诉学生文件路径（`--out` 返回 JSON `{"ok":true,"out":"<绝对路径>","chars":N}`）。
- 在对话里做摘要时，从报告里挑：已通关数、**优先补齐**清单、**仍未闭环**的错题链、推荐学习路径前 3 条。

## 6. 报告里的判定符号

`✓` ok（成立）· `✕` broken（断点）· `?` suspect（存疑）· `✅` 正确/通过 · `🟰` 等价通过 · `❌` 错误 · `🏳️` 主动求提示 · `🤔` 未判定 · `🖐` 自评通过
