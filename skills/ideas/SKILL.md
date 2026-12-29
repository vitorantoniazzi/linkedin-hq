---
name: ideas
description: Suggests LinkedIn topics from the user's own profile, stories, readers' questions, radar and results, and turns the chosen ones into a weekly plan. Use for post ideas, what to post, editorial calendar or content plan.
---
Read `${CLAUDE_PLUGIN_ROOT}/references/operating.md` first. `HQ` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hq.py"`.

# Ideas

1. Run `HQ status`. Fewer than 5 new ideas: launch `linkedin-hq:ghostwriter` to refill, and `linkedin-hq:topic-scout` if there is nothing recent from the radar.
2. Show up to 6, grouped by theme: the claim, why it fits now, where it came from. Mark your favourite and say why.
3. Ask which they like (multiSelect) and which to discard: `HQ drop-idea <I#>`. If none fits, ask what has been on their mind at work this week; that answer is usually the best post.
4. **One chosen:** go to `linkedin-hq:post` with it.
   **Several:** offer a week plan. Ask once for what they share (language, audience, tone, goal), suggest days, and mix themes and formats. Then one `HQ job` per idea with `--when <date>` and the raw material for each, and launch the ghostwriter for all.

Suggest a pace the user can keep. Two good posts a week beat five empty ones.
