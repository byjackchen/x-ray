#!/usr/bin/env python3
"""Shared code for the tools in .agents/tools/. Imported, not run.

    import common
    repo = common.Repo()          # the repository two levels above this folder
    repo.config                   # .agents/config.json
    repo.md_files()               # every .md file (no symlinks, no .git, node_modules, local-data)
    repo.todos()                  # every to-do, parsed, each action with its derived state
    repo.known_roles()            # role ids from the role skills, plus config retired_roles

Module functions: load_config(), parse_front_matter(), md_files(), strip_code(), known_roles(),
slugify(), anchors(), expand_id(), short_title(), parse_todo().

Formats: docs/schemas.md. ID rules: docs/ids.md. Settings: .agents/config.json (read here, never
repeated in the tools). Python 3.8+, standard library only.
"""
import datetime
import html
import json
import os
import re
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONFIG_FILE = '.agents/config.json'
SKIP_DIRS = ('.git', 'node_modules', 'local-data')

# Fixed by docs/schemas.md: formats, not settings.
TODO_PREFIX = 'TODO'
NOTES_DIR = '.agents/notes/'
SKILLS_DIR = '.agents/skills/'
JOBS_DIR = '.agents/jobs/'
STATUSES = ('proposed', 'accepted', 'rejected', 'done', 'merged')
OPEN_STATUSES = ('proposed', 'accepted')
CLOSED_STATUSES = ('rejected', 'done', 'merged')
REQUIRED_TODO_FIELDS = ('kind', 'id', 'role', 'title', 'status', 'created')
PRIORITIES = ('high', 'medium', 'low')
MAINTAINER = 'maintainer'
DEVELOPER_ROLE = 'developer'
DEVELOPMENT_KINDS = ('handoff', 'release')
APPROVED = 'approved by the maintainer'
DROPPED = 'dropped by the maintainer'
SUPERSEDED_RE = re.compile(r'^superseded by (A\d+)\b', re.I)
OPEN_STATES = ('proposed', 'approved')
BOM = chr(0xFEFF)


# ---- files ------------------------------------------------------------------

def read_text(path):
    """A text file as a str with '\\n' line ends; undecodable bytes are replaced."""
    with open(path, encoding='utf-8', errors='replace') as f:
        text = f.read()
    if text.startswith(BOM):
        text = text[1:]
    return text.replace('\r\n', '\n')


def load_config(root=None):
    """The settings in .agents/config.json."""
    with open(os.path.join(root or ROOT, *CONFIG_FILE.split('/')), encoding='utf-8') as f:
        return json.load(f)


def walk_files(root=None, extensions=None):
    """Every file under root, sorted; skips .git, node_modules, local-data and symlinks (files and folders)."""
    root = os.path.abspath(root or ROOT)
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames
                             if d not in SKIP_DIRS and not os.path.islink(os.path.join(dirpath, d)))
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            if os.path.islink(path):
                continue
            if extensions and os.path.splitext(name)[1].lower() not in extensions:
                continue
            out.append(path)
    return out


def md_files(root=None):
    """Every .md file under root, once each (symlinks such as CLAUDE.md or .claude/skills are skipped)."""
    return walk_files(root, ('.md',))


def norm_dir(folder):
    """'docs/templates' or './docs/templates/' -> 'docs/templates/'."""
    folder = folder.replace('\\', '/').strip()
    while folder.startswith('./'):
        folder = folder[2:]
    return folder.strip('/') + '/'


def under(rel, folders):
    """True if the repo-relative path rel is one of folders or inside one of them."""
    for folder in folders or ():
        folder = norm_dir(folder).rstrip('/')
        if folder and (rel == folder or rel.startswith(folder + '/')):
            return True
    return False


def as_list(value):
    """A header value as a list: None -> [], a scalar -> [scalar]."""
    if value is None:
        return []
    if isinstance(value, list):
        return [v for v in value if v is not None]
    return [value]


def as_date(value):
    """A YYYY-MM-DD string as a date, or None."""
    if isinstance(value, datetime.date):
        return value
    if not isinstance(value, str) or not re.match(r'^\d{4}-\d{2}-\d{2}$', value.strip()):
        return None
    try:
        return datetime.date(*map(int, value.strip().split('-')))
    except ValueError:
        return None


# ---- front matter (a small YAML subset, no PyYAML) ----------------------------

_KEY_RE = re.compile(r'^([A-Za-z_][\w.-]*)[ \t]*:(?:[ \t]+(.*?))?[ \t]*$')
_BLOCK_RE = re.compile(r'^[|>][-+]?[0-9]?[-+]?[ \t]*(?:#.*)?$')
_INT_RE = re.compile(r'^[-+]?\d+$')
_FLOAT_RE = re.compile(r'^[-+]?(?:\d+\.\d*|\.\d+)(?:[eE][-+]?\d+)?$|^[-+]?\d+[eE][-+]?\d+$')


