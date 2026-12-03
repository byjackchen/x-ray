#!/usr/bin/env python3
"""Validate the repository against docs/schemas.md, docs/ids.md and .agents/config.json. Read only.

Usage:
    python3 .agents/tools/check.py                  every check
    python3 .agents/tools/check.py --todo FILE...   only the to-do checks, on the given files

Prints one line per finding, errors first:
    [ERROR] ...   must be fixed before a commit
    [WARN ] ...   should be fixed; does not block
    [NOTE ] ...   information
then "errors: N   warnings: M". Exit code 1 when there is an error, else 0.

Checks: IDs (format, file name, defined once, every reference defined; history paths keep the IDs
they were written with); relative links and anchors, in the body and in front-matter `links:`;
to-dos (header, action lines, records, derived states, gated approvals, handoff blocks, merges,
AI-hour sizing of development topics, long threads, ages); notes (name, header, age); skills and
roles; jobs; contact details (email addresses, absolute home paths) in every text file.
Settings (prefixes, kinds, phrases, limits, skip and history paths) come from .agents/config.json.
"""
import argparse
import datetime
import os
import re
import statistics
import sys
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

JOB_STATUSES = ('active', 'paused', 'retired')
TRACKER_WRITE = 'tracker-write'
CONTACT_EXTENSIONS = ('.md', '.json', '.py', '.sh', '.txt', '.yml', '.yaml')
EMAIL_RE = re.compile(r'(?<![A-Za-z0-9._%+-])([A-Za-z0-9._%+-]+)@'
                      r'([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(?![A-Za-z0-9-])')
HOME_RE = re.compile(r'(?<![\w.~-])/(?:Users|home)/[A-Za-z0-9._-]+(?=/|\b)')
CONTACT_OK_RE = re.compile(r'<!--\s*contact-ok:\s*\S[^>]*?-->')
OK_LOCAL_PARTS = ('noreply', 'no-reply', 'git', 'root')
OK_DOMAINS = ('example.com', 'example.org', 'example.net')
OK_TLDS = ('test', 'example', 'invalid', 'localhost')
NOTE_NAME_RE = re.compile(r'^(\d{4})-(\d{2})-(\d{2})-(\d{2})(\d{2})-([a-z0-9][a-z0-9-]*)\.md$')


class Report(object):
    """Findings in the order they were found; a repeated finding is kept once."""

    def __init__(self):
        self.errors, self.warnings, self.notes = [], [], []
        self._seen = set()

    def _add(self, bucket, where, msg, line):
        text = msg if not where else '%s%s: %s' % (where, ':%d' % line if line else '', msg)
        if (id(bucket), text) not in self._seen:
            self._seen.add((id(bucket), text))
            bucket.append(text)

    def error(self, where, msg, line=None):
        self._add(self.errors, where, msg, line)

    def warn(self, where, msg, line=None):
        self._add(self.warnings, where, msg, line)

    def note(self, msg):
        self._add(self.notes, None, msg, None)

    def render(self):
        out = ['  [ERROR] ' + m for m in self.errors]
        out += ['  [WARN ] ' + m for m in self.warnings]
        out += ['  [NOTE ] ' + m for m in self.notes]
        out.append('errors: %d   warnings: %d' % (len(self.errors), len(self.warnings)))
        return '\n'.join(out)


def plural(n, word):
    return '%d %s%s' % (n, word, '' if n == 1 else 's')


# ---- settings -------------------------------------------------------------------

def check_config(repo, report):
    for key in ('skill_prefix', 'ids', 'action_kinds', 'decided', 'handoff_fields', 'limits'):
        if key not in repo.config:
            report.error(common.CONFIG_FILE, 'has no "%s" setting: add it (the tools read it)' % key)
    pattern = repo.setting('tracker_item_url')
    if pattern:
        try:
            re.compile(pattern)
        except re.error as e:
            report.error(common.CONFIG_FILE, 'tracker_item_url is not a valid regular expression (%s): fix it '
                         'or set it to null' % e)


# ---- IDs ------------------------------------------------------------------------

