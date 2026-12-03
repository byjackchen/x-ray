#!/usr/bin/env python3
"""Tests for the tools in .agents/tools/ (unittest, standard library only).

Usage:
    python3 .agents/tools/test_tools.py          run every test
    python3 .agents/tools/test_tools.py -v       name each test as it runs

Each test builds a throwaway repository in a temporary folder (a config.json, one role skill and an
AGENTS.md that names it), copies the tools into it and runs them there: nothing in this repository is
read or changed. The git test is skipped when git is missing. Email addresses and home paths used as
test input are built at run time, so this file passes check.py's contact check itself.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402
import common  # noqa: E402
import todo_find  # noqa: E402
import todo_list  # noqa: E402

TOOLS = ('common.py', 'check.py', 'next_id.py', 'todo_find.py', 'todo_list.py', 'archive.py')
TODAY = datetime.date.today()

CONFIG = {
    'skill_prefix': 'xray',
    'ids': {'digits': 8,
            'counted': {'TODO': '.agents/todos/', 'IDEA': 'discovery/'},
            'named': {'PROJ': 'portfolio/projects/', 'DOCS': 'portfolio/docs/', 'TOOL': 'coe/tooling/'}},
    'history': ['.agents/notes/', 'snapshots/'],
    'skip': ['docs/templates/'],
    'retired_roles': [],
    'action_kinds': {'internal': ['decide', 'research', 'plan', 'edit', 'change', 'patch', 'handoff',
                                  'tracker-write', 'wiki-write'],
                     'gated': ['message', 'meeting', 'publish', 'install', 'release']},
    'decided': ['decided by the maintainer', 'decided with the maintainer', 'changed by the maintainer',
                'confirmed by the maintainer'],
    'handoff_fields': ['Repo', 'Goal', 'Context', 'Steps and constraints', 'Done when', 'Verify', 'Report back'],
    'limits': {'open_todos': 20, 'thread_lines': 40, 'thread_chars': 15000, 'note_age_days': 45,
               'proposal_age_days': 14, 'approved_idle_days': 7, 'one_batch_ai_hours': 16,
               'archive_after_days': 14},
    'tracker_item_url': None,
}

ROLE_SKILL = '''
---
name: xray-developer
description: "Act as the Developer: implement changes in a product repo the maintainer names."
metadata:
  kind: role
  role: developer
  title: Developer
  section: delivery
  owns: "delivery/development/"
  cadence: "On request"
---
# Developer
'''

AGENTS = '''
# Rules

| Role | Start as |
|---|---|
| Developer | `/xray-developer` |
'''

TOPIC = '''
---
kind: todo
id: TODO00000001
role: developer
title: "Export button"
priority: medium
status: accepted
created: <created>
due: null
projects: [shop]
replied: null
links: [../../AGENTS.md]
estimate_ai_hours: 4
actual_ai_hours: null
---
# Export button

Why the topic exists, and what done means.

## Actions

- A1 · plan · developer · [Size and plan] Size the change in AI hours.
- A2 · edit · developer · Build the button; then test it.
- A3 · release · developer · [Ship to production] Deploy the verified commit.
- A4 · decide · maintainer · [Pick the format] CSV or JSON.
- A5 · handoff · developer · [Fix the API] Change the API in its own repo.

## Handoffs

### A5 · api: Fix the API

**Repo:** the api remote, ~/code/api, branch main
**Goal:** The API returns the export.
**Context:** [the rules](../../AGENTS.md)
**Steps and constraints:** One small change.
**Done when:** The endpoint answers.
**Verify:**
```
make test
```
**Report back:** The commit.

## Thread

Reply <d> 10:00 developer: Searched with todo_find.py "export": no match. New topic.
Decision <d>: accepted by the maintainer.
Done <d> A1 developer: sized at 4 AI hours.
Decision <d> A3: approved by the maintainer ("ship it").
Decision <d> A4: decided by the maintainer: CSV.
'''


def day(offset):
    return (TODAY + datetime.timedelta(days=offset)).isoformat()


def topic(**replace):
    """The valid topic, with <d> and <created> filled and any text replaced (old=new pairs)."""
    text = TOPIC.lstrip('\n').replace('<d>', day(-1)).replace('<created>', day(-2))
    for old, new in replace.get('pairs', []):
        assert old in text, old
        text = text.replace(old, new)
    return text


def note(role='developer', body='Works under TODO00000001.', header_role=None):
    return '---\nkind: note\nrole: %s\n---\n# What happened\n\n%s\n' % (header_role or role, body)


class Scratch(object):
    """A throwaway repository with the tools copied in."""

    def __init__(self, config=None):
        self.root = os.path.realpath(tempfile.mkdtemp(prefix='tools-test-'))
        self.config = json.loads(json.dumps(config or CONFIG))
        self.write('.agents/config.json', json.dumps(self.config, indent=1))
        self.write('.agents/skills/xray-developer/SKILL.md', ROLE_SKILL)
        self.write('AGENTS.md', AGENTS)
        os.makedirs(self.path('.agents/tools'))
        for name in TOOLS:
            shutil.copy(os.path.join(HERE, name), self.path('.agents/tools/' + name))

    def path(self, rel):
        return os.path.join(self.root, *rel.split('/'))

    def write(self, rel, text):
        path = self.path(rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(textwrap.dedent(text).lstrip('\n'))

    def read(self, rel):
        with open(self.path(rel), encoding='utf-8') as f:
            return f.read()

    def repo(self):
        return common.Repo(self.root)

    def check(self):
        return check.run(self.repo())

    def run(self, tool, *args, **kw):
        return subprocess.run([sys.executable, '-B', self.path('.agents/tools/' + tool)] + list(args),
                              cwd=self.root, capture_output=True, text=True, env=kw.get('env'))

    def remove(self):
        shutil.rmtree(self.root, ignore_errors=True)


class Base(unittest.TestCase):
    def setUp(self):
        self.s = Scratch()

    def tearDown(self):
        self.s.remove()

    def topic_report(self, text, name='TODO00000001-export-button.md'):
        """check.py's to-do findings for one topic written into the scratch queue."""
        self.s.write('.agents/todos/' + name, text)
        repo = self.s.repo()
        report = check.Report()
        queue = {t.id: t for t in repo.todos() if t.id}
        check.check_topic(repo, report, repo.todo(self.s.path('.agents/todos/' + name)), queue, TODAY)
        return report

    def assertFound(self, needle, messages):
        self.assertTrue(any(needle in m for m in messages), '%r not in:\n%s' % (needle, '\n'.join(messages)))

    def assertNotFound(self, needle, messages):
        self.assertFalse(any(needle in m for m in messages), '%r found in:\n%s' % (needle, '\n'.join(messages)))