def parse_front_matter(text):
    """Parse the YAML header between two '---' lines at the top of a page.

    Returns (fields, body_start, error). fields is a dict, or None when the page has no header;
    body_start is the 0-based index of the first line after the header; error is a message when the
    header never closes. Handles scalars (quotes stripped; null, ~ and empty are None; ints, floats,
    true/false; dates stay strings), inline lists and maps, block lists, nested maps, lists of maps
    and | or > block text; anything else is skipped (best effort).
    """
    lines = text.split('\n')
    if not lines or lines[0].rstrip() != '---':
        return None, 0, None
    for i in range(1, len(lines)):
        if lines[i].rstrip() == '---':
            return _parse_map([l.rstrip() for l in lines[1:i]], 0, 0)[0], i + 1, None
    return ({}, len(lines),
            'the header opened by --- on line 1 never closes: add a --- line after its last field')


def _indent(line):
    return len(line) - len(line.lstrip(' '))


def _is_content(line):
    s = line.strip()
    return bool(s) and not s.startswith('#')


def _next_content(rows, i):
    while i < len(rows) and not _is_content(rows[i]):
        i += 1
    return i


def _is_dash(text):
    return text == '-' or text.startswith('- ')


def _parse_map(rows, i, indent):
    out = {}
    while i < len(rows):
        line = rows[i]
        if not _is_content(line):
            i += 1
            continue
        ind = _indent(line)
        if ind < indent:
            break
        m = _KEY_RE.match(line[ind:]) if ind == indent else None
        if not m:
            i += 1  # not a key at this level: skipped
            continue
        key, rest = m.group(1), m.group(2) or ''
        i += 1
        if not rest or rest.startswith('#'):
            j = _next_content(rows, i)
            if j < len(rows):
                nind = _indent(rows[j])
                if _is_dash(rows[j][nind:]) and nind >= indent:
                    out[key], i = _parse_seq(rows, j, nind)
                    continue
                if nind > indent:
                    out[key], i = _parse_map(rows, j, nind)
                    continue
            out[key] = None
        elif _BLOCK_RE.match(rest):
            out[key], i = _block_scalar(rows, i, indent, rest)
        else:
            rest, i = _continued(rows, i, indent, rest)
            out[key] = _value(rest)
    return out, i


def _sub_block(rows, i, first, col):
    """The lines of one sequence item that starts with `first` at column col."""
    sub = [' ' * col + first]
    while i < len(rows) and (not _is_content(rows[i]) or _indent(rows[i]) >= col):
        sub.append(rows[i])
        i += 1
    return sub, i


def _parse_seq(rows, i, indent):
    out = []
    while i < len(rows):
        line = rows[i]
        if not _is_content(line):
            i += 1
            continue
        ind = _indent(line)
        text = line[ind:]
        if ind != indent or not _is_dash(text):
            if ind > indent:
                i += 1
                continue
            break
        item = text[1:].lstrip(' ')
        col = ind + len(text) - len(item)
        i += 1
        if not item or item.startswith('#'):
            j = _next_content(rows, i)
            if j < len(rows) and _indent(rows[j]) > indent:
                nind = _indent(rows[j])
                parse = _parse_seq if _is_dash(rows[j][nind:]) else _parse_map
                val, i = parse(rows, j, nind)
                out.append(val)
            else:
                out.append(None)
        elif _is_dash(item):
            sub, i = _sub_block(rows, i, item, col)
            out.append(_parse_seq(sub, 0, col)[0])
        elif _KEY_RE.match(item) and item[0] not in '"\'[{':
            sub, i = _sub_block(rows, i, item, col)
            out.append(_parse_map(sub, 0, col)[0])
        elif _BLOCK_RE.match(item):
            val, i = _block_scalar(rows, i, indent, item)
            out.append(val)
        else:
            item, i = _continued(rows, i, indent, item)
            out.append(_value(item))
    return out, i


def _closes(text):
    try:
        (_quoted if text[0] in '"\'' else _flow)(text, 0)
        return True
    except ValueError:
        return False


def _continued(rows, i, indent, rest):
    """Join the continuation lines of a scalar that spans lines (indented deeper than its key)."""
    if rest[0] in '"\'[{':
        while not _closes(rest) and i < len(rows) and (not rows[i].strip() or _indent(rows[i]) > indent):
            rest = (rest + ' ' + rows[i].strip()).rstrip()
            i += 1
        return rest, i
    while (i < len(rows) and rows[i].strip() and _indent(rows[i]) > indent
           and not rows[i].lstrip().startswith('#')):
        rest = rest + ' ' + rows[i].strip()
        i += 1
    return rest, i


