#!/usr/bin/env python3
"""List every source a session should read before it changes a product repo. Read only.

The Developer's immersion step (.agents/skills/xray-developer/SKILL.md, "1. Immerse") needs this:
a session started in this repo does not load the product repo's own guides, skills or memory.

Usage:
    python3 .agents/tools/repo_brief.py <repo folder> [--touch <subfolder> ...] [--top <folder>]

    --touch  folders inside the repo the work will change; their nested guides are marked
    --top    the highest parent folder to look in (default: the folder just below your home
             folder that holds the repo, for example ~/code)

Prints, in reading order:
    1. git: branch, uncommitted changes, remotes, worktrees
    2. the repo's guides: AGENTS.md, CLAUDE.md (and whether CLAUDE.md is a separate file)
    3. the guides of every parent folder up to --top
    4. nested guides inside the repo (marked when under a --touch folder)
    5. the local documents those guides link to
    6. skills: the repo's and every parent folder's .claude/skills and .agents/skills,
       git-ignored ones included, with each skill's description
    7. the repo's Claude memory folder and its files
    8. entry points: Makefile, package.json scripts, pyproject.toml, justfile, scripts/
    9. when the repo has no guide of its own: other guides and skills under --top that name it
Each section says "none found in <where>" when it finds nothing. Paths are printed with ~.
Standard library only.
"""
import argparse
import json
import os
import re
import subprocess
import sys

GUIDE_NAMES = ('AGENTS.md', 'CLAUDE.md', 'CLAUDE.local.md')
SKILL_DIRS = ('.claude/skills', '.agents/skills')
SKIP_DIRS = {'.git', 'node_modules', '.venv', 'venv', 'env', '__pycache__', 'dist', 'build',
             '.next', '.nuxt', 'target', 'vendor', '.tox', '.mypy_cache', '.pytest_cache',
             'coverage', '.idea', '.vscode'}
MAX_DEPTH = 6
LINK_RE = re.compile(r'\[[^\]]*\]\(([^)\s#]+)(?:#[^)]*)?\)')
DESCRIPTION_RE = re.compile(r'^description:\s*(.*)$', re.M)


def tilde(path):
    home = os.path.expanduser('~')
    path = os.path.abspath(path)
    if path == home:
        return '~'
    if path.startswith(home + os.sep):
        return '~' + path[len(home):]
    return path