class FrontMatterTest(unittest.TestCase):
    def test_scalars(self):
        meta, start, error = common.parse_front_matter(textwrap.dedent('''\
            ---
            title: "Fix: the thing"
            single: 'it''s'
            count: 3
            hours: 2.5
            yes: true
            no: false
            empty:
            nothing: null
            tilde: ~
            created: 2026-12-03
            plain: value # a comment
            folded: >-
              one
              two
            literal: |
              a
              b
            ---
            # Body
            '''))
        self.assertIsNone(error)
        self.assertEqual(start, 19)
        self.assertEqual(meta['title'], 'Fix: the thing')
        self.assertEqual(meta['single'], "it's")
        self.assertEqual((meta['count'], meta['hours'], meta['yes'], meta['no']), (3, 2.5, True, False))
        self.assertEqual((meta['empty'], meta['nothing'], meta['tilde']), (None, None, None))
        self.assertEqual(meta['created'], '2026-12-03')
        self.assertEqual(meta['plain'], 'value')
        self.assertEqual(meta['folded'], 'one two')
        self.assertEqual(meta['literal'], 'a\nb\n')

    def test_lists_and_maps(self):
        meta, _, error = common.parse_front_matter(textwrap.dedent('''\
            ---
            links: [a.md, "b: c, d", 'e', https://example.com/x#y]
            empty: []
            block:
              - one
              - "two: three"
            flush:
            - x
            - y
            metadata:
              kind: role
              owns: "a/, b/"
            repos:
              - remote: null
                path: ~/code/api
                integration_branch: main
              - path: ~/code/web
            signals: [{url: https://example.com/a, date: 2026-01-02}]
            ---
            '''))
        self.assertIsNone(error)
        self.assertEqual(meta['links'], ['a.md', 'b: c, d', 'e', 'https://example.com/x#y'])
        self.assertEqual(meta['empty'], [])
        self.assertEqual(meta['block'], ['one', 'two: three'])
        self.assertEqual(meta['flush'], ['x', 'y'])
        self.assertEqual(meta['metadata'], {'kind': 'role', 'owns': 'a/, b/'})
        self.assertEqual(meta['repos'], [{'remote': None, 'path': '~/code/api', 'integration_branch': 'main'},
                                         {'path': '~/code/web'}])
        self.assertEqual(meta['signals'], [{'url': 'https://example.com/a', 'date': '2026-01-02'}])

    def test_no_header_and_unclosed_header(self):
        self.assertEqual(common.parse_front_matter('# Title\n')[0], None)
        meta, _, error = common.parse_front_matter('---\ntitle: x\n# Body\n')
        self.assertIn('never closes', error)


