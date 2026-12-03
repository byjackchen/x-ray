#!/usr/bin/env python3
"""Move the notes of past months to .agents/notes/archive/YYYY-MM/, keeping every link working.

Usage:
    python3 .agents/tools/archive.py [--dry-run] [--today YYYY-MM-DD]

A note (.agents/notes/YYYY-MM-DD-….md) moves once its month ended at least limits.archive_after_days
days ago (.agents/config.json). Every relative link that points at a moved note, in any .md file,
and every relative link inside a moved note, is rewritten so it resolves as before: Markdown links,
reference definitions and front-matter `links:` entries; links inside code and links that were
already broken are left alone. Moving is not editing: a note's text changes only in its links.

For each month it moves notes of, it writes .agents/notes/digests/YYYY-MM.md (kind: digest, month,
notes, summary: pending; a pending ## Summary and a ## Notes list linking every note), or adds the
new notes to the digest that exists. The Linter writes the summary later.

Prints each move, each file whose links change and each digest. Run it any day: it only moves what
is due, so a second run changes nothing. --dry-run prints and writes nothing. --today sets the date.
"""
import argparse
import calendar
import datetime
import os
import re
import sys
from urllib.parse import quote, unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

NOTE_RE = re.compile(r'^(\d{4})-(\d{2})-\d{2}.*\.md$')
TOKEN_RE = re.compile(r'[^\s,\[\]"\']+')


def read_raw(path):
    """(text with \\n line ends, True if the file used \\r\\n)."""
    with open(path, encoding='utf-8', errors='replace', newline='') as f:
        text = f.read()
    return text.replace('\r\n', '\n'), '\r\n' in text


def write_raw(path, text, crlf):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(text.replace('\n', '\r\n') if crlf else text)


def due_moves(repo, today):
    """({old path: new path}, {month: [file names]}) for every note whose month is due."""
    notes, grace = repo.path(common.NOTES_DIR), repo.limit('archive_after_days')
    moves, months = {}, {}
    if grace is None or not os.path.isdir(notes):
        return moves, months
    for name in sorted(os.listdir(notes)):
        path = os.path.join(notes, name)
        m = NOTE_RE.match(name)
        if not m or not os.path.isfile(path) or os.path.islink(path) or not 1 <= int(m.group(2)) <= 12:
            continue
        year, month = int(m.group(1)), int(m.group(2))
        end = datetime.date(year, month, calendar.monthrange(year, month)[1])
        if (today - end).days < grace:
            continue
        key = '%04d-%02d' % (year, month)
        target = os.path.join(notes, 'archive', key, name)
        if os.path.exists(target):
            print('skip %s: %s already exists' % (repo.rel(path), repo.rel(target)))
            continue
        moves[path] = target
        months.setdefault(key, []).append(name)
    return moves, months


def new_target(target, old_dir, new_dir, moves):
    """target as it must read from new_dir, or None when it stays as it is."""
    if not target or target.startswith('#') or common.is_external(target):
        return None
    path_part, sep, frag = target.partition('#')
    path_part, qsep, query = path_part.partition('?')
    decoded = unquote(path_part)
    if not decoded:
        return None
    dest = os.path.normpath(os.path.join(old_dir, decoded))
    if dest in moves:
        dest = moves[dest]
    elif not os.path.exists(dest):
        return None  # already broken: check.py reports it
    if os.path.normpath(os.path.join(new_dir, decoded)) == dest:
        return None
    path = os.path.relpath(dest, new_dir).replace(os.sep, '/')
    if decoded.endswith('/') and not path.endswith('/'):
        path += '/'
    if path_part != decoded:
        path = quote(path, safe="/-._~!$&'()*+,;=:@")
    return path + qsep + query + sep + frag


def rewrite_links(text, old_dir, new_dir, moves):
    """text with every relative link fixed for a file that moves from old_dir to new_dir."""
    page = common.Page('', text)
    spans = []
    for target, _, begin, end in common.iter_links(common.strip_code(text), page.body_start):
        fixed = new_target(target, old_dir, new_dir, moves)
        if fixed is not None:
            spans.append((begin, end, fixed))
    for begin, end, fixed in sorted(spans, reverse=True):
        text = text[:begin] + fixed + text[end:]
    if page.meta is None or page.header_error:
        return text
    lines = text.split('\n')

    def fix(m):
        return new_target(m.group(0), old_dir, new_dir, moves) or m.group(0)

    end = page.body_start - 1
    for i in range(1, end):
        m = re.match(r'^links[ \t]*:[ \t]*(.*)$', lines[i])
        if not m:
            continue
        value = m.group(1)
        if value.startswith('['):
            j = i
            while True:
                start = m.start(1) if j == i else 0
                lines[j] = lines[j][:start] + TOKEN_RE.sub(fix, lines[j][start:])
                if ']' in lines[j] or j + 1 >= end:
                    break
                j += 1
        elif not value or value.startswith('#'):
            j = i + 1
            while j < end:
                item = re.match(r'^([ \t]*-[ \t]+)(.*)$', lines[j])
                if not item:
                    break
                lines[j] = item.group(1) + TOKEN_RE.sub(fix, item.group(2))
                j += 1
        else:
            lines[i] = lines[i][:m.start(1)] + TOKEN_RE.sub(fix, value)
        break
    return '\n'.join(lines)


