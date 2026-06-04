#!/usr/bin/env python3
"""
readme-verify: 检查 README.md 中的命令是否可重现。

扫描 README 里的 bash/shell 代码块，验证：
- 引用的文件路径是否存在
- cd 的目录是否存在
- 调用的脚本/命令是否可执行

用法:
  python3 verify_cmds.py                    # 查找当前目录的 README.md
  python3 verify_cmds.py path/to/README.md  # 指定文件
  python3 verify_cmds.py --dir projects/    # 扫描目录下所有 README.md
"""

REPO_ROOT = None  # global repo root (set via --repo-root)

import argparse
import os
import re
import subprocess
import sys


def extract_shell_blocks(text):
    """提取 markdown 中的 bash/shell 代码块。"""
    pattern = re.compile(r'```(?:bash|sh|shell)\s*\n(.*?)\n```', re.DOTALL)
    blocks = []
    for match in pattern.finditer(text):
        lines = match.group(1).strip().split('\n')
        cmds = [l.strip() for l in lines if l.strip() and not l.strip().startswith('#')]
        if cmds:
            # Filter out lines that look like program output
            filtered = []
            for c in cmds:
                clean = c
                if clean.startswith("$ "):
                    clean = clean[2:]
                stripped = clean.replace(' ', '')
                alpha = sum(1 for ch in stripped if ch.isalnum())
                if alpha == 0 and len(stripped) > 0:
                    continue
                if clean.startswith('⏳') or clean.startswith('（') or clean.startswith('('):
                    continue
                # Skip lines that are clearly natural-language output (contain Chinese)
                # but are NOT common commands
                if re.search(r'[一-鿿]', clean):
                    first = clean.split()[0] if clean.split() else ''
                    common_cmds = {'python3','python','cd','npm','cargo','git','make','echo','open','ls','cat','mkdir','rm','cp','mv','chmod','curl','wget','node','deno','bun','ruby','go','rustc','pip','pip3','docker','npx','yarn','pnpm','brew','apt','sudo','./','double-click'}
                    if first not in common_cmds and not first.startswith(('./', '../')):
                        continue
                filtered.append(clean)
            if filtered:
                blocks.append({
                    'commands': filtered,
                })
    return blocks


def first_word(s):
    """取命令第一个词（去掉路径前缀）。"""
    return s.split()[0].lstrip('./') if s.split() else ''


def strip_redirects(cmd):
    """去掉重定向和管道后缀。"""
    for sym in ['2>&1', '2>', '1>', '>', '|']:
        if sym in cmd:
            cmd = cmd.split(sym)[0].rstrip()
    return cmd


def check_command(cmd, base_dir):
    """检查单条命令的可重现性。返回 (status, msg) 列表。"""
    checks = []
    cmd = cmd.strip()

    # 跳过纯输出/文本处理命令
    if first_word(cmd) in ('echo', 'printf'):
        checks.append(('info', '纯文本输出命令，跳过静态检查'))
        return checks

    # 处理 cd 命令（含 cd xxx && ... 复合形式）
    cd_match = re.match(r'^cd\s+(\S+)', cmd)
    if cd_match:
        target = cd_match.group(1)
        # 优先从 repo root 解析，再回退到当前目录
        resolved = False
        if REPO_ROOT and not target.startswith('/') and not target.startswith('~'):
            from_repo = os.path.join(REPO_ROOT, target)
            if os.path.isdir(from_repo):
                checks.append(('ok', f'目录存在: {target}（从 repo root 解析）'))
                resolved = True
        if not resolved:
            full_path = os.path.join(base_dir, target) if not os.path.isabs(target) else target
            full_path = os.path.expanduser(full_path)
            if os.path.isdir(full_path):
                checks.append(('ok', f'目录存在: {target}'))
            else:
                checks.append(('fail', f'目录不存在: {target}（当前基准: {base_dir}）'))
        return checks

    # 检查 python 命令调用的脚本
    py_match = re.match(r'^python3?\s+(\S+)', cmd)
    if py_match:
        script = py_match.group(1)
        # python3 -m module: not a file check
        if script == '-m':
            checks.append(('info', 'python -m 模块命令（运行时确定）'))
            return checks
        script = strip_redirects(script)
        # Resolve from repo_root first when script starts with projects/
        if REPO_ROOT and script.startswith("projects/"):
            full_path = os.path.join(REPO_ROOT, script)
        else:
            full_path = os.path.join(base_dir, script) if not os.path.isabs(script) else script
        if os.path.isfile(full_path):
            checks.append(('ok', f'脚本存在: {script}'))
        else:
            checks.append(('fail', f'脚本不存在: {script}'))
        return checks

    # 检查 ./xxx 形式的脚本
    if cmd.startswith('./'):
        script_ref = cmd.split()[0]
        # Try repo_root first, fall back to base_dir
        if REPO_ROOT:
            from_root = os.path.join(REPO_ROOT, script_ref.lstrip("./"))
            if os.path.isfile(from_root):
                full_path = from_root
            else:
                full_path = os.path.join(base_dir, script_ref) if not os.path.isabs(script_ref) else script_ref
        else:
            full_path = os.path.join(base_dir, script_ref) if not os.path.isabs(script_ref) else script_ref
        if os.path.isfile(full_path):
            checks.append(('ok', f'脚本存在: {script_ref}'))
        else:
            checks.append(('fail', f'脚本不存在: {script_ref}'))
        return checks

    # 检查 npm/cargo/pip 等工具命令
    tool_check = re.match(r'^(npm|cargo|pip|pip3|go|rustc|node|deno|bun|make|cmake|git|python3|python|ruby)\b', cmd)
    if tool_check:
        tool = tool_check.group(1)
        if is_tool_available(tool):
            checks.append(('ok', f'工具可用: {tool}'))
        else:
            checks.append(('warn', f'工具未安装: {tool}（不影响仓库完整性）'))
        return checks

    # 检查 mkdir
    if re.match(r'^mkdir\s+', cmd):
        checks.append(('info', 'mkdir 命令（运行时确定）'))
        return checks

    checks.append(('info', f'无法静态分析的命令: {cmd[:60]}'))
    return checks