class HelpersTest(unittest.TestCase):
    def test_strip_code_keeps_lines(self):
        text = 'a `TODO00000001` b\n```\nTODO00000002\n```\nc ``x ` y`` d'
        out = common.strip_code(text)
        self.assertEqual(len(out), len(text))
        self.assertEqual(out.count('\n'), text.count('\n'))
        self.assertNotIn('TODO', out)
        self.assertTrue(out.startswith('a ') and out.endswith(' d'))

    def test_slugify(self):
        self.assertEqual(common.slugify('Setup and `check.py`'), 'setup-and-checkpy')
        self.assertEqual(common.slugify('安装 · 配置（第一步）'), '安装--配置第一步')
        self.assertEqual(common.slugify('[Links](x.md) & *more*: 2.0'), 'links--more-20')
        self.assertEqual(common.slugify('snake_case and _emphasis_'), 'snake_case-and-emphasis')
        self.assertEqual(common.slugify('a < b > c, <b>bold</b>'), 'a--b--c-bold')
        self.assertEqual(common.slugify('See <https://example.com/x>'), 'see-httpsexamplecomx')
        names = common.anchors_of('# A\n## A\n## A\n```\n# Not a heading\n```\n<a id="here"></a>\nSetext\n---\n')
        self.assertEqual(names, {'a', 'a-1', 'a-2', 'here', 'setext'})

    def test_expand_id_and_short_title(self):
        self.assertEqual(common.expand_id('todo24', CONFIG), 'TODO00000024')
        self.assertEqual(common.expand_id('TODO00000024', CONFIG), 'TODO00000024')
        self.assertEqual(common.expand_id('Idea7', CONFIG), 'IDEA00000007')
        self.assertIsNone(common.expand_id('proj7', CONFIG))
        self.assertIsNone(common.expand_id('todo123456789', CONFIG))
        self.assertEqual(common.short_title('[Ship it] Deploy the build.'), 'Ship it')
        self.assertEqual(common.short_title('Deploy the build; then verify it'), 'Deploy the build')
        self.assertEqual(common.short_title('Run at 10:30, then verify'), 'Run at 10:30')
        self.assertTrue(common.short_title('word ' * 30).endswith('…'))


class DerivedStateTest(unittest.TestCase):
    def states(self, text):
        t = common.Todo('x.md', text, CONFIG)
        return {an: a.state for an, a in t.actions.items()}

    def test_states_from_records(self):
        self.assertEqual(self.states(topic()), {'A1': 'done', 'A2': 'proposed', 'A3': 'approved', 'A4': 'done',
                                                'A5': 'proposed'})

    def test_drop_supersede_and_reject(self):
        text = topic(pairs=[('- A5 ·', '- A6 · release · developer · [Ship again] Deploy the fix.\n- A5 ·')])
        text += 'Decision %s A2: dropped by the maintainer. Reason: not needed.\n' % day(0)
        text += 'Decision %s A3: superseded by A6.\n' % day(0)
        states = self.states(text)
        self.assertEqual((states['A2'], states['A3'], states['A6']), ('dropped', 'dropped', 'proposed'))
        rejected = self.states(topic(pairs=[('status: accepted', 'status: rejected')]))
        self.assertEqual(rejected, {'A1': 'done', 'A2': 'dropped', 'A3': 'dropped', 'A4': 'done', 'A5': 'dropped'})

    def test_internal_action_of_accepted_topic_stays_proposed(self):
        t = common.Todo('x.md', topic(), CONFIG)
        self.assertEqual(t.actions['A2'].state, 'proposed')
        self.assertEqual(t.actions['A2'].title, 'Build the button')
        self.assertEqual(t.actions['A3'].approval.date, day(-1))


