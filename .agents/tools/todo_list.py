#!/usr/bin/env python3
"""The to-do overview: what waits on the maintainer, what is owed, ready, stuck or in progress. Read only.

Usage:
    python3 .agents/tools/todo_list.py                  every group
    python3 .agents/tools/todo_list.py --role ROLE      topics that role owns, and actions it does
    python3 .agents/tools/todo_list.py --json           the same groups as JSON

Groups, each with a count:
    Waiting on you      proposed topics (accept or reject); gated actions not yet approved (approve);
                        open decide actions of the maintainer (decide); open patch actions (apply the patch)
    Owner owes a reply  topics with replied set
    Ready to close      accepted topics with actions, none of them open
    Stuck               approved actions with no Done line after limits.approved_idle_days days
    In progress         accepted topics with open actions, by owning role
Every action is named with its short title: TODO00000012 A3 (Ship to production) · release · developer.
States are derived from the records as check.py derives them (docs/schemas.md, Derived state).
"""
import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402


def topic_label(t):
    return '%s [%s] (%s) %s' % (t.id or t.rel, t.status, t.role, t.title)


def action_label(t, a):
    return '%s %s (%s) · %s · %s' % (t.id or t.rel, a.an, a.title, a.kind, a.doer)


def topic_item(t, do, extra=None):
    item = {'id': t.id, 'file': t.rel, 'status': t.status, 'role': t.role, 'title': t.title,
            'text': topic_label(t), 'do': do}
    item.update(extra or {})
    return item


def action_item(t, a, do, extra=None):
    item = {'id': t.id, 'file': t.rel, 'status': t.status, 'role': t.role, 'title': t.title,
            'action': a.an, 'action_title': a.title, 'kind': a.kind, 'doer': a.doer, 'state': a.state,
            'text': action_label(t, a), 'do': do}
    item.update(extra or {})
    return item


def build(repo, role=None, today=None):
    """[(group name, [item])] in display order."""
    today = today or datetime.date.today()
    gated = set((repo.setting('action_kinds') or {}).get('gated') or [])
    idle = repo.limit('approved_idle_days')
    waiting, replies, ready, stuck, progress = [], [], [], [], []
    for t in repo.todos():
        mine = role is None or t.role == role

        def ours(a):
            return mine or a.doer == role

        if t.field('replied') is not None and mine:
            replies.append(topic_item(t, 'the owner answers with a Reply line and sets replied: null',
                                      {'replied': t.field('replied')}))
        if not t.is_open:
            continue
        if t.status == 'proposed' and mine:
            waiting.append(topic_item(t, 'accept or reject'))
        for a in t.open_actions():
            if not ours(a):
                continue
            if a.kind in gated and a.state == 'proposed':
                waiting.append(action_item(t, a, 'approve'))
            elif a.kind == 'decide' and a.doer == common.MAINTAINER:
                waiting.append(action_item(t, a, 'decide'))
            elif a.kind == 'patch':
                waiting.append(action_item(t, a, 'apply the patch'))
            since = common.as_date(a.since) if a.state == 'approved' else None
            if since and idle is not None and (today - since).days > idle:
                stuck.append(action_item(t, a, 'do it, or say in the thread what blocks it',
                                         {'approved': a.since, 'days': (today - since).days}))
        if t.status != 'accepted':
            continue
        open_actions = [a for a in t.open_actions() if ours(a)]
        if mine and t.actions and not t.open_actions():
            ready.append(topic_item(t, 'the owner closes it: status done and a Decision line with the proof'))
        elif open_actions:
            progress.append(topic_item(t, 'run its open actions', {
                'actions': [{'action': a.an, 'action_title': a.title, 'kind': a.kind, 'doer': a.doer,
                             'state': a.state} for a in open_actions]}))
    return [('Waiting on you', waiting), ('Owner owes a reply', replies), ('Ready to close', ready),
            ('Stuck', stuck), ('In progress', progress)]


def render(groups):
    out = []
    for name, items in groups:
        out.append('%s (%d)' % (name, len(items)))
        if not items:
            out.append('  (none)')
        if name == 'In progress':
            by_role = {}
            for item in items:
                by_role.setdefault(item['role'] or 'no role', []).append(item)
            for role in sorted(by_role):
                out.append('  %s (%d)' % (role, len(by_role[role])))
                for item in by_role[role]:
                    out.append('    %s %s' % (item['id'] or item['file'], item['title']))
                    for a in item['actions']:
                        out.append('      %s (%s) · %s · %s%s' % (a['action'], a['action_title'], a['kind'], a['doer'],
                                                                ', approved' if a['state'] == 'approved' else ''))
        else:
            for item in items:
                extra = ''
                if 'replied' in item:
                    extra = ', replied %s' % item['replied']
                elif 'approved' in item:
                    extra = ', approved %s (%d days)' % (item['approved'], item['days'])
                out.append('  %s%s -> %s' % (item['text'], extra, item['do']))
        out.append('')
    return '\n'.join(out).rstrip() + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--role', help='only topics this role owns and actions it does')
    parser.add_argument('--json', action='store_true', help='print JSON')
    args = parser.parse_args(argv)
    repo = common.Repo()
    if args.role and args.role not in repo.known_roles() | {common.MAINTAINER}:
        print('todo_list.py: unknown role %s: use one of %s'
              % (args.role, ', '.join(sorted(repo.known_roles() | {common.MAINTAINER}))), file=sys.stderr)
        return 2
    groups = build(repo, args.role)
    if args.json:
        print(json.dumps([{'group': name, 'count': len(items), 'items': items} for name, items in groups],
                         ensure_ascii=False, indent=1))
    else:
        sys.stdout.write(render(groups))
    return 0


if __name__ == '__main__':
    sys.exit(main())