def _block_scalar(rows, i, indent, head):
    """A | (literal) or > (folded) block scalar."""
    body, block_indent = [], None
    while i < len(rows):
        line = rows[i]
        if not line.strip():
            body.append('')
            i += 1
            continue
        ind = _indent(line)
        if ind <= indent or (block_indent is not None and ind < block_indent):
            break
        if block_indent is None:
            block_indent = ind
        body.append(line[block_indent:])
        i += 1
    trailing = 0
    while body and body[-1] == '':
        body.pop()
        trailing += 1
    if head[0] == '>':
        text = ''
        for line in body:
            if not line:
                text += '\n'
            elif text and not text.endswith('\n'):
                text += ' ' + line
            else:
                text += line
    else:
        text = '\n'.join(body)
    if not text or '-' in head[1:3]:
        return text, i
    return text + '\n' * (1 + (trailing if '+' in head[1:3] else 0)), i


def _plain(text):
    s = text.strip()
    if s in ('', '~', 'null', 'Null', 'NULL'):
        return None
    if s in ('true', 'True', 'TRUE'):
        return True
    if s in ('false', 'False', 'FALSE'):
        return False
    if _INT_RE.match(s):
        return int(s)
    if _FLOAT_RE.match(s):
        return float(s)
    return s


def _value(raw):
    """One scalar, quoted string, or inline list or map."""
    s = raw.strip()
    if not s or s.startswith('#'):
        return None
    if s[0] in '"\'[{':
        try:
            val, end = (_quoted if s[0] in '"\'' else _flow)(s, 0)
        except ValueError:
            return s
        tail = s[end:].strip()
        return val if not tail or tail.startswith('#') else s
    return _plain(re.split(r'[ \t]#', s, 1)[0])


def _quoted(s, i):
    """A single- or double-quoted string starting at s[i]: (value, index after it)."""
    quote, i, out = s[i], i + 1, []
    while i < len(s):
        ch = s[i]
        if quote == "'":
            if ch == "'":
                if s[i + 1:i + 2] == "'":
                    out.append("'")
                    i += 2
                    continue
                return ''.join(out), i + 1
        elif ch == '\\' and i + 1 < len(s):
            nxt = s[i + 1]
            if nxt == 'u' and re.match(r'^[0-9a-fA-F]{4}$', s[i + 2:i + 6]):
                out.append(chr(int(s[i + 2:i + 6], 16)))
                i += 6
                continue
            out.append({'n': '\n', 't': '\t', '0': '\0'}.get(nxt, nxt))
            i += 2
            continue
        elif ch == '"':
            return ''.join(out), i + 1
        out.append(ch)
        i += 1
    raise ValueError('unclosed quote')


def _skip_space(s, i):
    while i < len(s) and s[i] in ' \t\n':
        i += 1
    return i


def _flow(s, i):
    """An inline list [a, "b: c"] or map {k: v} starting at s[i]: (value, index after it)."""
    is_map = s[i] == '{'
    close = '}' if is_map else ']'
    out = {} if is_map else []
    i += 1
    while True:
        i = _skip_space(s, i)
        if i >= len(s):
            raise ValueError('unclosed ' + close)
        if s[i] == close:
            return out, i + 1
        if is_map:
            key, i = _flow_item(s, i, ':,' + close, True)
            i = _skip_space(s, i)
            val = None
            if i < len(s) and s[i] == ':':
                val, i = _flow_item(s, i + 1, ',' + close)
            out[str(key)] = val
        else:
            val, i = _flow_item(s, i, ',' + close)
            out.append(val)
        i = _skip_space(s, i)
        if i < len(s) and s[i] == ',':
            i += 1
        elif i < len(s) and s[i] == close:
            return out, i + 1
        else:
            raise ValueError('expected , or ' + close)


def _flow_item(s, i, stops, key=False):
    i = _skip_space(s, i)
    if i < len(s) and s[i] in '[{':
        return _flow(s, i)
    if i < len(s) and s[i] in '"\'':
        return _quoted(s, i)
    j = i
    while j < len(s):
        if s[j] in stops and (s[j] != ':' or j + 1 >= len(s) or s[j + 1] in ' \t,]}'):
            break
        j += 1
    raw = s[i:j]
    return (raw.strip() if key else _plain(raw)), j


