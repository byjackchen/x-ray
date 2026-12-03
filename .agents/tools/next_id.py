#!/usr/bin/env python3
"""Print the next free counted ID for a prefix. Read only.

Usage:
    python3 .agents/tools/next_id.py TODO       ->  TODO00000025

The prefix is case-insensitive and must be a counted prefix in .agents/config.json (ids.counted).
The next ID is the highest number ever used for the prefix, plus one, zero-padded to ids.digits.
It counts the prefix folder in this working tree (file names and id: headers), every local branch
(git for-each-ref refs/heads, then git ls-tree), and the folder in every other worktree of the
repository, so two sessions on two branches or worktrees don't hand out the same number. Git
errors are ignored. Numbers are never reused, so records are closed, never deleted: deleting the
newest file would hand its number out again (docs/ids.md).
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402


def git(root, *args):
    """Output lines of a git command run in root, or [] when git is missing or fails."""
    try:
        p = subprocess.run(['git'] + list(args), cwd=root, capture_output=True, text=True)
    except OSError:
        return []
    return p.stdout.splitlines() if p.returncode == 0 else []


def numbers_in_folder(base, pattern):
    """Numbers in the file names and id: headers of a folder on disk."""
    out = []
    if not os.path.isdir(base):
        return out
    for name in os.listdir(base):
        m = pattern.match(name)
        if m:
            out.append(int(m.group(1)))
        path = os.path.join(base, name)
        if name.lower().endswith('.md') and os.path.isfile(path):
            try:
                value = common.Page(path, common.read_text(path)).get('id')
            except OSError:
                continue
            m = pattern.match(str(value or ''))
            if m:
                out.append(int(m.group(1)))
    return out


def used_numbers(root, prefix, folder, digits):
    """Every number used for prefix in the working tree, the local branches and the other worktrees."""
    pattern = re.compile(r'^%s(\d{%d})(?!\d)' % (re.escape(prefix), digits))
    nums = numbers_in_folder(os.path.join(root, *folder.strip('/').split('/')), pattern)
    for ref in git(root, 'for-each-ref', '--format=%(refname)', 'refs/heads'):
        for path in git(root, 'ls-tree', '-r', '--name-only', ref, '--', folder):
            m = pattern.match(path.rsplit('/', 1)[-1])
            if m:
                nums.append(int(m.group(1)))
    top = git(root, 'rev-parse', '--show-toplevel')
    if top:
        sub = os.path.relpath(root, top[0])
        for line in git(root, 'worktree', 'list', '--porcelain'):
            if line.startswith('worktree '):
                other = line[len('worktree '):]
                if os.path.realpath(other) != os.path.realpath(top[0]):
                    base = os.path.normpath(os.path.join(other, sub, *folder.strip('/').split('/')))
                    nums += numbers_in_folder(base, pattern)
    return nums


def next_id(root, config, prefix):
    digits, counted, _ = common.id_settings(config)
    prefix = prefix.upper()
    if prefix not in counted:
        raise ValueError('%s is not a counted prefix: use one of %s (.agents/config.json ids.counted)'
                         % (prefix, ', '.join(sorted(counted)) or 'none'))
    number = max(used_numbers(root, prefix, common.norm_dir(counted[prefix]), digits) + [0]) + 1
    if number >= 10 ** digits:
        raise ValueError('every %d-digit number of %s is used' % (digits, prefix))
    return '%s%0*d' % (prefix, digits, number)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    repo = common.Repo()
    if len(argv) != 1 or argv[0].startswith('-'):
        print('usage: next_id.py PREFIX   (counted prefixes: %s)'
              % ', '.join(sorted(common.id_settings(repo.config)[1])), file=sys.stderr)
        return 2
    try:
        print(next_id(repo.root, repo.config, argv[0]))
    except ValueError as e:
        print('next_id.py: %s' % e, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
