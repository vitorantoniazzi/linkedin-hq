---
name: post
description: Creates a LinkedIn post by interviewing the user first - topic, language, audience, tone, goal, format - then writes it in their voice, reviews it and offers to schedule. Use whenever the user wants to write, draft, improve or publish a post.
---
Read `${CLAUDE_PLUGIN_ROOT}/references/operating.md` first. `HQ` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hq.py"`.

# Post

**1. Topic.** Run `HQ status`. Called with a queue id (`Q#`)? Launch `linkedin-hq:ghostwriter` for that item and go to step 5. Called with an idea id (`I#`)? That is the topic; if it has a `preview`, the user has seen it: follow its opening, angle and points, put them in the notes, and ask only what is missing. If the user gave a topic or a draft, use it. Otherwise ask, offering the 3 best new `ideas` (label: the title; description: why, and which agent brought it; radar topics carry a source and a date).

**2. The questions.** One AskUserQuestion call with these four, skipping what the user already said. The first option is the one used last time, or the best guess, marked as recommended:
1. **Language:** Portuguese or English. If `content_lang` in the config is `pt` or `en`, do not ask: use it and say so in a few words. If the user asks for the other language here, follow it, and ask once if it should be the new default (`HQ config content_lang=<pt|en|ask>`).
2. **Audience** (multiSelect): 2 to 4 concrete readers from the audience ("data directors at banks", not "professionals").
3. **Tone** (multiSelect): offer 4 that suit this topic, such as direct, storytelling, technical, provocative, warm, light.
4. **Goal** (multiSelect): authority, conversation, new connections, or teaching.

**3. The raw material.** One more question, about this topic only: the real case, number or opinion behind it. Offer matching stories from memory. This is what makes the post theirs, so do not skip it unless memory already has it. Also ask the format (text, carousel, video, poll) if the topic suits more than one.

**4. Record and write.** `HQ job --lang .. --audience .. --tone .. --goal .. --topic .. [--idea I#] [--format ..] --notes "<raw material and position>"`, then launch `linkedin-hq:ghostwriter` with the job id. An existing draft goes into the notes, with "improve this, keep what is theirs".

**5. Review together.** Show the whole post and any `warnings`. Ask: approve (recommended if clean), change something, see it in the other language, or try another opening. For the other language: `HQ translate <Q#> <pt|en>`, then relaunch the ghostwriter if the item is in `changes`. Both versions are kept. For changes asked here, relaunch the ghostwriter with the request in their words; it saves with `HQ revise <Q#> --note "..."`, and you show the text that is in the panel. For another opening, offer 3 first lines.

**6. Publishing.** After approval ask: publish now, schedule, or copy and post by hand. Suggest a time from their own results when there are enough; otherwise say it is a guess.
- `can_publish` true: `HQ publish <Q#>`, or `HQ schedule <Q#> --at YYYY-MM-DDTHH:MM`. A scheduled post goes out while the panel is open, or at the next routine after its time.
- `can_publish` false: hand over the text to copy. Scheduling still works as a reminder. When they have posted it: `HQ sent <Q#> --url <link>`. Ask for the link, because the comments on it bring new people to the network.

Images, carousels, videos and polls are posted by hand: the automatic route sends text only.

End by offering one natural next step, such as a second idea on the same theme.