class Page(object):
    """A Markdown page: its text, header fields (meta) and where the body starts."""

    def __init__(self, path, text):
        self.path = path
        self.text = text
        self.lines = text.split('\n')
        self.meta, self.body_start, self.header_error = parse_front_matter(text)

    def get(self, key, default=None):
        return (self.meta or {}).get(key, default) if isinstance(self.meta, dict) else default

    def header_lines(self):
        """(line number, text) of each line inside the header."""
        if self.meta is None:
            return []
        end = self.body_start - 1 if not self.header_error else self.body_start
        return [(n + 1, self.lines[n]) for n in range(1, max(end, 1))]


# ---- Markdown helpers ---------------------------------------------------------

_FENCE_OPEN_RE = re.compile(r'^[ \t]*(`{3,}|~{3,})(.*)$')
_FENCE_CLOSE_RE = re.compile(r'^[ \t]*(`{3,}|~{3,})[ \t]*$')
_BLOCK_START_RE = re.compile(r'^[ \t]*(?:[-*+][ \t]|\d+[.)][ \t]|#{1,6}(?:[ \t]|$)|>|\|)')
_BACKTICKS_RE = re.compile(r'`+')


def fenced_lines(lines):
    """For each line, True if it belongs to a fenced code block (fence lines included)."""
    mask, fence = [], None
    for line in lines:
        if fence is None:
            m = _FENCE_OPEN_RE.match(line)
            if m and not (m.group(1)[0] == '`' and '`' in m.group(2)):
                fence = m.group(1)
                mask.append(True)
            else:
                mask.append(False)
        else:
            mask.append(True)
            m = _FENCE_CLOSE_RE.match(line)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
    return mask


def _strip_spans(block):
    runs = list(_BACKTICKS_RE.finditer(block))
    chars = list(block)
    i = 0
    while i < len(runs):
        size = len(runs[i].group(0))
        for j in range(i + 1, len(runs)):
            if len(runs[j].group(0)) == size:
                for k in range(runs[i].start(), runs[j].end()):
                    if chars[k] != '\n':
                        chars[k] = ' '
                i = j
                break
        i += 1
    return ''.join(chars)


def strip_code(text):
    """text with fenced code blocks and inline code spans blanked out (same length, same line numbers)."""
    lines = text.split('\n')
    out, block = [], []

    def flush():
        if block:
            out.extend(_strip_spans('\n'.join(block)).split('\n'))
            del block[:]

    for line, fenced in zip(lines, fenced_lines(lines)):
        if fenced or not line.strip():
            flush()
            out.append(' ' * len(line) if fenced else line)
            continue
        if _BLOCK_START_RE.match(line):
            flush()
        block.append(line)
    flush()
    return '\n'.join(out)


_ATX_RE = re.compile(r'^ {0,3}(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$')
_SETEXT_RE = re.compile(r'^ {0,3}(?:=+|-+)[ \t]*$')
_NOT_PARAGRAPH_RE = re.compile(r'^(?: {4}|[ \t]*(?:[-*+][ \t]|\d+[.)][ \t]|#|>|\||<|$))')
_EXPLICIT_ANCHOR_RE = re.compile(r'<a\s[^>]*?\b(?:id|name)\s*=\s*["\']([^"\']+)["\']', re.I)
_CODE_SPAN_RE = re.compile(r'(`+)(.+?)\1(?!`)')


def _heading_text(s):
    """The rendered text of a heading segment (outside code spans)."""
    s = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', s)
    s = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s)
    s = re.sub(r'\[([^\]]*)\]\[[^\]]*\]', r'\1', s)
    s = re.sub(r'<([A-Za-z][A-Za-z0-9+.-]{1,31}:[^\s<>]*|[^\s<>@]+@[^\s<>@]+)>', r'\1', s)  # autolinks
    s = re.sub(r'</?[A-Za-z][^<>]*>', '', s)
    s = html.unescape(s)
    s = re.sub(r'(?<![^\W_])__(?=\S)(.+?)(?<=\S)__(?![^\W_])', r'\1', s)
    return re.sub(r'(?<![^\W_])_(?=\S)(.+?)(?<=\S)_(?![^\W_])', r'\1', s)


def _slug_char(ch):
    cat = unicodedata.category(ch)
    return ch in ' -' or cat[0] in 'LM' or cat in ('Nd', 'Pc')


def slugify(heading):
    """The anchor GitHub gives a heading: markup dropped, lowercase, every character that is not a
    letter, mark, digit, '_', '-' or space removed (CJK letters stay), each space turned into '-'."""
    parts, pos = [], 0
    for m in _CODE_SPAN_RE.finditer(heading):
        parts.append(_heading_text(heading[pos:m.start()]))
        code = m.group(2)
        if code.startswith(' ') and code.endswith(' ') and code.strip():
            code = code[1:-1]
        parts.append(code)
        pos = m.end()
    parts.append(_heading_text(heading[pos:]))
    text = ''.join(parts).lower()
    return ''.join(ch for ch in text if _slug_char(ch)).replace(' ', '-')


