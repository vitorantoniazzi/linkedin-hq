---
name: handoff
description: Evening routine of LinkedIn HQ. Records what was sent and what came back, learns from the user's edits and prepares tomorrow. Use for /handoff, close my LinkedIn day, or to enter post numbers, comments and new connections.
---
Read `${CLAUDE_PLUGIN_ROOT}/references/operating.md` first. `HQ` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hq.py"`.

# Handoff

Run `HQ status`, then ask only about what is open:

1. **Sent.** List the `approved` items (multiSelect): which went out? `HQ sent <Q#>`; for a post also `--url <link>`.
2. **Came back.** For posts not yet answered, ask them to paste the comments, and launch `linkedin-hq:concierge` with the text and post id. No comments: `HQ post <P#> --answered`. Which invitations were accepted? `HQ stage <N#> connected`.
3. **Numbers.** Once a week: `HQ network --connections N --followers N` (both are on their profile). For posts over 3 days old without them: `HQ post <P#> --impressions N --reactions N --comments N`.
4. **Learn.** `HQ report --days 1` lists `edited_by_you`. Compare draft and final with `HQ context ghostwriter` (`your_edits`). If a pattern shows, propose one voice rule and, only on a yes, `HQ memory voice --append`.
5. **Week.** If `HQ next` lists `growth-analyst`, launch it.
6. **Tomorrow.** In up to 5 lines: done, open, first thing tomorrow.