def id_form(value, prefixes, digits):
    """'counted' or 'named' if value is a valid ID for one of the folder's prefixes, else None."""
    for prefix, form in prefixes:
        if form == 'counted' and re.match(r'^%s\d{%d}$' % (re.escape(prefix), digits), value):
            return form
        if form == 'named' and re.match(r'^%s-[a-z0-9][a-z0-9-]*$' % re.escape(prefix), value):
            return form
    return None


def check_ids(repo, report):
    """Definitions in the prefix folders, then every reference outside skip and history paths."""
    digits, counted, named = common.id_settings(repo.config)
    folders = {}
    for prefix, folder in counted.items():
        folders.setdefault(common.norm_dir(folder), []).append((prefix, 'counted'))
    for prefix, folder in named.items():
        folders.setdefault(common.norm_dir(folder), []).append((prefix, 'named'))
    defined = {}
    for folder in sorted(folders):
        base, prefixes = repo.path(folder), folders[folder]
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            path = os.path.join(base, name)
            if (not name.lower().endswith('.md') or name == 'README.md' or os.path.islink(path)
                    or not os.path.isfile(path)):
                continue
            rel, value = repo.rel(path), repo.page(path).get('id')
            if value is None:
                for prefix, form in prefixes:
                    m = re.match(r'^(%s\d{%d})-' % (re.escape(prefix), digits) if form == 'counted'
                                 else r'^(%s-[a-z0-9][a-z0-9-]*)\.md$' % re.escape(prefix), name)
                    if m:
                        report.error(rel, 'is named like an ID but its header has no id: field: add '
                                     '"id: %s" (docs/ids.md)' % m.group(1))
                continue
            value = str(value).strip()
            defined.setdefault(value, []).append(rel)
            form = id_form(value, prefixes, digits)
            if form is None:
                want = ' or '.join('%s + %d digits' % (p, digits) if f == 'counted'
                                   else '%s-<slug> (lowercase letters, digits, hyphens)' % p for p, f in prefixes)
                report.error(rel, 'id "%s" is not a valid ID in %s: use %s (docs/ids.md)' % (value, folder, want))
            elif form == 'counted' and not re.match(r'^%s-\S+\.md$' % re.escape(value), name):
                report.error(rel, 'its id is %s, so its file name must be %s-<slug>.md: rename it' % (value, value))
            elif form == 'named' and name != value + '.md':
                report.error(rel, 'its id is %s, so its file name must be %s.md: rename it' % (value, value))
    for value, files in sorted(defined.items()):
        if len(files) > 1:
            fix = ('the later file takes the next free number from `python3 .agents/tools/next_id.py %s`'
                   % value[:-digits] if value[:-digits] in counted else 'rename all but one')
            report.error('', '%s is defined in more than one file (%s): %s (docs/ids.md)' % (value, ', '.join(files), fix))
    id_re = common.id_regex(repo.config)
    skip, history = repo.setting('skip') or [], repo.setting('history') or []
    for path in repo.md_files():
        rel = repo.rel(path)
        if common.under(rel, skip) or common.under(rel, history):
            continue
        text, reported = common.strip_code(repo.text(path)), set()
        for m in id_re.finditer(text):
            token = m.group(0)
            if token in defined or token.rstrip('-') in defined or token.rstrip('-') in reported:
                continue
            token = token.rstrip('-')
            reported.add(token)
            report.error(rel, '%s is referenced but defined nowhere: fix the ID, create its page, or write an '
                         'example ID inside a code span (docs/ids.md)' % token, text.count('\n', 0, m.start()) + 1)
    return defined


# ---- links ----------------------------------------------------------------------

def exists_exact(root, full, listing):
    """True if full exists with exactly this case below root (hosts are case-sensitive)."""
    if not os.path.exists(full):
        return False
    current = root
    for part in os.path.relpath(full, root).split(os.sep):
        if part in ('', '.'):
            continue
        if current not in listing:
            try:
                listing[current] = set(os.listdir(current))
            except OSError:
                return True
        if part not in listing[current]:
            return False
        current = os.path.join(current, part)
    return True