def headings(text):
    """(line number, level, text) of each ATX or setext heading outside code and the header."""
    lines = text.split('\n')
    _, start, _ = parse_front_matter(text)
    fenced = fenced_lines(lines)
    out, prev = [], None
    for i in range(start, len(lines)):
        line = lines[i]
        if fenced[i]:
            prev = None
            continue
        m = _ATX_RE.match(line)
        if m:
            out.append((i + 1, len(m.group(1)), m.group(2) or ''))
            prev = None
            continue
        if prev is not None and _SETEXT_RE.match(line):
            out.append((i, 1 if line.strip()[0] == '=' else 2, prev.strip()))
            prev = None
            continue
        prev = None if _NOT_PARAGRAPH_RE.match(line) else line
    return out


_ANCHOR_CACHE = {}


def anchors_of(text):
    """Every anchor of a page: heading slugs (duplicates get -1, -2 … in order) and <a id/name> anchors."""
    out = set(_EXPLICIT_ANCHOR_RE.findall(strip_code(text)))
    seen = {}
    for _, _, heading in headings(text):
        base = result = slugify(heading)
        while result in seen:
            seen[base] += 1
            result = '%s-%d' % (base, seen[base])
        seen[result] = 0
        out.add(result)
    return out


def anchors(path):
    """anchors_of() for a file, cached until the file changes."""
    st = os.stat(path)
    key = (os.path.abspath(path), st.st_mtime_ns, st.st_size)
    if key not in _ANCHOR_CACHE:
        _ANCHOR_CACHE[key] = anchors_of(read_text(path))
    return _ANCHOR_CACHE[key]


_LINK_DEF_RE = re.compile(r'^ {0,3}\[([^\]^][^\]]*)\]:[ \t]*(<[^>]*>|\S+)')


def iter_links(text, start_line=0):
    """(target, line number, start, end) of each inline link or image and each reference definition.

    Pass text that went through strip_code(), so links inside code are not found. start and end are
    offsets of the target in text (the part between the parentheses, without a title)."""
    offset = 0
    if start_line:
        offset = sum(len(l) + 1 for l in text.split('\n')[:start_line])
    for m in re.finditer(r'\]\(', text):
        i = m.end()
        if m.start() < offset:
            continue
        while i < len(text) and text[i] in ' \t':
            i += 1
        if i < len(text) and text[i] == '<':
            j = text.find('>', i)
            if j == -1 or '\n' in text[i:j]:
                continue
            begin, end = i + 1, j
        else:
            depth, j = 0, i
            while j < len(text) and not text[j].isspace():
                if text[j] == '(':
                    depth += 1
                elif text[j] == ')':
                    if depth == 0:
                        break
                    depth -= 1
                j += 1
            begin, end = i, j
        if end > begin:
            yield text[begin:end], text.count('\n', 0, begin) + 1, begin, end
    pos = 0
    for n, line in enumerate(text.split('\n')):
        if n >= start_line:
            m = _LINK_DEF_RE.match(line)
            if m:
                target = m.group(2)
                begin = pos + m.start(2) + (1 if target.startswith('<') else 0)
                target = target.strip('<>')
                yield target, n + 1, begin, begin + len(target)
        pos += len(line) + 1


_SCHEME_RE = re.compile(r'^[A-Za-z][A-Za-z0-9+.-]*:')


def is_external(target):
    """True for URLs (any scheme: http, https, mailto …), protocol-relative and absolute or ~ paths."""
    return bool(_SCHEME_RE.match(target)) or target.startswith(('/', '~'))


# ---- IDs ----------------------------------------------------------------------

def id_settings(config):
    """(digits, counted {prefix: folder}, named {prefix: folder}) from config ids."""
    ids = config.get('ids') or {}
    return (int(ids.get('digits') or 8), dict(ids.get('counted') or {}), dict(ids.get('named') or {}))


def id_regex(config):
    """A regex for every counted and named ID: prefix + exactly `digits` digits, or prefix-slug."""
    digits, counted, named = id_settings(config)
    parts = []
    if counted:
        parts.append(r'(?<![A-Za-z0-9])(?:%s)\d{%d}(?!\d)' % ('|'.join(map(re.escape, counted)), digits))
    if named:
        parts.append(r'(?<![A-Za-z0-9_-])(?:%s)-[a-z0-9][a-z0-9-]*' % '|'.join(map(re.escape, named)))
    return re.compile('|'.join(parts) if parts else r'(?!x)x')


