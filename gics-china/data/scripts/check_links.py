#!/usr/bin/env python3
"""gics-china 全库正式 Markdown 文档本地链接与表格列数一致性检查（纯标准库，零网络）。

说明：`data/raw/` 下的 `*_tables.md` 是供正文拼接的脚本中间片段（非独立成篇文档），本检查跳过该目录。
"""
import re
import sys
from pathlib import Path
from urllib.parse import unquote

G = Path(__file__).resolve().parents[2]
SKIP_DIRS = {'.git', '__pycache__', 'node_modules', 'raw'}

link_broken = []
table_bad = []
n_md = 0
n_links = 0
n_tables = [0]

link_re = re.compile(r'\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
pipe_re = re.compile(r'(?<!\\)\|')


def flush_block(blk, rel_p):
    if len(blk) < 2:
        return
    sep_ok = False
    for _, s in blk[:2]:
        body = re.sub(r'[|\s:\-]', '', s)
        if body == '' and '-' in s and '|' in s:
            sep_ok = True
            break
    if not sep_ok:
        return
    n_tables[0] += 1
    base = len(pipe_re.findall(blk[0][1]))
    for lineno, s in blk:
        pc = len(pipe_re.findall(s))
        if pc != base:
            table_bad.append(f'{rel_p}:{lineno} pipes={pc} expected={base} text={s[:60]}')


for p in sorted(G.rglob('*.md')):
    if any(part in SKIP_DIRS for part in p.parts):
        continue
    n_md += 1
    text = p.read_text(encoding='utf-8')
    in_fence = False
    clean_lines = []
    for ln in text.splitlines():
        if ln.strip().startswith('```'):
            in_fence = not in_fence
            clean_lines.append('')
            continue
        clean_lines.append('' if in_fence else ln)

    clean_text = '\n'.join(clean_lines)
    for m in link_re.finditer(clean_text):
        target = m.group(1).strip()
        if target.startswith(('http://', 'https://', 'mailto:', 'tel:', 'javascript:')):
            continue
        target_path = unquote(target.split('#')[0].split('?')[0]).strip('<>')
        if not target_path:
            continue
        n_links += 1
        if not (p.parent / target_path).resolve().exists():
            link_broken.append(f'{p.relative_to(G)} -> {target}')

    block = []
    for i, ln in enumerate(clean_lines, 1):
        st = ln.strip()
        if st.startswith('|') and st.endswith('|'):
            block.append((i, st))
        else:
            flush_block(block, p.relative_to(G))
            block = []
    flush_block(block, p.relative_to(G))

for item in link_broken:
    print('MD_LINK_BROKEN', item)
for item in table_bad:
    print('MD_TABLE_COL_BAD', item)

print(f'LINK_CHECK_SUMMARY md_files={n_md} local_links_checked={n_links} broken_links={len(link_broken)} tables_checked={n_tables[0]} bad_table_rows={len(table_bad)}')
sys.exit(1 if (link_broken or table_bad) else 0)
