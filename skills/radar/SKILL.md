---
name: radar
description: Finds what is relevant right now in the user's field - news, studies, debates, with source and date - and turns the best into posts. Use for trending topics, what is happening in my area, relevant subjects, or news to comment on.
---
Read `${CLAUDE_PLUGIN_ROOT}/references/operating.md` first. `HQ` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hq.py"`.

# Radar

1. Run `HQ status`. If the user gave a subject, use it. Otherwise ask in one call, both multiSelect: which subjects (their topic and x-ray themes as options) and which angles (news and studies, debates, what references are saying, or all, recommended).
2. Launch `linkedin-hq:topic-scout` with the answers.
3. Show up to 5: the topic, what happened with date and link, and the angle they could defend. Say which one you would pick and why.
4. Ask what to do: write about one now (`linkedin-hq:post` with that idea), keep them in the bank, or discard some (`HQ drop-idea`).

Before writing on news, get the user's own opinion. The news is the excuse; their view is the post.