def note_title(text):
    m = re.search(r'^# (.+)$', text, re.M)
    return m.group(1).strip() if m else ''


def digest(repo, month, moved, titles):
    """(path, new text or None, how many notes it adds) for the digest of month."""
    notes = repo.path(common.NOTES_DIR)
    path = os.path.join(notes, 'digests', month + '.md')
    folder = os.path.join(notes, 'archive', month)
    names = sorted(set(moved) | set(f for f in (os.listdir(folder) if os.path.isdir(folder) else [])
                                    if f.lower().endswith('.md')))

    def entry(name):
        link = os.path.relpath(os.path.join(folder, name), os.path.dirname(path)).replace(os.sep, '/')
        title = titles.get(name)
        return '- [%s](%s)%s' % (name[:-3], link, ': ' + title if title else '')

    if not os.path.exists(path):
        lines = ['---', 'kind: digest', 'month: "%s"' % month, 'notes: %d' % len(names), 'summary: pending', '---',
                 '# Notes of %s' % month, '', '## Summary', '',
                 'Pending: the Linter writes what was decided and what changed this month, each with a link to its '
                 'note.', '', '## Notes', '']
        return path, '\n'.join(lines + [entry(n) for n in names]) + '\n', len(moved)
    text, _ = read_raw(path)
    missing = [n for n in names if '/%s)' % n not in text]
    if not missing:
        return path, None, 0
    if not re.search(r'^## Notes[ \t]*$', text, re.M):
        text = text.rstrip('\n') + '\n\n## Notes\n'
    text = text.rstrip('\n') + '\n' + '\n'.join(entry(n) for n in missing) + '\n'
    text = re.sub(r'(?m)^notes:[ \t]*\S*[ \t]*$', 'notes: %d' % len(names), text, count=1)
    return path, text, len(missing)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dry-run', action='store_true', help='print what would change; write nothing')
    parser.add_argument('--today', help='YYYY-MM-DD (default: the host date)')
    args = parser.parse_args(argv)
    try:
        today = datetime.date.fromisoformat(args.today) if args.today else datetime.date.today()
    except ValueError:
        parser.error('--today takes YYYY-MM-DD')
    repo = common.Repo()
    if repo.limit('archive_after_days') is None:
        print('archive.py: limits.archive_after_days is not set in %s: nothing is moved' % common.CONFIG_FILE,
              file=sys.stderr)
        return 2
    moves, months = due_moves(repo, today)
    if not moves:
        print('archive: nothing to move')
        return 0
    writes, titles, relinked = {}, {}, []
    for path in common.md_files(repo.root):
        text, crlf = read_raw(path)
        new_path = moves.get(path, path)
        fixed = rewrite_links(text, os.path.dirname(path), os.path.dirname(new_path), moves)
        if path in moves:
            titles[os.path.basename(path)] = note_title(text)
            writes[new_path] = (fixed, crlf)
        elif fixed != text:
            writes[path] = (fixed, crlf)
            relinked.append(path)
    for old, new in sorted(moves.items()):
        print('move %s -> %s' % (repo.rel(old), repo.rel(new)))
    for path in relinked:
        print('links %s' % repo.rel(path))
    digests = []
    for month in sorted(months):
        path, text, added = digest(repo, month, months[month], titles)
        if text is not None:
            digests.append((path, text))
            print('digest %s (%s)' % (repo.rel(path), 'new' if not os.path.exists(path) else '%d added' % added))
    if args.dry_run:
        print('archive: dry run, nothing written')
        return 0
    for path, (text, crlf) in sorted(writes.items()):
        write_raw(path, text, crlf)
    for old in moves:
        os.remove(old)
    for path, text in digests:
        write_raw(path, text, False)
    print('archive: moved %d note(s), rewrote links in %d other file(s), wrote %d digest(s)'
          % (len(moves), len(writes) - len(moves), len(digests)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