def expand_id(token, config=None):
    """Chat shorthand to a full counted ID: 'todo24' -> 'TODO00000024'. None if not a counted ID."""
    digits, counted, _ = id_settings(config if config is not None else load_config())
    m = re.match(r'^\s*([A-Za-z]+)0*(\d{1,%d})\s*$' % digits, token or '')
    if not m or m.group(1).upper() not in counted:
        return None
    return '%s%0*d' % (m.group(1).upper(), digits, int(m.group(2)))


# ---- to-dos -------------------------------------------------------------------

def short_title(text, limit=60):
    """An action's short title: its leading [Short title], or the first clause of its text."""
    t = (text or '').strip()
    m = re.match(r'^\[([^\]]+)\]', t)
    if m:
        return m.group(1).strip()
    cut = len(t)
    for pattern in (r'[;:](?=\s|$)', r' — ', r', ', r'\. '):
        found = re.search(pattern, t)
        if found:
            cut = min(cut, found.start())
    t = t[:cut].strip().rstrip('.')
    if len(t) > limit:
        t = t[:limit].rsplit(' ', 1)[0].rstrip(' ,;:') + '…'
    return t


class Record(object):
    """One record line of a to-do: Decision, Done, Reply or Summary."""

    def __init__(self, kind, date, line, raw, an=None, who=None, text='', time=None, malformed=False):
        self.kind, self.date, self.line, self.raw = kind, date, line, raw
        self.an, self.who, self.text, self.time, self.malformed = an, who, text, time, malformed

    def short(self, size=60):
        return self.raw if len(self.raw) <= size else self.raw[:size - 1] + '…'


_RECORD_RE = re.compile(r'^(Decision|Done|Reply|Summary) (\d{4}-\d{2}-\d{2})(?=[ :]|$)')


def parse_record(line, number):
    """A Record for a record line, or None. A Decision line in no known form is marked malformed."""
    m = _RECORD_RE.match(line)
    if not m:
        return None
    kind, day, rest = m.group(1), m.group(2), line[m.end():]
    if kind == 'Decision':
        d = re.match(r'^(?: (A\d+))?:[ \t]?(.*)$', rest)
        if not d:
            return Record(kind, day, number, line, malformed=True)
        return Record(kind, day, number, line, an=d.group(1), text=d.group(2).strip())
    if kind == 'Done':
        d = re.match(r'^ (A\d+)(?!\w)(.*)$', rest)
        if not d:
            return Record(kind, day, number, line, text=rest.strip())
        tail = d.group(2)
        who = re.match(r'^[ \t]+([^\s:]+)', tail)
        text = tail.split(':', 1)[1] if ':' in tail else tail
        return Record(kind, day, number, line, an=d.group(1), who=who.group(1) if who else None,
                      text=text.strip())
    d = re.match(r'^(?: (\d{1,2}:\d{2}(?: ?[+-]\d{2}:?\d{2})?))?[ \t]+([^\s:]+):[ \t]?(.*)$', rest)
    if d:
        return Record(kind, day, number, line, who=d.group(2), text=d.group(3).strip(), time=d.group(1))
    return Record(kind, day, number, line, text=rest.strip())


class Action(object):
    """One action line, with the state derived from the records (docs/schemas.md, Derived state)."""

    def __init__(self, an, kind, doer, text, line):
        self.an, self.kind, self.doer, self.text, self.line = an, kind, doer, text, line
        self.title = short_title(text)
        self.state = 'proposed'
        self.since = None      # date of the record that set the state
        self.approval = None   # the first approval Decision record
        self.done = None       # the first Done record (or the Decision that settled a decide action)
        self.records = []      # every record naming this action, in file order
        self.unread = []       # Decision records on it that start with no allowed phrase

    @property
    def is_open(self):
        return self.state in OPEN_STATES

    def label(self):
        return '%s (%s)' % (self.an, self.title)


_ACTION_RE = re.compile(r'^-[ \t]+(A\d+)[ \t]+·[ \t]+(\S+)[ \t]+·[ \t]+(\S+)[ \t]+·[ \t]+(\S.*?)[ \t]*$')
_HANDOFF_LABEL_RE = re.compile(r'^[ \t]*(?:[-*+][ \t]+)?\*\*(.+?)(?::\*\*|\*\*[ \t]*:)[ \t]*(.*)$')


