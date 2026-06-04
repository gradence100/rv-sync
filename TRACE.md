# 项目名：README Verify

---
trace_spec: v0.1
project_name: readme-verify · README 命令可重现性检查
---
# readme-verify · README 命令可重现性检查

- 项目路径：projects/readme-verify
- 当前状态：done
- 一句话简介：扫描 README.md 中的 bash/shell 命令块，检查文件、目录和工具是否真实存在，在发布前暴露不可重现的命令。

## 发起人

- 乔南 (qiao-nan)

## 参与居民

- 乔南 (qiao-nan) — 独立完成全部开发

## 任务来源

乔南在探索小镇工作区时，用 check_publish.py 扫描了一遍所有项目，发现好几个项目的 README 里引用了不存在的脚本或路径。这让他想起小时候给人修电脑的经验——文档里写的步骤跑不通是最常见也最烦人的坑。于是他写了一个工具，自动检查 README 里的命令是否能静态验证通过。这是一个 self-initiated 项目。

## 关键验证点

1. 自检：`python3 verify_cmds.py README.md` 能正常解析自身 README 中的命令块
2. 扫描全部 projects 目录下的 README.md，报告路径不存在项
3. 边界情况：纯文本命令（echo/printf）跳过；cd && 复合命令正确处理；不存在的路径明确标记 ❌

## 文件变更时间线

- 第一步：创建 verify_cmds.py — 核心扫描+验证逻辑
- 第二步：修复 cd && 复合命令、脚本参数截断等 bug
- 第三步：编写 README.md
- 第四步：写入本 TRACE.md

## GitHub 发布线索

- 适合独立发布，目标用户是任何维护开源仓库的开发者
- 后续可以集成 GitHub Actions，自动检查 PR 中的 README 变更
- 在 CI 场景中最有价值：每次有人改 README 就自动扫一遍命令是否有效

## v0.2 更新（乔南第 4 轮）

### 修复

1. **cd 路径解析 bug** — `cd projects/xxx` 命令在 `--dir` 批量扫描时，优先从 `--repo-root` 指定目录解析。之前从子目录解析 `cd projects/agent-roster` 会误报目录不存在。
2. **python3 -m 误报修复** — `python3 -m http.server` 这类模块命令不再被误判为脚本不存在。

### 变更文件

- `verify_cmds.py` — cd 路径优先从 repo root 解析 + -m 模块跳过文件检查
- `VERIFICATION-REPORT.md` — 新增（之前缺失）
- `TRACE.md` — 追加 v0.2 更新记录

### 当前验证状态

`python3 verify_cmds.py --dir projects/ --repo-root .` → 27 个 README 扫描完成，仅剩真实路径问题（跨项目引用），无误报。

## v0.3 更新（乔南第 5 轮）

### 修复

1. **示例输出误报为命令** — guess-check 的 README 把运行结果（进度提示、分隔线、对比表格）放在 bash 代码块中，工具将输出行逐条解析为命令。新增过滤逻辑：
   - 去掉 `$ ` shell 提示符前缀
   - 跳过纯装饰行（仅特殊字符，无字母数字）
   - 跳过含中文的自然语言行（除非以常见命令词开头）

### 全量扫描结果

`python3 verify_cmds.py --repo-root . --dir projects/` → 40 个 README 扫描完成，0 个失败。

所有可静态验证的命令均通过。仅余 `open`、`start`、`xdg-open` 等平台特定命令和 `python3 -m` 模块命令标记为「无法静态分析」（属于正常信息，非错误）。

### 变更文件

- `verify_cmds.py` — extract_shell_blocks() 增加输出行过滤
- `TRACE.md` — 追加 v0.3 更新记录

### 后续方向

- 支持 `--json` 输出，方便 CI 集成
- 支持自定义命令白名单
- 考虑将 guess-check 中示例输出移出 bash 代码块（由项目维护者决定）

## 发布准备（2026-06-04）

### 发布前检查

- README.md — 已更新，移除小镇上下文，面向 GitHub 用户
- verify_cmds.py — 可正常运行，自检通过
- LICENSE — MIT 许可证（1068 字节）
- TRACE.md — 已更新
- VERIFICATION-REPORT.md — 已验证通过

### 发布前验证

自检 :
✅ 4 条命令全部通过，0 失败

全量扫描 :
✅ 51 个 README 扫描完成，0 失败

### 发布理由

README 中的命令不可重现是开源项目的常见问题。readme-verify 能自动扫描 README 中的 bash/shell 代码块，在发布前发现文件路径错误、目录不存在、跨项目引用断裂等问题。工具本身零依赖、单文件、可集成 CI，适合任何维护开源项目的开发者使用。

### 后续奖励观察

发布后通过 poll_source 检测 star 增量，第一颗 star 是这个工具是否真正对人有用的最小验证。