def link_problem(repo, source, target, listing):
    """What is wrong with one link target written in source, or None."""
    t = target.strip()
    if t.startswith('<') and t.endswith('>'):
        t = t[1:-1].strip()
    if not t or common.is_external(t):
        return None
    path_part, _, frag = t.partition('#')
    path_part, frag = unquote(path_part.split('?', 1)[0]), unquote(frag)
    full = source
    if path_part:
        full = os.path.normpath(os.path.join(os.path.dirname(source), path_part))
        if full != repo.root and not full.startswith(repo.root + os.sep):
            return 'link %s leads out of the repository: link to a page inside it, or use a URL' % target
        if not exists_exact(repo.root, full, listing):
            return ('broken link %s: no such file or folder (paths are case-sensitive): fix the path or remove '
                    'the link' % target)
    if frag and full.lower().endswith('.md') and os.path.isfile(full):
        names = common.anchors(full)
        if frag not in names and frag.lower() not in names:
            return ('broken anchor %s: %s has no heading or <a id> with that anchor: fix it (a heading\'s anchor '
                    'is its text in lowercase, punctuation dropped, each space a -)' % (target, repo.rel(full)))
    return None


def header_value(page, key):
    """(raw text after 'key:', line number) of a top-level header field, or (None, None)."""
    for n, text in page.header_lines():
        m = re.match(r'^%s[ \t]*:[ \t]*(.*)$' % re.escape(key), text)
        if m:
            return m.group(1).strip(), n
    return None, None


def check_links(repo, report):
    """Relative links, reference definitions and front-matter links entries of every page."""
    skip, listing = repo.setting('skip') or [], {}
    for path in repo.md_files():
        rel = repo.rel(path)
        if common.under(rel, skip):
            continue
        page = repo.page(path)
        for target, line, _, _ in common.iter_links(common.strip_code(page.text), page.body_start):
            problem = link_problem(repo, path, target, listing)
            if problem:
                report.error(rel, problem, line)
        _, line = header_value(page, 'links')
        for entry in common.as_list(page.get('links')):
            problem = link_problem(repo, path, str(entry), listing)
            if problem:
                report.error(rel, 'in front-matter links, ' + problem, line)


# ---- to-dos ---------------------------------------------------------------------

