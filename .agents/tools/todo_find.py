#!/usr/bin/env python3
"""Find the to-do topic a new action belongs to, before creating a new to-do. Read only.

Usage:
    python3 .agents/tools/todo_find.py "<subject words>" [--project SLUG] [--link PATH]
        [--tracker ID] [--todo ID] [--all] [--limit 12]

Ranks open topics (proposed, accepted) and topics closed in the last 14 days (by their last
Decision line); --all adds older ones. Signals, strongest first:
    named     the topic is the --todo given, or its text names it
    tracker   the --tracker ID appears in its links or its text
    link      it shares a links: entry with --link (hub pages excluded: README.md files, notes,
              other to-dos, snapshots and the other history paths in .agents/config.json)
    project   it shares a project with --project
    words     subject words in its title or file name (plurals folded); alone, they must cover at
              least half of the subject
Prints "TODO… [status] (role) title — signals", best first. With no match it says to create a
new topic with next_id.py. --todo takes chat shorthand (todo24) as well as full IDs.
"""
import argparse
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

RECENT_DAYS = 14
WEIGHTS = {'named': 10, 'tracker': 6, 'link': 5, 'project': 2, 'words': 1}
STOP_WORDS = set('a an and are as at be by for from in into is it its no not of on or the this that to via '
                 'was with'.split())


def fold(word):
    """A simple plural fold: entries -> entry, boxes -> box, tests -> test."""
    if len(word) > 4 and word.endswith('ies'):
        return word[:-3] + 'y'
    if len(word) > 4 and word.endswith(('sses', 'xes', 'ches', 'shes')):
        return word[:-2]
    if len(word) > 3 and word.endswith('s') and not word.endswith(('ss', 'us', 'is')):
        return word[:-1]
    return word


def words(text):
    return {fold(w) for w in re.findall(r'[^\W_]+', (text or '').lower()) if len(w) > 1 and w not in STOP_WORDS}


def hub(rel, repo):
    """True for pages many topics link to: sharing one is no sign of the same subject."""
    if rel.rsplit('/', 1)[-1] == 'README.md':
        return True
    return common.under(rel, list(repo.setting('history') or []) + [repo.todo_dir()])


def repo_link(repo, base_dir, link):
    """A link as a repo-relative path (anchors dropped), or the URL as written; None for a hub page."""
    link = link.strip()
    if not link:
        return None
    if re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', link):
        return link.rstrip('/')
    full = os.path.normpath(os.path.join(base_dir, link.split('#', 1)[0]))
    rel = repo.rel(full)
    return None if hub(rel, repo) else rel


def given_link(repo, link):
    """--link as a repo-relative path: relative to the repository root, or to the current folder when the
    path exists only there."""
    if re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', link):
        return link.rstrip('/')
    path = link.split('#', 1)[0]
    in_root = repo.path(path)
    if os.path.isabs(path) or (not os.path.exists(in_root) and os.path.exists(path)):
        in_root = os.path.abspath(path)
    rel = repo.rel(in_root)
    return None if hub(rel, repo) else rel


def last_date(t):
    return t.last_decision_date() or t.field('created') or '0000-00-00'


def find(repo, subject='', projects=(), links=(), trackers=(), todos=(), everything=False, today=None):
    """[(score, topic, {signal: [matches]})], best first."""
    today = today or datetime.date.today()
    since = (today - datetime.timedelta(days=RECENT_DAYS)).isoformat()
    q_words = words(subject)
    q_links = {x for x in (given_link(repo, l) for l in links) if x}
    q_todos = {common.expand_id(x, repo.config) or x.strip().upper() for x in todos}
    q_projects = set(projects)
    id_re = common.id_regex(repo.config)
    rows = []
    for t in repo.todos():
        if not t.is_open and not everything and last_date(t) < since:
            continue
        text = t.page.text
        hits = {}
        named = q_todos & ({t.id} | set(id_re.findall(text)))
        if named:
            hits['named'] = sorted(named)
        found = [x for x in trackers if re.search(r'(?<![A-Za-z0-9])%s(?![A-Za-z0-9])' % re.escape(x), text)]
        if found:
            hits['tracker'] = found
        base = os.path.dirname(t.path)
        shared = q_links & {x for x in (repo_link(repo, base, l) for l in t.links()) if x}
        if shared:
            hits['link'] = sorted(shared)
        common_projects = q_projects & set(t.projects())
        if common_projects:
            hits['project'] = sorted(common_projects)
        slug = re.sub(r'^[A-Z]+\d+-', '', os.path.basename(t.path)[:-3])
        matched = q_words & (words(t.title) | words(slug.replace('-', ' ')))
        if matched:
            if set(hits) == set() and len(matched) * 2 < len(q_words):
                matched = set()
            else:
                hits['words'] = sorted(matched)
        score = sum(WEIGHTS[k] * (len(v) if k == 'words' else 1) for k, v in hits.items())
        if score:
            rows.append((score, t, hits))
    rows.sort(key=lambda r: (not r[1].is_open, -r[0], r[1].id or r[1].rel))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('subject', nargs='?', default='', help='words naming the subject')
    parser.add_argument('--project', action='append', default=[], metavar='SLUG')
    parser.add_argument('--link', action='append', default=[], metavar='PATH')
    parser.add_argument('--tracker', action='append', default=[], metavar='ID')
    parser.add_argument('--todo', action='append', default=[], metavar='ID')
    parser.add_argument('--all', action='store_true', help='also older closed topics')
    parser.add_argument('--limit', type=int, default=12)
    args = parser.parse_args(argv)
    if not (args.subject.strip() or args.project or args.link or args.tracker or args.todo):
        parser.error('give subject words, or --project, --link, --tracker or --todo')
    repo = common.Repo()
    rows = find(repo, args.subject, args.project, args.link, args.tracker, args.todo, args.all)
    if not rows:
        print('No matching topic. Create a new one with the ID from `python3 .agents/tools/next_id.py %s`, '
              'and say in its first Reply line what you searched.' % common.TODO_PREFIX)
        return 0
    for score, t, hits in rows[:max(args.limit, 1)]:
        signals = '; '.join('%s: %s' % (k, ', '.join(v)) for k, v in hits.items())
        print('%s [%s] (%s) %s — %s (score %d)' % (t.id or t.rel, t.status, t.role, t.title, signals, score))
    if len(rows) > args.limit:
        print('… %d more; raise --limit to see them' % (len(rows) - args.limit))
    return 0


if __name__ == '__main__':
    sys.exit(main())