class TodoCheckTest(Base):
    def test_valid_topic_passes(self):
        report = self.topic_report(topic())
        self.assertEqual(report.errors, [])
        self.assertEqual(report.warnings, [])
        self.s.write('.agents/todos/TODO00000001-export-button.md', topic())
        full = self.s.check()
        self.assertEqual((full.errors, full.warnings), ([], []))
        result = self.s.run('check.py')
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.strip().splitlines()[-1], 'errors: 0   warnings: 0')

    def test_bad_action_line(self):
        report = self.topic_report(topic(pairs=[('- A2 · edit · developer ·', '- A2 - edit - developer -')]))
        self.assertFound('is not "- An · kind · doer · text"', report.errors)

    def test_unknown_kind_and_doer(self):
        report = self.topic_report(topic(pairs=[('A2 · edit · developer', 'A2 · deploy · devops')]))
        self.assertFound('A2 has unknown kind "deploy"', report.errors)
        self.assertFound('A2 doer "devops" is not a role id or maintainer', report.errors)

    def test_gated_release_done_without_approval(self):
        text = topic(pairs=[('Decision <d> A3: approved by the maintainer ("ship it").\n'.replace('<d>', day(-1)), '')])
        report = self.topic_report(text + 'Done %s A3 developer: deployed.\n' % day(0))
        self.assertFound('A3 (Ship to production) is a gated action (release) done without an earlier', report.errors)
        late = topic() .replace('Decision %s A3' % day(-1), 'Decision %s A3' % day(0))
        late = late.replace('Done %s A1' % day(-1), 'Done %s A3 developer: deployed.\nDone %s A1' % (day(-1), day(-1)))
        self.assertFound('is a gated action (release) done without an earlier', self.topic_report(late).errors)

    def test_done_topic_with_open_action(self):
        text = topic(pairs=[('status: accepted', 'status: done'), ('actual_ai_hours: null', 'actual_ai_hours: 5')])
        report = self.topic_report(text + 'Decision %s: done by developer. Proof: shipped.\n' % day(0))
        self.assertFound('status is done but A2 (Build the button), A3 (Ship to production), A5 (Fix the API) are '
                         'still open', report.errors)

    def test_handoff_missing_field_and_done_by_another(self):
        text = topic(pairs=[('**Goal:** The API returns the export.\n', '')])
        report = self.topic_report(text + 'Done %s A5 linter: merged.\n' % day(0))
        self.assertFound('handoff A5 is missing **Goal:**', report.errors)
        self.assertFound('only its doer (developer) or the maintainer records it done, not linter', report.errors)
        no_block = topic(pairs=[('### A5 · api: Fix the API', '### Other')])
        self.assertFound('A5 (Fix the API) is a handoff with no "### A5', self.topic_report(no_block).errors)

    def test_development_topic_without_estimate(self):
        report = self.topic_report(topic(pairs=[('estimate_ai_hours: 4', 'estimate_ai_hours: null')]))
        self.assertFound('needs estimate_ai_hours while it is open', report.errors)

    def test_records_and_header_rules(self):
        text = topic(pairs=[('status: accepted', 'status: merged'), ('created: ', 'merged_into: null\ncreated: ')])
        text += 'Decision %s A2: fine by me.\n' % day(0)
        text += 'Decision %s A2: superseded by A3.\n' % day(0)
        text += 'Done %s A9 developer: something.\n' % day(0)
        text += 'Done %s developer: something else.\n' % day(0)
        text += 'Decision %s A1 A2: approved by the maintainer.\n' % day(0)
        report = self.topic_report(text)
        self.assertFound('starts with none of the phrases', report.errors)
        self.assertFound('only a release action can be superseded', report.errors)
        self.assertFound('names A9, which is not listed under ## Actions', report.errors)
        self.assertFound('write one Decision line per action', report.errors)
        self.assertFound('status is merged but merged_into is not set', report.errors)
        self.assertFound('names no action', report.warnings)
        missing = self.topic_report('---\nkind: todo\nid: TODO00000001\nstatus: open\n---\n# X\n')
        self.assertFound('the header is missing role, title, created', missing.errors)
        self.assertFound('status "open" is unknown', missing.errors)

    def test_warnings(self):
        text = topic(pairs=[('status: accepted', 'status: proposed'), ('due: null', 'due: %s' % day(-1)),
                            ('replied: null', 'replied: %s' % day(-1)),
                            ('created: %s' % day(-2), 'created: %s' % day(-30))])
        text = text.replace('Decision %s A3' % day(-1), 'Decision %s A3' % day(-10))
        report = self.topic_report(text)
        self.assertEqual(report.errors, [])
        for needle in ('proposed 30 days ago', 'past its due date', 'replied is set',
                       'A3 (Ship to production) was approved on'):
            self.assertFound(needle, report.warnings)
        long_thread = topic() + ''.join('Reply %s 10:%02d developer: note %d.\n' % (day(0), i, i) for i in range(41))
        self.assertFound('since its last Summary line', self.topic_report(long_thread).warnings)


