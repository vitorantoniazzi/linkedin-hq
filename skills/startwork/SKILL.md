---
name: startwork
description: Morning routine of LinkedIn HQ. The orchestrator runs the agents in order, each using what the previous one found, and hands over the day's decisions. Use for /startwork, start my LinkedIn day, or a scheduled morning run.
---
Read `${CLAUDE_PLUGIN_ROOT}/references/operating.md` first. `HQ` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hq.py"`.

# Startwork

1. `HQ publish --due`, then `HQ next`. If setup blocks everything, go to `linkedin-hq:setup`.
2. Unless this is a scheduled run, ask once: any new comments or messages to paste? If so, launch `linkedin-hq:concierge` first.
3. Work through the `next` entries that belong to agents:
   - launch independent ones together, for example `ghostwriter`, `topic-scout` and `reference-scout`;
   - entries with `skill: xray` need the user's material: use `linkedin-hq:xray` if they are here, otherwise leave them for later;
   - run `HQ next` again after each round. People found unlock invitations; topics unlock posts. Stop when only `you` entries remain or after 4 rounds. Launch each agent and id pair once.
4. Ask the `QUESTION:`s that came back.
5. Hand over in up to 10 lines: people waiting for an answer, what is hot in the field, posts, people to meet, what was not done and why. Then ask what to decide first, with the items as options. The panel is `HQ serve`, at http://localhost:4517.

Do not pad the day. "Nothing worth posting today" is a good result.