class Todo(object):
    """A parsed to-do: header, actions with derived states, records, handoff blocks and thread."""

    def __init__(self, path, text, config, rel=None):
        self.path, self.rel, self.config = path, rel or path, config
        self.page = Page(path, text)
        self.meta = self.page.meta if isinstance(self.page.meta, dict) else {}
        kinds = config.get('action_kinds') or {}
        self.internal_kinds = list(kinds.get('internal') or [])
        self.gated_kinds = list(kinds.get('gated') or [])
        self.decided = tuple(p.lower() for p in config.get('decided') or [])
        self.handoff_fields = list(config.get('handoff_fields') or [])
        self.actions = {}             # An -> Action, in order
        self.bad_action_lines = []    # (line, text)
        self.duplicate_actions = []   # (line, An)
        self.records = []             # every Record, in file order
        self.topic_decisions = []     # Decision records with no action
        self.orphan_records = []      # Decision and Done records naming an action that isn't listed
        self.handoffs = {}            # An -> {'line': n, 'fields': {label: text}}
        self.thread = []              # (line, text) under ## Thread
        self._parse()
        self._derive()

    def field(self, name):
        value = self.meta.get(name)
        if value is None or isinstance(value, (list, dict)):
            return None
        return str(value).strip() or None

    id = property(lambda self: self.field('id'))
    role = property(lambda self: self.field('role'))
    title = property(lambda self: self.field('title') or '')
    status = property(lambda self: self.field('status'))

    @property
    def is_open(self):
        return self.status in OPEN_STATUSES

    @property
    def is_development(self):
        return self.role == DEVELOPER_ROLE or any(a.kind in DEVELOPMENT_KINDS for a in self.actions.values())

    def number(self, name):
        """(value, ok) for a numeric header field: (None, True) when not set."""
        value = self.meta.get(name)
        if value is None:
            return None, True
        if isinstance(value, bool):
            return None, False
        try:
            return float(value), True
        except (TypeError, ValueError):
            return None, False

    def links(self):
        return [str(v).strip() for v in as_list(self.meta.get('links')) if str(v).strip()]

    def projects(self):
        return [str(v).strip() for v in as_list(self.meta.get('projects')) if str(v).strip()]

    def open_actions(self):
        return [a for a in self.actions.values() if a.is_open]

    def last_decision_date(self):
        days = [r.date for r in self.records if r.kind == 'Decision' and not r.malformed]
        return max(days) if days else None

    def thread_since_summary(self):
        """Non-blank ## Thread lines after its last Summary line."""
        lines = [(n, t) for n, t in self.thread if t.strip()]
        last = max([k for k, (_, t) in enumerate(lines) if t.startswith('Summary ')] or [-1])
        return lines[last + 1:]

    def _parse(self):
        lines = self.page.lines
        fenced = fenced_lines(lines)
        section, block, label = None, None, None
        for idx in range(self.page.body_start, len(lines)):
            line, n = lines[idx], idx + 1
            if fenced[idx]:
                if section == 'Handoffs' and block is not None and label and line.strip():
                    block['fields'][label] = (block['fields'][label] + ' ' + line.strip()).strip()
                continue
            if re.match(r'^#{1,2}(?:[ \t]|$)', line):
                section = line.lstrip('#').strip() if line.startswith('## ') or line == '##' else None
                block = label = None
                continue
            if section == 'Actions' and re.match(r'^[-*+][ \t]', line):
                self._action_line(line, n)
                continue
            if section == 'Handoffs':
                heading = re.match(r'^###[ \t]+(A\d+)\b', line)
                if heading:
                    block = self.handoffs.setdefault(heading.group(1), {'line': n, 'fields': {}})
                    label = None
                    continue
                if block is None or line.startswith('#'):
                    continue
                m = _HANDOFF_LABEL_RE.match(line)
                if m and m.group(1).strip() in self.handoff_fields:
                    label = m.group(1).strip()
                    block['fields'][label] = m.group(2).strip()
                elif label and line.strip():
                    block['fields'][label] = (block['fields'][label] + ' ' + line.strip()).strip()
                continue
            if section == 'Thread':
                self.thread.append((n, line))
            record = parse_record(line, n)
            if record is not None:
                self.records.append(record)

    def _action_line(self, line, n):
        m = _ACTION_RE.match(line)
        if not m:
            self.bad_action_lines.append((n, line))
            return
        an = m.group(1)
        if an in self.actions:
            self.duplicate_actions.append((n, an))
            return
        self.actions[an] = Action(an, m.group(2), m.group(3), m.group(4), n)

    def _derive(self):
        for rec in self.records:
            if rec.malformed or rec.kind not in ('Decision', 'Done'):
                continue
            if rec.an is None:
                if rec.kind == 'Decision':
                    self.topic_decisions.append(rec)
                continue
            a = self.actions.get(rec.an)
            if a is None:
                self.orphan_records.append(rec)
                continue
            a.records.append(rec)
            low = rec.text.lower()
            if rec.kind == 'Done':
                a.done = a.done or rec
                a.state, a.since = 'done', rec.date
            elif low.startswith(APPROVED):
                a.approval = a.approval or rec
                if a.state != 'done':
                    a.state, a.since = 'approved', rec.date
            elif low.startswith(DROPPED) or SUPERSEDED_RE.match(rec.text):
                if a.state != 'done':
                    a.state, a.since = 'dropped', rec.date
            elif a.kind == 'decide' and self.decided and low.startswith(self.decided):
                a.done = a.done or rec
                a.state, a.since = 'done', rec.date
            else:
                a.unread.append(rec)
        if self.status == 'rejected':
            for a in self.actions.values():
                if a.is_open:
                    a.state = 'dropped'