class RepoCheckTest(Base):
    def test_duplicate_and_undefined_ids(self):
        self.s.write('.agents/todos/TODO00000001-export-button.md', topic())
        self.s.write('.agents/todos/TODO00000001-copy.md', topic())
        self.s.write('docs/page.md', '# Page\n\nSee TODO00000077 and `TODO00000088`.\n\n```\nTODO00000099\n```\n')
        self.s.write('docs/templates/x.md', '# Template\n\nTODO00000066\n')
        self.s.write('.agents/notes/%s-1000-developer-old.md' % day(-1), note(body='About TODO00000055.'))
        self.s.write('portfolio/projects/PROJ-shop.md', '---\nkind: project\nid: PROJ-shop\n---\n# Shop\n')
        self.s.write('portfolio/projects/PROJ-web.md', '---\nkind: project\nid: PROJ-Web\n---\n# Web\n')
        errors = self.s.check().errors
        self.assertFound('TODO00000001 is defined in more than one file', errors)
        self.assertFound('docs/page.md:3: TODO00000077 is referenced but defined nowhere', errors)
        self.assertFound('id "PROJ-Web" is not a valid ID', errors)
        for quiet in ('TODO00000088', 'TODO00000099', 'TODO00000066', 'TODO00000055', 'PROJ-shop'):
            self.assertNotFound(quiet + ' is referenced', errors)

    def test_links_and_anchors(self):
        self.s.write('docs/guide.md', '# Guide\n\n## 安装 · 配置（第一步）\n\n## Setup\n\n## Setup\n')
        self.s.write('docs/index.md', '\n'.join([
            '---', 'links: [guide.md, nothere3.md]', '---', '# Index', '<a id="local"></a>',
            '[ok](guide.md#安装--配置第一步) [dup](guide.md#setup-1) [self](#local) [up](../AGENTS.md)',
            '[encoded](guide.md#%E5%AE%89%E8%A3%85--%E9%85%8D%E7%BD%AE%E7%AC%AC%E4%B8%80%E6%AD%A5)',
            '[web](https://example.com/x) [folder](../docs/) `[code](nothere2.md)`',
            '[bad anchor](guide.md#配置)', '[missing](nothere.md "a title")', '[case](Guide.md)',
            '[out](../../elsewhere.md)', '']))
        errors = self.s.check().errors
        self.assertFound('docs/index.md:9: broken anchor guide.md#配置', errors)
        self.assertFound('docs/index.md:10: broken link nothere.md', errors)
        self.assertFound('docs/index.md:11: broken link Guide.md', errors)
        self.assertFound('leads out of the repository', errors)
        self.assertFound('in front-matter links, broken link nothere3.md', errors)
        broken = [e for e in errors if 'docs/index.md' in e]
        self.assertEqual(len(broken), 5, '\n'.join(broken))

    def test_notes(self):
        stamp = day(-1) + '-1000'
        self.s.write('.agents/notes/%s-developer-good.md' % stamp, note())
        self.s.write('.agents/notes/%s-linter-wrong.md' % stamp, note())
        self.s.write('.agents/notes/%s-main-plain.md' % stamp, note(role='main', body='No topic named.'))
        self.s.write('.agents/notes/%s-ghost-x.md' % stamp, note(role='ghost'))
        self.s.write('.agents/notes/badname.md', note())
        report = self.s.check()
        self.assertFound('-linter-wrong.md: its name does not carry its header role "developer"', report.errors)
        self.assertFound('role "ghost" is not a known role', report.errors)
        self.assertFound('badname.md: a note is named YYYY-MM-DD-HHMM-<role>-<slug>.md', report.errors)
        self.assertFound('-main-plain.md: names no TODO ID', report.warnings)
        self.assertNotFound('developer-good.md', report.errors + report.warnings)

    def test_skills_and_jobs(self):
        self.s.write('.agents/skills/xray-helper/SKILL.md', '---\nname: xray-other\ndescription: Use when: always\n---\n')
        self.s.write('.agents/skills/xray-tester/SKILL.md', ROLE_SKILL.replace('developer', 'tester'))
        self.s.write('.agents/skills/loose/SKILL.md', '---\nname: loose\ndescription: "A loose skill."\n---\n')
        os.makedirs(self.s.path('.agents/skills/xray-empty'))
        self.s.write('.agents/jobs/nightly.md', '---\nkind: job\nrole: developer\ntask_id: daily\nstatus: on\n---\n# Job\n')
        report = self.s.check()
        self.assertFound('name is "xray-other": it must be the folder name, xray-helper', report.errors)
        self.assertFound('contains ": " but is not quoted', report.errors)
        self.assertFound('role tester is not listed in AGENTS.md as /xray-tester', report.errors)
        self.assertFound('skill names start with "xray-"', report.errors)
        self.assertFound('xray-empty: is a skill folder without SKILL.md', report.errors)
        self.assertFound('skill xray-helper is not mentioned in AGENTS.md', report.warnings)
        for needle in ('task_id is "daily"', 'status "on" is unknown', 'has no ## Instructions section'):
            self.assertFound(needle, report.errors)

    def test_contact_details(self):
        address = 'someone' + '@' + 'corp.net'
        home = '/' + 'Users' + '/someone/code'
        allowed = 'noreply' + '@' + 'corp.net and ' + 'git' + '@' + 'host.net:org/repo and x' + '@' + 'example.com'
        self.s.write('docs/people.md', '# People\n\nMail %s.\n%s\nCode in %s.\nCode in %s. <!-- contact-ok: fixture -->\n'
                     % (address, allowed, home, home))
        self.s.write('notes.txt', 'path %s\n' % home.replace('Users', 'home'))
        errors = self.s.check().errors
        self.assertFound('docs/people.md:3: has an email address', errors)
        self.assertFound('docs/people.md:5: has an absolute home path', errors)
        self.assertFound('notes.txt:1: has an absolute home path', errors)
        self.assertNotFound('people.md:4', errors)
        self.assertNotFound('people.md:6', errors)
        self.assertNotFound(address, errors)

    def test_todo_mode_and_exit_code(self):
        self.s.write('docs/bad.md', '[x](missing.md)\n')
        self.assertEqual(self.s.run('check.py').returncode, 1)
        self.s.write('scratch.md', topic(pairs=[('· edit ·', '· deploy ·')]))
        result = self.s.run('check.py', '--todo', 'scratch.md')
        self.assertEqual(result.returncode, 1)
        self.assertIn('[ERROR] scratch.md:', result.stdout)
        self.assertNotIn('docs/bad.md', result.stdout)


