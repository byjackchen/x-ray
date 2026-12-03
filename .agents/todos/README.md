# To-dos

One file per topic: `TODO<8 digits>-<slug>.md`. A topic is one outcome that can be marked done, with all its actions and its thread. Format: [docs/schemas.md](../../docs/schemas.md#to-do). Commands: [AGENTS.md](../../AGENTS.md#to-do-commands). Template: [docs/templates/todo.md](../../docs/templates/todo.md).

- Before creating one: `python3 .agents/tools/todo_find.py "<subject words>"`. Add to a matching topic instead of opening a new one.
- New ID: `python3 .agents/tools/next_id.py TODO`, right before you write the file.
- What waits on the maintainer: `python3 .agents/tools/todo_list.py`.

There is no hand-kept index: the tools list the topics from the files.