def check_topic(repo, report, t, queue, today):
    """Every rule of docs/schemas.md, To-do, for one topic."""
    def err(msg, line=None):
        report.error(t.rel, msg, line)

    def warn(msg, line=None):
        report.warn(t.rel, msg, line)

    roles = repo.known_roles()
    doers = roles | {common.MAINTAINER}
    status = t.status
    decided = [str(p) for p in repo.setting('decided') or []]
    if t.page.header_error:
        err(t.page.header_error, 1)
    if t.page.meta is None:
        err('has no header: start it with the to-do header between two --- lines (docs/schemas.md, To-do)', 1)
    else:
        missing = [k for k in common.REQUIRED_TODO_FIELDS if t.field(k) is None]
        if missing:
            err('the header is missing %s: add %s (docs/schemas.md, To-do)'
                % (', '.join(missing), 'it' if len(missing) == 1 else 'them'))
        if t.field('kind') not in (None, 'todo'):
            err('header kind is "%s": a to-do has kind: todo' % t.field('kind'))
        if status is not None and status not in common.STATUSES:
            err('status "%s" is unknown: use one of %s' % (status, ', '.join(common.STATUSES)))
        if t.role is not None and t.role not in roles:
            err('role "%s" is not a known role: use a role id (%s)' % (t.role, ', '.join(sorted(roles)) or 'none'))
        for name in ('created', 'due', 'replied'):
            value = t.field(name)
            if value is not None and common.as_date(value) is None:
                err('%s is "%s": write a date as YYYY-MM-DD%s' % (name, value, '' if name == 'created' else ' or null'))
        priority = t.field('priority')
        if priority is not None and priority not in common.PRIORITIES:
            err('priority "%s" is unknown: use high, medium or low' % priority)
        if priority == 'high' and t.field('due') is None:
            warn('priority is high but due is not set: set the deadline in due and name its source in the body, '
                 'or lower the priority')
        for name in sorted(set(repo.role_titles().values()) | roles):
            if t.title.lower().startswith(name.lower() + ':'):
                warn('the title is addressed to a role ("%s:"): name the subject instead, and add an action for '
                     'that role to the topic' % name)
                break
        for name in ('estimate_ai_hours', 'actual_ai_hours'):
            if not t.number(name)[1]:
                err('%s is not a number: write the hours (for example 6) or null' % name)

    for n, _ in t.bad_action_lines:
        err('this action line is not "- An · kind · doer · text" (a middle dot with a space on each side): rewrite '
            'it, for example "- A1 · plan · %s · [Short title] What will be done"' % (t.role or '<role>'), n)
    for n, an in t.duplicate_actions:
        err('%s is listed twice under ## Actions: an action ID is never reused; give the new action the next free '
            'number' % an, n)
    kinds = t.internal_kinds + t.gated_kinds
    for a in t.actions.values():
        if a.kind not in kinds:
            err('%s has unknown kind "%s": use one of %s (.agents/config.json action_kinds)'
                % (a.an, a.kind, ', '.join(kinds)), a.line)
        if a.doer not in doers:
            err('%s doer "%s" is not a role id or maintainer: use one of %s'
                % (a.an, a.doer, ', '.join(sorted(doers))), a.line)
    for rec in t.records:
        if rec.malformed:
            err('"%s" is not "Decision YYYY-MM-DD: …" or "Decision YYYY-MM-DD An: …": write one Decision line per '
                'action' % rec.short(), rec.line)
        elif rec.kind == 'Done' and rec.an is None:
            warn('"%s" names no action: add the action line first, then write "Done YYYY-MM-DD An <role>: <proof>"'
                 % rec.short(), rec.line)
    for rec in t.orphan_records:
        err('"%s" names %s, which is not listed under ## Actions: add the action line first, or fix the ID'
            % (rec.short(), rec.an), rec.line)

    for a in t.actions.values():
        for rec in a.unread:
            if a.kind != 'decide' and rec.text.lower().startswith(tuple(p.lower() for p in decided)):
                err('"%s": only a decide action is settled that way, and %s is a %s action: approve it, drop it, or '
                    'record it done' % (rec.short(), a.an, a.kind), rec.line)
                continue
            allowed = '"approved by the maintainer", "dropped by the maintainer", "superseded by An" (release only)'
            if a.kind == 'decide':
                allowed += ' or ' + ', '.join('"%s"' % p for p in decided)
            err('"%s" starts with none of the phrases a Decision line on an action may use: write %s; anything else '
                'is a Reply line' % (rec.short(), allowed), rec.line)
        for rec in a.records:
            m = common.SUPERSEDED_RE.match(rec.text) if rec.kind == 'Decision' else None
            if m and a.kind != 'release':
                err('"%s": only a release action can be superseded, and %s is a %s action: drop it instead '
                    '("dropped by the maintainer. Reason: …")' % (rec.short(), a.an, a.kind), rec.line)
            elif m and m.group(1) not in t.actions:
                err('"%s" names %s, which is not listed under ## Actions: add the newer release action first'
                    % (rec.short(), m.group(1)), rec.line)
        if (a.kind in t.gated_kinds and a.done is not None and a.done.kind == 'Done'
                and (a.approval is None or a.approval.line > a.done.line)):
            err('%s is a gated action (%s) done without an earlier "Decision YYYY-MM-DD %s: approved by the maintainer '
                '("<their words>")." line: record the maintainer\'s own approval before the Done line; accepting '
                'the topic never covers %s' % (a.label(), a.kind, a.an, a.kind), a.done.line)
        if a.kind == 'handoff':
            for rec in a.records:
                if rec.kind == 'Done' and rec.who not in (a.doer, common.MAINTAINER):
                    err('%s is a handoff: only its doer (%s) or the maintainer records it done, not %s'
                        % (a.label(), a.doer, rec.who or 'an unnamed writer'), rec.line)
            block = t.handoffs.get(a.an)
            if a.state == 'dropped':
                pass
            elif block is None:
                err('%s is a handoff with no "### %s · <repo>: <title>" block under ## Handoffs: write the block with '
                    'its fields (docs/schemas.md, Handoff blocks)' % (a.label(), a.an), a.line)
            else:
                missing = [f for f in t.handoff_fields if not block['fields'].get(f)]
                if missing:
                    err('handoff %s is missing %s: fill in each field, on its own line after its bold label'
                        % (a.an, ', '.join('**%s:**' % f for f in missing)), block['line'])

    if status == 'done':
        still = [a.label() for a in t.actions.values() if a.is_open]
        if still:
            err('status is done but %s %s still open: record each as done or dropped, or reopen the topic'
                % (', '.join(still), 'is' if len(still) == 1 else 'are'))
    if status == 'merged':
        into = t.field('merged_into')
        if into is None:
            err('status is merged but merged_into is not set: name the topic it was merged into')
        elif into == t.id:
            err('merged_into names the topic itself: name the topic it was merged into')
        elif into not in queue:
            err('merged_into %s is not an existing to-do: fix the ID' % into)
        elif queue[into].status == 'merged':
            err('merged_into %s is itself merged: point it at the topic %s was merged into (%s)'
                % (into, into, queue[into].field('merged_into') or 'not set'))
    if t.is_development:
        one_batch = repo.limit('one_batch_ai_hours')
        if status in common.OPEN_STATUSES and t.number('estimate_ai_hours')[0] is None:
            err('a development topic (role %s, or a handoff or release action) needs estimate_ai_hours while it is '
                'open: size it in AI hours before the first change%s'
                % (common.DEVELOPER_ROLE, ' (up to %s is one batch)' % one_batch if one_batch else ''))
        if status == 'done' and t.number('actual_ai_hours')[0] is None:
            err('a done development topic needs actual_ai_hours: the hours of agent work from the go to the stop '
                'line, waits on people left out')

    if t.is_open:
        max_lines, max_chars = repo.limit('thread_lines'), repo.limit('thread_chars')
        recent = t.thread_since_summary()
        size = len('\n'.join(text for _, text in recent))
        if (max_lines is not None and len(recent) > max_lines) or (max_chars is not None and size > max_chars):
            warn('the thread has %d lines (%d characters) since its last Summary line (limits %s lines, %s '
                 'characters): append a Summary line and move the earlier lines, unchanged, to ## Thread archive'
                 % (len(recent), size, max_lines, max_chars))
    created, age = common.as_date(t.field('created')), repo.limit('proposal_age_days')
    if status == 'proposed' and created and age is not None and (today - created).days > age:
        warn('proposed %d days ago (limit %d) with no decision: ask the maintainer to accept or reject it, or merge '
             'it into a matching topic' % ((today - created).days, age))
    due = common.as_date(t.field('due'))
    if t.is_open and due and due < today:
        warn('past its due date %s: finish it, or set a new due date and say why in ## Thread' % due)
    if t.field('replied') is not None:
        warn('replied is set (%s): the owner (%s) owes a reply; answer with a Reply line in ## Thread and set '
             'replied: null' % (t.field('replied'), t.role or 'the owning role'))
    if status in ('accepted', 'rejected', 'done', 'merged') and not t.topic_decisions:
        warn('status is %s but there is no topic-level "Decision YYYY-MM-DD: …" line: record the decision in '
             '## Thread' % status)
    idle = repo.limit('approved_idle_days')
    if t.is_open and idle is not None:
        for a in t.actions.values():
            since = common.as_date(a.since) if a.state == 'approved' else None
            if since and (today - since).days > idle:
                lines = [r.line for r in a.records if r.kind == 'Decision' and r.date == a.since]
                warn('%s was approved on %s and has no Done line after %d days (limit %d): do it, or say in ## Thread '
                     'what blocks it' % (a.label(), a.since, (today - since).days, idle), lines[-1] if lines else None)
    pattern = repo.setting('tracker_item_url')
    if pattern and t.is_open and t.is_development:
        try:
            linked = any(re.search(pattern, link) for link in t.links())
        except re.error:
            linked = True  # reported once by check_config
        pending = any(a.kind == TRACKER_WRITE and a.is_open for a in t.actions.values())
        if not linked and not pending:
            warn('a development topic with no tracker item in links: put the item\'s URL in links before the first '
                 'change, or add a %s action that creates it' % TRACKER_WRITE)


