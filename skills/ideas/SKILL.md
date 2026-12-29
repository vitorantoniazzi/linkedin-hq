---
name: ideas
description: Suggests LinkedIn topics from the user's own profile, stories, readers' questions, radar and results, in the order of their taste, previews them before writing, and turns the chosen ones into a weekly plan. Use for post ideas, what to post, preview an idea, editorial calendar or content plan.
---
Read `${CLAUDE_PLUGIN_ROOT}/references/operating.md` first. `HQ` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hq.py"`.

# Ideas

Called with `preview I#`? Go straight to "Preview".

1. Run `HQ status`. Fewer than 5 `ideas`: launch `linkedin-hq:ghostwriter` to refill, and `linkedin-hq:topic-scout` if there is nothing recent from the radar.
2. Show up to 6, **in the order `HQ status` gives**, which follows what the user has been choosing: the claim, `because` (why it is there), where it came from. An idea with `outside` is there on purpose, for a change. `taste.learning` true: say in a few words that you are still learning.
3. Ask which they like (multiSelect) and what to do with the others: keep for later (`HQ keep-idea <I#>`), change (`HQ edit-idea <I#> --title/--angle/--pillar/--notes`) or discard. When they discard, ask why in one tap, since it teaches the order: not my subject, wrong angle, already covered, old news. `HQ drop-idea <I#> --reason topic|angle|covered|old|none`. If none fits, ask what has been on their mind at work this week; that answer is usually the best post.
4. **One chosen:** make its preview. **Several:** offer a week plan. Ask once for what they share (language, audience, tone, goal), suggest days, and mix themes and formats. Then one `HQ job` per idea with `--when <date>` and the raw material for each, and launch the ghostwriter for all.

Suggest a pace the user can keep. Two good posts a week beat five empty ones.

## Preview

A preview shows where the post would go, before any post exists. It never enters the decision queue. Write it yourself, here, without launching an agent.

1. `HQ context ghostwriter`. Find the idea by its id in `previews_wanted` or `ideas`. `asked` is the change the user typed in the panel for this text: do it. Discarded, or already a post: say so and stop.
2. Write, in their voice and in the content language (or the one they asked for): **opening**, the first one or two lines as they would appear; **angle**, the position in one sentence; **points**, 2 to 6 short lines, in order, saying what each part brings and which story or source it uses. Only facts from memory, the idea or its source. A point that needs a case or opinion they have not told: write it as what you will ask ("your case of ...").
3. Save it as plain text, not JSON:
   ```
   HQ preview <I#> --lang <pt|en> --body-file - <<'END'
   Opening: ...
   Angle: ...
   - first point
   - second point
   END
   ```
   Fix right `warnings`.
4. Show it in the chat too, with the source and its date, and ask: create the post (`linkedin-hq:post <I#>`), another angle, shorter, the other language, keep for later. For a change, do step 2 again with it. In the panel it is already on the idea.
