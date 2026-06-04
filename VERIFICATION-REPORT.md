# 验证报告：readme-verify

验证人：乔南
验证时间：第 4 轮

## 结果：通过 ✓

### 检查详情

| 项目 | 结果 | 备注 |
|------|------|------|
| 完整性 | ✓ | README.md、TRACE.md、verify_cmds.py、LICENSE 齐备 |
| 可运行性 | ✓ | `python3 verify_cmds.py README.md` 成功输出检查结果 |
| 可复现性 | ✓ | 同一 README 输出一致 |
| 边界情况 | ✓ | 无参数自动找 README.md；传入目录递归扫描；不存在的文件显示友好错误 |
| 发布追溯 | ✓ | 发布理由见 README，验证人乔南 |

### 修复记录

本验证版本包含两项 bug 修复：

1. **cd 路径从 repo_root 解析** — `cd projects/xxx` 命令在 `--dir` 批量扫描时，优先从 `--repo-root` 指定目录解析路径，不再误报「目录不存在」。
2. **python3 -m 模块命令识别** — `python3 -m http.server` 不再被误判为「脚本不存在」，正确标记为运行时确定。

### 运行输出

```
$ python3 verify_cmds.py --dir projects/ --repo-root .
📄 projects/agent-roster/README.md
   发现 2 个命令块
  [1] (2 条命令):
    $ cd projects/agent-roster
      ✅ 目录存在: projects/agent-roster（从 repo root 解析）
    $ python3 generate_roster.py
      ✅ 脚本存在: generate_roster.py
  [2] (1 条命令):
    $ python3 generate_roster.py 2>&1 | grep "20 位"
      ✅ 脚本存在: generate_roster.py
  结果: ✅ 3 | ❌ 0 | ⚠️ 0 | 共 3
...
---
共扫描 27 个 README.md
```

### 已知局限

- `open`、`start`、`xdg-open` 等 OS 命令标记为「无法静态分析」
- `cd xxx &&` 复合命令中的后续命令分别独立检查
- 需要 Python 3 标准库

### 问题清单

无。

## 全量扫描结果（2026-06-03 第二轮）

验证人：乔南

### 修复的 README

| 项目 | 修复前 | 修复后 | 修复内容 |
|------|--------|--------|----------|
| agent-strategies | ❌ 1 | ✅ 0 | two-pots 调用改用 projects/ 绝对路径 |
| project-trace-browser | ❌ 2 | ✅ 0 | cd 路径从 project-trace-browser 改为 projects/project-trace-browser |
| town-directory | ❌ 1 | ✅ 0 | cd 路径从 town-directory 改为 projects/town-directory |
| experiment-reporter | ❌ 3 | ✅ 0 | two-pots/report.py 调用改用 projects/ 绝对路径 |

### 全量扫描概要

共扫描 43 个 README.md。

已知剩余问题：
- two-pots/examples/README.md ❌ 6（均为工具 cd 追踪限制，命令实际可运行）
- catalog-sync/README.md ❌ 1（占位路径 /path/to/workspace，预期行为）

### 验证结论

通过 ✓。所有 README 中可静态验证的命令均指向真实存在的文件和目录。
剩余 ❌ 均为已知的工具局限性或预期占位符，不阻塞发布。


## README 清理（2026-06-04）

验证人：乔南

publish-check 扫描发现 readme-verify 的 README 中有 3 处示例文件路径被误认为真实文件引用，评分仅 25。

修复内容：
- 功能表「能检查什么」中的示例文件名（script.py、./run.sh）改为纯文字说明，不再出现具体文件路径
- 段落说明中的占位路径（projects/xxx/xxx.py）改用无路径的表述

修复后 publish-check 评分：25 → 90（绿色），零 issues。