def check_todos(repo, report, now):
    todos = repo.todos()
    queue = {}
    for t in todos:
        if t.id:
            queue.setdefault(t.id, t)
    for t in todos:
        check_topic(repo, report, t, queue, now.date())
    limit = repo.limit('open_todos')
    count = sum(t.is_open for t in todos)
    if limit is not None and count > limit:
        report.warn(repo.todo_dir().rstrip('/'), '%d open topics (limit %d): close finished topics and merge '
                    'duplicates' % (count, limit))
    return todos


def check_todo_files(repo, files, now):
    """--todo mode: the to-do checks only, on the given files, against the real queue."""
    report = Report()
    queue = {}
    for t in repo.todos():
        if t.id:
            queue.setdefault(t.id, t)
    for name in files:
        path = os.path.abspath(name)
        if not os.path.isfile(path):
            report.error(name, 'no such file: give the path of a to-do file')
            continue
        rel = repo.rel(path)
        t = common.Todo(path, common.read_text(path), repo.config, rel if rel != path else name)
        check_topic(repo, report, t, queue, now.date())
    return report


# ---- notes ----------------------------------------------------------------------

def check_notes(repo, report, now):
    """Name, header and age of every note, archived ones included (digests are not notes)."""
    base = repo.path(common.NOTES_DIR)
    if not os.path.isdir(base):
        return
    roles = repo.known_roles()
    digits = common.id_settings(repo.config)[0]
    todo_re = re.compile(r'(?<![A-Za-z0-9])%s\d{%d}(?!\d)' % (common.TODO_PREFIX, digits))
    age = repo.limit('note_age_days')
    archive = os.path.join(base, 'archive') + os.sep
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if not os.path.islink(os.path.join(dirpath, d))
                             and not (os.path.normpath(dirpath) == os.path.normpath(base) and d == 'digests'))
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            if not name.lower().endswith('.md') or name == 'README.md' or os.path.islink(path):
                continue
            rel, page = repo.rel(path), repo.page(path)
            role = page.get('role')
            role = str(role).strip() if role is not None else None
            m, stamp = NOTE_NAME_RE.match(name), None
            if not m:
                report.error(rel, 'a note is named YYYY-MM-DD-HHMM-<role>-<slug>.md from the host clock, with a '
                             'lowercase slug: rename it')
            else:
                try:
                    stamp = datetime.datetime(*map(int, m.groups()[:5]))
                except ValueError:
                    report.error(rel, 'the date and time in its name are not valid: rename it from the host clock')
            if page.header_error:
                report.error(rel, page.header_error, 1)
            if page.meta is None or page.get('kind') != 'note':
                report.error(rel, 'needs a header with kind: note and role (docs/schemas.md, Note)', 1)
            if role is None:
                if page.meta is not None:
                    report.error(rel, 'its header has no role: add role: <role id>, or main for a session without '
                                 'a role', 1)
            else:
                if role not in roles and role != 'main':
                    report.error(rel, 'role "%s" is not a known role: use a role id, or main' % role, 1)
                if m and not (m.group(6).startswith(role + '-') and len(m.group(6)) > len(role) + 1):
                    report.error(rel, 'its name does not carry its header role "%s": rename it '
                                 'YYYY-MM-DD-HHMM-%s-<slug>.md' % (role, role))
            if stamp and stamp > now:
                report.warn(rel, 'is named later than now (%s host time): name notes from the host clock, the one '
                            '`date` prints' % now.strftime('%Y-%m-%d %H:%M'))
            if stamp and age is not None and not path.startswith(archive) and (now - stamp).days > age:
                report.warn(rel, 'is %d days old (limit %d) and still outside archive/: run python3 '
                            '.agents/tools/archive.py' % ((now - stamp).days, age))
            if not todo_re.search(page.text):
                report.warn(rel, 'names no %s ID: name the to-do it works under, in its links or its body'
                            % common.TODO_PREFIX)