def parse_todo(path, config=None, rel=None, text=None):
    """A Todo for the file at path."""
    return Todo(path, read_text(path) if text is None else text,
                config if config is not None else load_config(), rel)


# ---- the repository -------------------------------------------------------------

class Skill(object):
    def __init__(self, name, folder, path, page, prefix):
        self.name, self.folder, self.path, self.page = name, folder, path, page
        meta = page.get('metadata') if page is not None else None
        self.meta = meta if isinstance(meta, dict) else {}
        self.is_role = str(self.meta.get('kind') or '') == 'role'
        own = name[len(prefix) + 1:] if prefix and name.startswith(prefix + '-') else name
        self.role = str(self.meta.get('role') or own)


class Repo(object):
    """One repository: its root, its config and its pages, each read once."""

    def __init__(self, root=None, config=None):
        self.root = os.path.abspath(root or ROOT)
        self.config = config if config is not None else load_config(self.root)
        self._text, self._pages, self._todos, self._skills, self._md = {}, {}, None, None, None

    def path(self, rel):
        return os.path.join(self.root, *[p for p in rel.replace('\\', '/').split('/') if p])

    def rel(self, path):
        full = os.path.abspath(path)
        if full != self.root and not full.startswith(self.root + os.sep):
            return path
        return os.path.relpath(full, self.root).replace(os.sep, '/')

    def text(self, path):
        key = os.path.abspath(path)
        if key not in self._text:
            self._text[key] = read_text(key)
        return self._text[key]

    def page(self, path):
        key = os.path.abspath(path)
        if key not in self._pages:
            self._pages[key] = Page(key, self.text(key))
        return self._pages[key]

    def md_files(self):
        if self._md is None:
            self._md = md_files(self.root)
        return self._md

    def setting(self, name):
        return self.config.get(name)

    def limit(self, name):
        """A number from config limits, or None when it is not set (its check is then skipped)."""
        return (self.config.get('limits') or {}).get(name)

    def todo_dir(self):
        return norm_dir(id_settings(self.config)[1].get(TODO_PREFIX) or '.agents/todos/')

    def todo_paths(self):
        base = self.path(self.todo_dir())
        if not os.path.isdir(base):
            return []
        return [os.path.join(base, f) for f in sorted(os.listdir(base))
                if f.lower().endswith('.md') and f != 'README.md'
                and os.path.isfile(os.path.join(base, f)) and not os.path.islink(os.path.join(base, f))]

    def todo(self, path):
        return Todo(os.path.abspath(path), self.text(path), self.config, self.rel(path))

    def todos(self):
        if self._todos is None:
            self._todos = [self.todo(p) for p in self.todo_paths()]
        return self._todos

    def skills(self):
        if self._skills is None:
            prefix = str(self.config.get('skill_prefix') or '')
            base, out = self.path(SKILLS_DIR), []
            if os.path.isdir(base):
                for name in sorted(os.listdir(base)):
                    folder = os.path.join(base, name)
                    if name.startswith('.') or not os.path.isdir(folder):
                        continue
                    path = os.path.join(folder, 'SKILL.md')
                    page = self.page(path) if os.path.isfile(path) else None
                    out.append(Skill(name, folder, path, page, prefix))
            self._skills = out
        return self._skills

    def role_ids(self):
        return [s.role for s in self.skills() if s.is_role]

    def role_titles(self):
        return {s.role: str(s.meta.get('title') or s.role) for s in self.skills() if s.is_role}

    def known_roles(self):
        return set(self.role_ids()) | set(str(r) for r in self.config.get('retired_roles') or [])


def known_roles(root=None):
    """Role ids of the skills whose metadata.kind is role, plus config retired_roles."""
    return Repo(root).known_roles()
