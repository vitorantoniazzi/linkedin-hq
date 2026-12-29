---
name: setup
description: First-run interview of LinkedIn HQ - language (Portuguese or English), who you are, positioning, who you want to reach, your voice, stories, LinkedIn connection and automations. Use right after installing, when setup is missing, or to redo one of these.
---
Read `${CLAUDE_PLUGIN_ROOT}/references/operating.md` first. `HQ` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hq.py"`.

# Setup

Run `HQ status`. Do only what `missing_setup` lists, in this order, or the single step the user asked for. **Save every answer as soon as it arrives, before asking the next question**: the panel is open beside the chat and shows it within a second. Mid-step: `HQ memory <step> --partial --body-file -` with just that answer (it adds to what is there and leaves the step open). When the step ends, save the complete text as the step says, which replaces the notes and ticks the step. Let them tick more than one answer wherever answers can coexist (see "Asking" in operating.md). Keep it light: one step per message. Every message ends with the next question, until the last step: an answer such as "Portuguese" is a reply to this interview, to be stored with `HQ`, never in your own memory or in a CLAUDE.md.

**1. Language.** The first question, asked in Portuguese, before any other text: "Em que idioma vamos conversar?" with options **Português** (first, the default) and **English**. Then `HQ config lang=<pt|en>` and continue in that language.

Right after: "In which language do you publish?" with **always Portuguese**, **always English** or **ask me at every post**. Say that they can tell ideas in one language and get the post in the other. `HQ config content_lang=<pt|en|ask>`.

**Then open the panel, before the next question**: steps 1 and 2 of the skill `linkedin-hq:panel`, without asking. Say in one line that it fills in by itself with every answer. Skip this if the panel is already beside the chat or if they came to redo a single step.

**2. Profile.** Ask how they want you to get to know them. Two options, and neither needs a LinkedIn connection:
- **Open it in my browser** (recommended): with Claude in Chrome, under the rule "The user's own profile in the browser" of operating.md. No link needed.
- **I fill it in myself**: they answer 3 short questions (what you do, for whom, what you are proud of), paste their headline and About, or send the data export from https://www.linkedin.com/mypreferences/d/download-my-data (`HQ import <file.zip>`). Whatever is easiest for them.

After reading in the browser, go through this list and tell them, item by item, what was seen and what was not: photo, banner, headline, About, Featured, experience, education, certifications, skills, recommendations, recent posts with numbers. Open "show all" pages for what was cut. Save what is still missing under a last heading, "Não visto" (or "Not seen"), so the panel shows it.

Do not offer to read the profile from its link: LinkedIn hides it from visitors who are not signed in. If they send a link anyway, keep it as `profile_url` and use one of the two ways.

Show in 3 lines what you understood and let them correct it. In the profile text, keep `- Título: ...` (or `- Headline: ...`) and the followers as "1.234 seguidores", and put posts in a table with the columns subject, impressions and reactions: the panel draws from them. Then save with `HQ config name=... profile_url=...` and `HQ memory profile --body-file -`. Never fill a gap with a guess.

**3. Positioning.** Ask, offering options drawn from the profile: the subject they want to be a reference in; for whom; what they see or do differently from others in it; the goals (be a reference, grow the network, share knowledge, career). Subject, for whom and goals are multiSelect; if they tick several subjects, ask which one comes first. Write it back in one sentence, "I help <whom> with <subject>, from <angle>", adjust until they agree, and save, with that sentence on its own line starting `**Frase:**` (or `**Sentence:**`), with `HQ memory positioning --body-file -` and `HQ config topic=... goal=...`.

**4. Audience.** Propose 3 or 4 groups based on the profile (multiSelect) and let them correct: who should read them, and who they want in their network (references, peers). Ask what these people struggle with (multiSelect, plus their own words), and anyone they prefer not to approach. Save with `HQ memory audience`, groups first, one per line as "- group: detail": roles, sectors, countries and languages, what they care about, references the user already admires, exclusions.

**5. Voice.** Ask for 3 posts or messages they wrote. If posts were imported, offer to use those. Extract rhythm, openings, words they use, words they would never use, emoji, formatting, plus 3 real lines. Show it in 5 lines, adjust, save with `HQ memory voice`. No samples: ask them to choose between 3 short versions of the same paragraph that you write in different voices. May be skipped.

**6. Stories.** Ask for one at a time, up to 3: "a mistake that changed how you work", "a result you are proud of, with the number", "something your field believes and you do not". Mark what is confidential. Give each a short `## title`. Save with `HQ memory stories --append`. May be skipped.

**7. LinkedIn connection (optional).** Say that everything else works without it. Ask if they want to publish approved posts straight from the panel. Yes: the "Publishing through LinkedIn" part of the skill `linkedin-hq:automations`. May be skipped, and done any day.

**8. Automations.** Use the skill `linkedin-hq:automations`. May be skipped.

To skip an optional step: `HQ config skip=<voice|stories|linkedin|automations>`, saying in one line what is lost.

**Pin the panel.** When the last step ends, ask how they want to reach it later (multiSelect; follow step 3 of the skill `linkedin-hq:panel`). Ask it once.

**Finish** with something useful, not a summary: suggest 3 post topics from what they told you, save them with `HQ idea --source user`, and ask what to do first: x-ray the profile (recommended), see who are the references in the field, write one of these posts.
