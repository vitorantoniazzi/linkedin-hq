# Developing LinkedIn HQ

Asked to install the plugin for someone? That is [INSTALL.md](INSTALL.md), not this file.

This repository is a Claude Code plugin. Try it with `claude --plugin-dir .`; test it with `python3 -m unittest discover -s tests`.

- `scripts/core.py` holds state and rules; `flow.py` decides who works next (`next_steps`) and what each agent receives (`context`); `xray.py`, `publish.py`, `panel.py`, `hook.py` do what their names say. Standard library only, Python 3.9+.
- **A limit that matters goes in code**, with a test. Instructions in Markdown are for judgement.
- **Agents never talk to each other.** To connect two of them, store the result in the HQ and hand it over in `flow.context`.
- Text people see goes through `t(pt, en)` in Python and `T(pt, en)` in the panel. Both languages, always.
- Nothing may send messages, invitations, comments or reactions.
- **Nobody's data ships.** The repository holds the structure only: questions, flow, rules, panel. Each person fills in their own through the first interview, so everyone starts the same. `python3 -m unittest` refuses e-mails, home paths, tokens, HQ data files, and the name or profile of whoever runs it. Run it before every push.
- After a change: raise the version in `plugin.json`, add a line to `CHANGELOG.md`, test, push, and update the installed plugin.
- User data lives in `~/linkedin-hq` (`HQ_HOME`), never in this repository. Use `scripts/demo.py` for screenshots.
- Do not add a `bin/` folder: claude.ai refuses plugins that have one.