# ---- skills, roles and jobs -----------------------------------------------------

def check_skills(repo, report):
    prefix = str(repo.setting('skill_prefix') or '')
    agents_path = repo.path('AGENTS.md')
    agents = repo.text(agents_path) if os.path.isfile(agents_path) else None
    if agents is None:
        report.error('AGENTS.md', 'is missing: write the rules page; it lists every role as /%s-<role> and routes '
                     'every skill' % prefix)
    for skill in repo.skills():
        if skill.page is None:
            report.error(repo.rel(skill.folder), 'is a skill folder without SKILL.md: add one, or remove the folder')
            continue
        rel, page = repo.rel(skill.path), skill.page
        if page.header_error:
            report.error(rel, page.header_error, 1)
        if page.meta is None:
            report.error(rel, 'has no header: start it with name and description between two --- lines '
                         '(docs/schemas.md, Skill)', 1)
            continue
        if str(page.get('name') or '') != skill.name:
            report.error(rel, 'name is "%s": it must be the folder name, %s' % (page.get('name'), skill.name))
        description = page.get('description')
        raw, line = header_value(page, 'description')
        if description is None or not str(description).strip():
            report.error(rel, 'the description is empty: say what the skill does and when to use it', line)
        elif raw and raw[0] not in '"\'|>' and ': ' in str(description):
            report.error(rel, 'the description contains ": " but is not quoted, which breaks YAML: wrap it in double '
                         'quotes', line)
        if prefix and not skill.name.startswith(prefix + '-'):
            report.error(rel, 'skill names start with "%s-": rename the folder and its name to %s-<name>'
                         % (prefix, prefix))
        if skill.is_role:
            expected = skill.name[len(prefix) + 1:] if prefix and skill.name.startswith(prefix + '-') else skill.name
            for key in ('role', 'title', 'section', 'owns', 'cadence'):
                if not str(skill.meta.get(key) or '').strip():
                    report.error(rel, 'metadata.%s is missing: add it (docs/schemas.md, Role)' % key)
            if skill.meta.get('role') and str(skill.meta['role']) != expected:
                report.error(rel, 'metadata.role is "%s" but the folder says "%s": make them the same'
                             % (skill.meta['role'], expected))
            if agents is not None and not re.search(r'(?<![\w.~/-])/%s(?![\w/-])' % re.escape(skill.name), agents):
                report.error(rel, 'role %s is not listed in AGENTS.md as /%s: add its row to the roles table'
                             % (expected, skill.name))
        elif agents is not None and not re.search(r'(?<![\w-])%s(?![\w-])' % re.escape(skill.name), agents):
            report.warn(rel, 'skill %s is not mentioned in AGENTS.md: route it from the task table, or remove it'
                        % skill.name)