class NextIdTest(Base):
    @unittest.skipUnless(shutil.which('git'), 'git is missing')
    def test_counts_every_branch(self):
        mail = 't' + '@' + 'example.com'
        env = dict(os.environ, HOME=self.s.root, GIT_CONFIG_NOSYSTEM='1', GIT_AUTHOR_NAME='t',
                   GIT_AUTHOR_EMAIL=mail, GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL=mail)

        def git(*args):
            subprocess.run(['git', '-c', 'commit.gpgsign=false', '-c', 'init.defaultBranch=main'] + list(args),
                           cwd=self.s.root, env=env, check=True, capture_output=True)

        git('init', '-q')
        self.s.write('.agents/todos/TODO00000003-one.md', topic(pairs=[('TODO00000001', 'TODO00000003')]))
        git('add', '-A')
        git('commit', '-q', '-m', 'one')
        git('checkout', '-q', '-b', 'side')
        self.s.write('.agents/todos/TODO00000009-two.md', topic(pairs=[('TODO00000001', 'TODO00000009')]))
        git('add', '-A')
        git('commit', '-q', '-m', 'two')
        git('checkout', '-q', 'main')
        self.assertFalse(os.path.exists(self.s.path('.agents/todos/TODO00000009-two.md')))
        self.assertEqual(self.s.run('next_id.py', 'todo', env=env).stdout.strip(), 'TODO00000010')
        self.s.write('.agents/todos/TODO00000012-three.md', topic(pairs=[('TODO00000001', 'TODO00000012')]))
        self.assertEqual(self.s.run('next_id.py', 'TODO', env=env).stdout.strip(), 'TODO00000013')
        self.assertEqual(self.s.run('next_id.py', 'IDEA', env=env).stdout.strip(), 'IDEA00000001')
        self.assertEqual(self.s.run('next_id.py', 'PROJ', env=env).returncode, 2)
        git('worktree', 'add', '-q', '-b', 'wt', 'wt-side')
        self.s.write('wt-side/.agents/todos/TODO00000020-four.md', topic(pairs=[('TODO00000001', 'TODO00000020')]))
        self.assertEqual(self.s.run('next_id.py', 'TODO', env=env).stdout.strip(), 'TODO00000021')


class TodoListTest(Base):
    def test_groups(self):
        self.s.write('.agents/todos/TODO00000001-export-button.md', topic())
        self.s.write('.agents/todos/TODO00000002-newsletter.md', '\n'.join([
            '---', 'kind: todo', 'id: TODO00000002', 'role: developer', 'title: Newsletter', 'status: proposed',
            'created: %s' % day(-1), '---', '# Newsletter', '', '## Actions', '',
            '- A1 · message · developer · [Send the newsletter] Send it to the list.', '', '## Thread', '']))
        self.s.write('.agents/todos/TODO00000003-access.md', '\n'.join([
            '---', 'kind: todo', 'id: TODO00000003', 'role: developer', 'title: Access', 'status: accepted',
            'created: %s' % day(-20), 'estimate_ai_hours: 2', '---', '# Access', '', '## Actions', '',
            '- A1 · patch · developer · [Allow the tracker server] Apply the patch file.',
            '- A2 · release · developer · [Ship it] Deploy.',
            '- A3 · decide · maintainer · [Pick a host] Pick the host for the service.', '', '## Thread', '',
            'Decision %s: accepted by the maintainer.' % day(-20),
            'Decision %s A2: approved by the maintainer ("go").' % day(-10), '']))
        self.s.write('.agents/todos/TODO00000004-finished.md', '\n'.join([
            '---', 'kind: todo', 'id: TODO00000004', 'role: developer', 'title: Finished', 'status: accepted',
            'created: %s' % day(-3), 'replied: %s' % day(-1), '---', '# Finished', '', '## Actions', '',
            '- A1 · edit · developer · [Write the page] Write it.', '', '## Thread', '',
            'Decision %s: accepted by the maintainer.' % day(-3), 'Done %s A1 developer: written.' % day(-2), '']))
        groups = dict(todo_list.build(self.s.repo()))
        waiting = [i['text'] + ' -> ' + i['do'] for i in groups['Waiting on you']]
        self.assertEqual(sorted(waiting), sorted([
            'TODO00000002 [proposed] (developer) Newsletter -> accept or reject',
            'TODO00000002 A1 (Send the newsletter) · message · developer -> approve',
            'TODO00000003 A1 (Allow the tracker server) · patch · developer -> apply the patch',
            'TODO00000003 A3 (Pick a host) · decide · maintainer -> decide']))
        self.assertEqual([i['id'] for i in groups['Owner owes a reply']], ['TODO00000004'])
        self.assertEqual([i['id'] for i in groups['Ready to close']], ['TODO00000004'])
        self.assertEqual([i['text'] for i in groups['Stuck']],
                         ['TODO00000003 A2 (Ship it) · release · developer'])
        self.assertEqual([i['id'] for i in groups['In progress']], ['TODO00000001', 'TODO00000003'])
        text = self.s.run('todo_list.py').stdout
        self.assertIn('Waiting on you (4)', text)
        self.assertIn('TODO00000003 A2 (Ship it) · release · developer, approved %s (10 days)' % day(-10), text)
        data = json.loads(self.s.run('todo_list.py', '--json').stdout)
        self.assertEqual([g['count'] for g in data], [4, 1, 1, 1, 2])