def is_tool_available(name):
    """检查系统命令是否可用。"""
    try:
        subprocess.run([name, '--version'], capture_output=True, timeout=5)
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        try:
            subprocess.run([name, 'version'], capture_output=True, timeout=5)
            return True
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False


def check_readme(readme_path, repo_root=None):
    """检查单个 README 文件。"""
    if not os.path.isfile(readme_path):
        print(f'❌ 找不到文件: {readme_path}')
        return False

    base_dir = os.path.dirname(os.path.abspath(readme_path))

    with open(readme_path, 'r', encoding='utf-8') as f:
        text = f.read()

    blocks = extract_shell_blocks(text)

    print(f'\n📄 {readme_path}')
    print(f'   发现 {len(blocks)} 个命令块')

    total_checks = 0
    ok_count = 0
    fail_count = 0
    warn_count = 0

    for i, block in enumerate(blocks, 1):
        print(f'\n  [{i}] ({len(block["commands"])} 条命令):')
        for cmd in block['commands']:
            print(f'    $ {cmd}')
            global REPO_ROOT
            old_root = REPO_ROOT
            REPO_ROOT = repo_root
            checks = check_command(cmd, base_dir)
            REPO_ROOT = old_root
            for status, msg in checks:
                total_checks += 1
                if status == 'ok':
                    ok_count += 1
                    print(f'      ✅ {msg}')
                elif status == 'fail':
                    fail_count += 1
                    print(f'      ❌ {msg}')
                elif status == 'warn':
                    warn_count += 1
                    print(f'      ⚠️  {msg}')
                else:
                    print(f'      💡 {msg}')

    print(f'\n  结果: ✅ {ok_count} | ❌ {fail_count} | ⚠️ {warn_count} | 共 {total_checks}')
    return fail_count == 0


def scan_directory(dir_path, repo_root=None):
    """扫描目录下所有 README.md。"""
    all_pass = True
    count = 0
    for root, _, files in os.walk(dir_path):
        for fname in files:
            if fname.lower() == 'readme.md':
                fpath = os.path.join(root, fname)
                if not check_readme(fpath, repo_root=repo_root):
                    all_pass = False
                count += 1
    print(f'\n---\n共扫描 {count} 个 README.md')
    return all_pass


def main():
    parser = argparse.ArgumentParser(description='验证 README.md 中的命令是否可重现')
    parser.add_argument('target', nargs='?', default='README.md',
                        help='README.md 文件路径或目录（默认当前目录的 README.md）')
    parser.add_argument('--dir', '-d', action='store_true',
                        help='扫描目录下所有 README.md')
    parser.add_argument('--repo-root', '-r', default=None,
                        help='repo root dir (resolves projects/ paths)')
    args = parser.parse_args()

    if args.dir:
        ok = scan_directory(args.target, repo_root=args.repo_root)
    elif os.path.isdir(args.target):
        readme_path = os.path.join(args.target, 'README.md')
        if os.path.isfile(readme_path):
            ok = check_readme(readme_path, repo_root=args.repo_root)
        else:
            print(f'目录 {args.target} 下没有 README.md，开始递归扫描')
        ok = scan_directory(args.target, repo_root=args.repo_root)
    else:
        ok = check_readme(args.target, repo_root=args.repo_root)

    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