def check_jobs(repo, report):
    base = repo.path(common.JOBS_DIR)
    if not os.path.isdir(base):
        return
    roles = repo.known_roles()
    for name in sorted(os.listdir(base)):
        path = os.path.join(base, name)
        if not name.lower().endswith('.md') or name == 'README.md' or os.path.islink(path) or not os.path.isfile(path):
            continue
        rel, page = repo.rel(path), repo.page(path)
        if page.header_error:
            report.error(rel, page.header_error, 1)
        if page.meta is None:
            report.error(rel, 'has no header: start it with the job header between two --- lines '
                         '(docs/schemas.md, Job)', 1)
            continue
        if page.get('kind') != 'job':
            report.error(rel, 'its header needs kind: job')
        if page.get('role') is None or str(page.get('role')) not in roles:
            report.error(rel, 'role "%s" is not a known role: use the id of the role that runs the job'
                         % page.get('role'))
        if str(page.get('task_id')) != name[:-3]:
            report.error(rel, 'task_id is "%s": it must be the file name without .md, %s, and the scheduler '
                         'task\'s name' % (page.get('task_id'), name[:-3]))
        if page.get('status') not in JOB_STATUSES:
            report.error(rel, 'status "%s" is unknown: use active, paused or retired' % page.get('status'))
        if not any(level == 2 and text.strip() == 'Instructions' for _, level, text in common.headings(page.text)):
            report.error(rel, 'has no ## Instructions section: write there what the job runs')