class TodoFindTest(Base):
    def test_signals(self):
        self.s.write('.agents/todos/TODO00000001-export-button.md', topic())
        self.s.write('.agents/todos/TODO00000002-other.md', topic(pairs=[
            ('TODO00000001', 'TODO00000002'), ('"Export button"', '"Login page"'), ('[shop]', '[web]'),
            ('[../../AGENTS.md]', '[../../AGENTS.md, ../../README.md, https://tracker.example.com/item/98765]')]))
        rows = todo_find.find(self.s.repo(), 'export buttons')
        self.assertEqual([t.id for _, t, _ in rows], ['TODO00000001'])
        self.assertEqual(rows[0][2], {'words': ['button', 'export']})
        rows = todo_find.find(self.s.repo(), todos=['todo2'], trackers=['98765'], projects=['web'])
        self.assertEqual(rows[0][2], {'named': ['TODO00000002'], 'tracker': ['98765'], 'project': ['web']})
        rows = todo_find.find(self.s.repo(), links=['AGENTS.md'])
        self.assertEqual([(t.id, hits) for _, t, hits in rows], [('TODO00000001', {'link': ['AGENTS.md']}),
                                                                 ('TODO00000002', {'link': ['AGENTS.md']})])
        self.assertEqual(todo_find.find(self.s.repo(), links=['README.md']), [])
        os.chdir(self.s.root)
        try:
            self.assertEqual(len(todo_find.find(self.s.repo(), links=['./AGENTS.md#rules'])), 2)
        finally:
            os.chdir(HERE)
        out = self.s.run('todo_find.py', 'nothing like this').stdout
        self.assertIn('No matching topic', out)
        self.assertIn('next_id.py', out)


class ArchiveTest(Base):
    def test_moves_note_and_fixes_links(self):
        old = '.agents/notes/2026-01-15-1000-developer-old.md'
        new = '.agents/notes/2026-02-20-0900-developer-new.md'
        self.s.write(old, '\n'.join([
            '---', 'kind: note', 'role: developer', 'links: [../todos/TODO00000001-export-button.md]', '---',
            '# What happened', '', 'See [the topic](../todos/TODO00000001-export-button.md) and [later](%s).'
            % os.path.basename(new), '']))
        self.s.write(new, note())
        self.s.write('.agents/todos/TODO00000001-export-button.md', topic(pairs=[
            ('links: [../../AGENTS.md]', 'links: [../../AGENTS.md, ../notes/%s]' % os.path.basename(old)),
            ('Why the topic exists', 'See [the note](../notes/%s#what-happened) and `../notes/%s`. Why the topic exists'
             % (os.path.basename(old), os.path.basename(old)))]))
        before = self.s.read('.agents/todos/TODO00000001-export-button.md')
        dry = self.s.run('archive.py', '--dry-run', '--today', '2026-03-01')
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertIn('move %s -> .agents/notes/archive/2026-01/' % old, dry.stdout)
        self.assertTrue(os.path.exists(self.s.path(old)))
        self.assertEqual(self.s.read('.agents/todos/TODO00000001-export-button.md'), before)
        result = self.s.run('archive.py', '--today', '2026-03-01')
        self.assertEqual(result.returncode, 0, result.stderr)
        moved = '.agents/notes/archive/2026-01/2026-01-15-1000-developer-old.md'
        self.assertFalse(os.path.exists(self.s.path(old)))
        self.assertTrue(os.path.exists(self.s.path(new)))
        body = self.s.read(moved)
        self.assertIn('links: [../../../todos/TODO00000001-export-button.md]', body)
        self.assertIn('(../../../todos/TODO00000001-export-button.md)', body)
        self.assertIn('[later](../../%s)' % os.path.basename(new), body)
        todo_text = self.s.read('.agents/todos/TODO00000001-export-button.md')
        self.assertIn('(../notes/archive/2026-01/2026-01-15-1000-developer-old.md#what-happened)', todo_text)
        self.assertIn('../notes/archive/2026-01/2026-01-15-1000-developer-old.md]', todo_text)
        self.assertIn('`../notes/2026-01-15-1000-developer-old.md`', todo_text)
        digest = self.s.read('.agents/notes/digests/2026-01.md')
        for needle in ('kind: digest', 'month: "2026-01"', 'notes: 1', 'summary: pending', '## Summary', '## Notes',
                       '](../archive/2026-01/2026-01-15-1000-developer-old.md): What happened'):
            self.assertIn(needle, digest)
        self.assertEqual([e for e in self.s.check().errors if 'broken' in e], [])
        again = self.s.run('archive.py', '--today', '2026-03-01')
        self.assertIn('nothing to move', again.stdout)
        self.assertEqual(self.s.read('.agents/todos/TODO00000001-export-button.md'), todo_text)