def git(repo, *args):
    try:
        out = subprocess.run(('git', '-C', repo) + args, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, universal_newlines=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout if out.returncode == 0 else None


def default_top(repo):
    """The folder just below home that holds the repo; the repo's parent when it is not under home."""
    home = os.path.expanduser('~')
    rel = os.path.relpath(repo, home)
    if rel.startswith('..') or rel == '.':
        return os.path.dirname(repo)
    first = rel.split(os.sep)[0]
    return os.path.join(home, first)


def guides_in(folder):
    found = []
    for name in GUIDE_NAMES:
        path = os.path.join(folder, name)
        if os.path.isfile(path):
            found.append(path)
    return found


def describe_guide(path):
    if os.path.islink(path):
        return '%s -> %s (a link)' % (tilde(path), os.readlink(path))
    return tilde(path)


def parents(repo, top):
    """Parent folders of the repo, nearest first, up to and including top."""
    result, folder = [], os.path.dirname(repo)
    top = os.path.abspath(top)
    while True:
        result.append(folder)
        if folder == top or os.path.dirname(folder) == folder:
            break
        if not (folder + os.sep).startswith(top + os.sep):
            break
        folder = os.path.dirname(folder)
    return result


def walk(root, max_depth=MAX_DEPTH):
    root_depth = root.rstrip(os.sep).count(os.sep)
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        if folder.count(os.sep) - root_depth >= max_depth:
            dirs[:] = []
        yield folder, dirs, sorted(files)


def nested_guides(repo):
    found = []
    for folder, _dirs, files in walk(repo):
        if folder == repo:
            continue
        for name in GUIDE_NAMES:
            if name in files:
                found.append(os.path.join(folder, name))
    return found


def linked_docs(guides, repo):
    docs = []
    for guide in guides:
        try:
            text = open(guide, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        for target in LINK_RE.findall(text):
            if '://' in target or target.startswith('mailto:'):
                continue
            path = os.path.normpath(os.path.join(os.path.dirname(guide), target))
            if os.path.exists(path) and path not in docs and path not in guides:
                docs.append(path)
    return docs


def skill_description(path):
    try:
        text = open(path, encoding='utf-8', errors='replace').read(4000)
    except OSError:
        return ''
    m = DESCRIPTION_RE.search(text)
    if not m:
        return ''
    desc = m.group(1).strip().strip('"').strip("'")
    return desc if len(desc) <= 160 else desc[:157] + '...'


def skills_in(folder):
    found = []
    for sub in SKILL_DIRS:
        base = os.path.join(folder, sub)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            skill = os.path.join(base, name, 'SKILL.md')
            if os.path.isfile(skill):
                found.append(skill)
    return found


def ignored(repo, path):
    out = git(repo, 'check-ignore', '-q', path)
    return out is not None


def memory_folders(repo):
    """Claude Code keeps a project's memory under ~/.claude/projects/<the path, mangled>/memory/."""
    projects = os.path.join(os.path.expanduser('~'), '.claude', 'projects')
    names = [repo.replace(os.sep, '-'), re.sub(r'[^A-Za-z0-9]', '-', repo)]
    seen, result = set(), []
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        result.append(os.path.join(projects, name, 'memory'))
    return result


def entry_points(repo):
    found = []
    for name in ('Makefile', 'justfile', 'pyproject.toml', 'Taskfile.yml'):
        if os.path.isfile(os.path.join(repo, name)):
            found.append(name)
    package = os.path.join(repo, 'package.json')
    if os.path.isfile(package):
        try:
            scripts = sorted(json.load(open(package, encoding='utf-8')).get('scripts', {}))
        except (OSError, ValueError, AttributeError):
            scripts = []
        found.append('package.json' + (' (scripts: %s)' % ', '.join(scripts) if scripts else ''))
    scripts_dir = os.path.join(repo, 'scripts')
    if os.path.isdir(scripts_dir):
        names = sorted(n for n in os.listdir(scripts_dir) if not n.startswith('.'))
        found.append('scripts/ (%s)' % ', '.join(names[:15]) + (' …' if len(names) > 15 else ''))
    return found


def naming_elsewhere(repo, top):
    """Guides and skills under top, outside the repo, that name the repo's folder."""
    name = os.path.basename(repo)
    pattern = re.compile(r'(?<![\w-])%s(?![\w-])' % re.escape(name))
    hits = []
    for folder, dirs, files in walk(top, max_depth=4):
        if os.path.abspath(folder) == repo or (folder + os.sep).startswith(repo + os.sep):
            dirs[:] = []
            continue
        for file_name in files:
            if file_name in GUIDE_NAMES or file_name == 'SKILL.md':
                path = os.path.join(folder, file_name)
                try:
                    if pattern.search(open(path, encoding='utf-8', errors='replace').read()):
                        hits.append(path)
                except OSError:
                    pass
    return hits


def section(title, lines, empty):
    print('\n## %s' % title)
    if lines:
        for line in lines:
            print('- %s' % line)
    else:
        print('- none found in %s' % empty)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('repo', help='the product repo folder')
    parser.add_argument('--touch', nargs='*', default=[], help='folders inside the repo the work changes')
    parser.add_argument('--top', help='the highest parent folder to look in')
    args = parser.parse_args(argv)

    repo = os.path.abspath(os.path.expanduser(args.repo))
    if not os.path.isdir(repo):
        print('error: %s is not a folder: give the repo folder from its PROJ- page' % args.repo)
        return 2
    top = os.path.abspath(os.path.expanduser(args.top)) if args.top else default_top(repo)
    touch = [os.path.join(repo, t) for t in args.touch]

    print('# Sources to read before changing %s' % tilde(repo))
    print('Read them in this order, then write the repo brief (Developer charter, step 1).')

    inside = git(repo, 'rev-parse', '--is-inside-work-tree')
    if not inside or inside.strip() != 'true':
        section('1. Git', [], '%s (not a git repository)' % tilde(repo))
    else:
        branch = (git(repo, 'symbolic-ref', '--short', '-q', 'HEAD') or '').strip()
        if not branch:
            branch = 'detached at %s' % (git(repo, 'rev-parse', '--short', 'HEAD') or '?').strip()
        status = git(repo, 'status', '--short')
        remotes = git(repo, 'remote', '-v')
        worktrees = git(repo, 'worktree', 'list')
        changed = [l for l in (status or '').splitlines() if l.strip()]
        lines = ['branch: %s' % branch,
                 'uncommitted changes: %d%s' % (len(changed), ' (record them; never discard what you did not make)'
                                                if changed else '')]
        lines += ['remote: %s' % r for r in sorted(set(l.split(' (')[0] for l in (remotes or '').splitlines()))]
        wt = [l for l in (worktrees or '').splitlines() if l.strip()]
        if len(wt) > 1:
            lines += ['worktree: %s' % tilde(l.split()[0]) + ' ' + ' '.join(l.split()[1:]) for l in wt]
        section('1. Git', lines, '')

    own = guides_in(repo)
    lines = [describe_guide(g) for g in own]
    claude = os.path.join(repo, 'CLAUDE.md')
    if os.path.isfile(claude) and not os.path.islink(claude) and os.path.isfile(os.path.join(repo, 'AGENTS.md')):
        lines.append('CLAUDE.md is a separate file, not a link to AGENTS.md: read both, it may hold other rules')
    section('2. The repo\'s guides', lines, tilde(repo))

    parent_guides = []
    for folder in parents(repo, top):
        parent_guides += guides_in(folder)
    section('3. Parent folder guides (up to %s)' % tilde(top), [describe_guide(g) for g in parent_guides],
            'the parent folders up to %s' % tilde(top))

    nested = nested_guides(repo)
    marked = []
    for g in nested:
        here = any((g + os.sep).startswith(t + os.sep) or os.path.dirname(g) == t for t in touch)
        marked.append(tilde(g) + ('  <- in a folder you will touch' if here else ''))
    section('4. Nested guides', marked, '%s (depth %d)' % (tilde(repo), MAX_DEPTH))

    docs = linked_docs(own + parent_guides + nested, repo)
    section('5. Documents the guides link to', [tilde(d) for d in docs], 'the guides above')

    skills, seen = [], set()
    for folder in [repo] + parents(repo, top):
        for skill in skills_in(folder):
            real = os.path.realpath(skill)
            if real in seen:
                continue
            seen.add(real)
            note = ' (git-ignored)' if folder == repo and ignored(repo, skill) else ''
            desc = skill_description(skill)
            skills.append('%s%s%s' % (tilde(skill), note, (': ' + desc) if desc else ''))
    section('6. Skills (read every description; read in full the ones the work touches)', skills,
            '%s and its parents (%s)' % (tilde(repo), ', '.join(SKILL_DIRS)))

    memory = []
    for folder in memory_folders(repo):
        if os.path.isdir(folder):
            files = sorted(f for f in os.listdir(folder) if f.endswith('.md'))
            memory.append('%s: %d file%s%s' % (tilde(folder), len(files), '' if len(files) == 1 else 's',
                                               ' (start with MEMORY.md)' if 'MEMORY.md' in files else ''))
    section('7. Claude memory (a hint, may be stale: a guide outranks it)', memory,
            ' or '.join(tilde(f) for f in memory_folders(repo)))

    section('8. Entry points (use the repo\'s own, not generic commands)', entry_points(repo), tilde(repo))

    if not own:
        others = naming_elsewhere(repo, top)
        section('9. Other guides and skills that name %s (the repo has no guide of its own)'
                % os.path.basename(repo), [tilde(p) for p in others], tilde(top))
    return 0


if __name__ == '__main__':
    sys.exit(main())
