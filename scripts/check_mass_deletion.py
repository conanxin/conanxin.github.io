#!/usr/bin/env python3
"""Fail CI when a change deletes published pages or many content files at once.

Background: on 2026-06-14 commit 013fbdb deleted 996 files under projects/ while
its message described publishing one page. This check compares two commits and
needs no per-project allowlist, so it can run on every PR and before every deploy.

  python3 scripts/check_mass_deletion.py --base <sha> [--head HEAD]

An intended removal passes when the PR title or commit message has [allow-delete]
(the workflow then sets ALLOW_DELETE=true).
"""
from __future__ import annotations
import argparse
from collections import Counter
import os
import re
import subprocess
import sys

CONTENT_DIRS = {'projects', 'posts', 'podcast', 'articles', 'research', 'assets'}
PAGE = re.compile(r'(?:projects|podcast)/[^/]+/index\.html|posts/[^/]+\.html|(?:index|about|404)\.html|projects/data\.json')
MAX_DELETED = 20
# The Artvee publish job replaces its image set on every refresh.
REGENERATED = ('projects/artvee-gallery-demo/', 'projects/artvee-gallery-digest/')


def problems(deleted: list[str], limit: int = MAX_DELETED) -> list[str]:
    found = ['已发布页面被删除：' + p for p in deleted if PAGE.fullmatch(p)]
    content = [p for p in deleted if p.split('/')[0] in CONTENT_DIRS and not p.startswith(REGENERATED)]
    if len(content) > limit:
        groups = Counter('/'.join(p.split('/')[:2]) for p in content)
        found.append(f'一次删除 {len(content)} 个内容文件，上限 {limit}：'
                     + '，'.join(f'{k} {n} 个' for k, n in groups.most_common(8)))
    return found


def deleted_files(base: str, head: str) -> list[str]:
    # Rename detection stays on, so moving a project is not counted as deleting it.
    out = subprocess.run(['git', 'diff', '--name-only', '-z', '-M', '-l0', '--diff-filter=D', base, head],
                         check=True, capture_output=True, text=True).stdout
    return [p for p in out.split('\0') if p]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', required=True)
    ap.add_argument('--head', default='HEAD')
    args = ap.parse_args()
    if not args.base.strip('0'):
        print('没有可比较的上一版本，跳过。')
        return 0
    found = problems(deleted_files(args.base, args.head))
    if not found:
        print('MASS_DELETION_CHECK=PASS')
        return 0
    print('\n'.join(found))
    if os.environ.get('ALLOW_DELETE') == 'true':
        print('标题含 [allow-delete]，按有意删除放行。')
        return 0
    print('若确实要删除，请在 PR 标题或提交标题中加入 [allow-delete]。')
    return 1


if __name__ == '__main__':
    sys.exit(main())