class RepoBriefTest(unittest.TestCase):
    """repo_brief.py lists a product repo's guides, parent and nested guides, skills, memory and entry points."""

    def setUp(self):
        self.home = os.path.realpath(tempfile.mkdtemp(prefix='brief-home-'))
        self.ws = os.path.join(self.home, 'code', 'team')
        self.repo = os.path.join(self.ws, 'shop-api')
        self.sibling = os.path.join(self.ws, 'jobs-repo')
        files = {
            os.path.join(self.ws, 'AGENTS.md'): 'Workspace rules. Environments: [envs](docs/environments.md).\n',
            os.path.join(self.ws, 'docs', 'environments.md'): '# Environments\n',
            os.path.join(self.ws, '.agents', 'skills', 'shared-jobs', 'SKILL.md'):
                '---\nname: shared-jobs\ndescription: Run the shared job host through its pipeline.\n---\n',
            os.path.join(self.ws, 'other', 'AGENTS.md'): 'The jobs-repo jobs run on the shared host.\n',
            os.path.join(self.repo, 'AGENTS.md'): '# Repo rules\n',
            os.path.join(self.repo, 'CLAUDE.md'): 'Always merge with --no-ff.\n',
            os.path.join(self.repo, 'api', 'AGENTS.md'): '# API rules\n',
            os.path.join(self.repo, '.claude', 'skills', 'dev-access', 'SKILL.md'):
                '---\nname: dev-access\ndescription: "Reach the dev environment through the tunnel."\n---\n',
            os.path.join(self.repo, 'Makefile'): 'test:\n\ttrue\n',
            os.path.join(self.home, '.claude', 'projects', re.sub(r'[^A-Za-z0-9]', '-', self.repo), 'memory',
                         'MEMORY.md'): '- one memory\n',
            os.path.join(self.sibling, 'README.md'): 'No guide here.\n',
        }
        for path, text in files.items():
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def brief(self, *args):
        return subprocess.run([sys.executable, '-B', os.path.join(HERE, 'repo_brief.py')] + list(args),
                              capture_output=True, text=True, env=dict(os.environ, HOME=self.home))

    def test_lists_every_source(self):
        out = self.brief(self.repo, '--touch', 'api')
        self.assertEqual(out.returncode, 0, out.stderr)
        for needle in ('~/code/team/shop-api/AGENTS.md',
                       'CLAUDE.md is a separate file',
                       '~/code/team/AGENTS.md',
                       '~/code/team/docs/environments.md',
                       'api/AGENTS.md  <- in a folder you will touch',
                       'dev-access/SKILL.md: Reach the dev environment through the tunnel.',
                       'shared-jobs/SKILL.md: Run the shared job host',
                       'memory: 1 file (start with MEMORY.md)',
                       'Makefile'):
            self.assertIn(needle, out.stdout)
        self.assertNotIn(self.home, out.stdout)

    def test_repo_without_a_guide_finds_the_guides_that_name_it(self):
        out = self.brief(self.sibling)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn('none found in ~/code/team/jobs-repo', out.stdout)
        self.assertIn('~/code/team/other/AGENTS.md', out.stdout)

    def test_missing_folder(self):
        out = self.brief(os.path.join(self.home, 'nowhere'))
        self.assertEqual(out.returncode, 2)
        self.assertIn('is not a folder', out.stdout)


if __name__ == '__main__':
    unittest.main()