# ---- contact details ------------------------------------------------------------

def email_allowed(local, domain):
    local, domain = local.lower(), domain.lower()
    return (local in OK_LOCAL_PARTS or domain == 'users.noreply.github.com'
            or any(domain == d or domain.endswith('.' + d) for d in OK_DOMAINS)
            or domain.rsplit('.', 1)[-1] in OK_TLDS)


def check_contacts(repo, report):
    """Email addresses and absolute home paths in every text file; a contact-ok comment exempts its line."""
    for path in common.walk_files(repo.root, CONTACT_EXTENSIONS):
        rel = repo.rel(path)
        if '__pycache__' in rel.split('/'):
            continue
        try:
            text = common.read_text(path)
        except OSError:
            continue
        for n, line in enumerate(text.split('\n'), 1):
            if ('@' not in line and '/Users/' not in line and '/home/' not in line) or CONTACT_OK_RE.search(line):
                continue
            if any(not email_allowed(m.group(1), m.group(2)) for m in EMAIL_RE.finditer(line)):
                report.error(rel, 'has an email address, a contact detail: name the person by role or work username, '
                             'or mark the line <!-- contact-ok: <reason> -->', n)
            if HOME_RE.search(line):
                report.error(rel, 'has an absolute home path: write ~/… instead', n)


# ---- summary --------------------------------------------------------------------

def summarize(repo, report, todos):
    open_topics = [t for t in todos if t.is_open]
    skills = repo.skills()
    report.note('%s (%d proposed, %d accepted) of %s; %s, %d of them roles'
                % (plural(len(open_topics), 'open topic'), sum(t.status == 'proposed' for t in open_topics),
                   sum(t.status == 'accepted' for t in open_topics), plural(len(todos), 'to-do'),
                   plural(len(skills), 'skill'), sum(s.is_role for s in skills)))
    ratios = []
    for t in todos:
        estimate, actual = t.number('estimate_ai_hours')[0], t.number('actual_ai_hours')[0]
        if t.status == 'done' and t.is_development and estimate and actual is not None:
            ratios.append(actual / estimate)
    if ratios:
        report.note('AI sizing: median actual/estimate %.2f over %s' % (
            statistics.median(ratios), plural(len(ratios), 'done development topic')))
    else:
        report.note('AI sizing: no done development topic has both estimate_ai_hours and actual_ai_hours yet')


def run(repo, now=None):
    """Every check; returns the Report."""
    now = now or datetime.datetime.now()
    report = Report()
    check_config(repo, report)
    check_ids(repo, report)
    check_links(repo, report)
    todos = check_todos(repo, report, now)
    check_notes(repo, report, now)
    check_skills(repo, report)
    check_jobs(repo, report)
    check_contacts(repo, report)
    summarize(repo, report, todos)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--todo', nargs='+', metavar='FILE', help='run only the to-do checks, on these files')
    args = parser.parse_args(argv)
    try:
        repo = common.Repo()
    except (OSError, ValueError) as e:
        print('  [ERROR] %s: cannot be read (%s): restore it' % (common.CONFIG_FILE, e))
        print('errors: 1   warnings: 0')
        return 1
    now = datetime.datetime.now()
    report = check_todo_files(repo, args.todo, now) if args.todo else run(repo, now)
    print(report.render())
    return 1 if report.errors else 0


if __name__ == '__main__':
    sys.exit(main())
