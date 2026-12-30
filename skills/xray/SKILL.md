---
name: xray
description: Deep x-ray of a LinkedIn profile - photo, banner, headline, About, experience, positioning, what, how and how often the person posts - with a score, proof, rewrites and a 30-day plan to be found and seen as an authority. Use to analyse, review or improve a profile, the user's or someone else's.
---
Read `${CLAUDE_PLUGIN_ROOT}/references/operating.md` first. `HQ` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hq.py"`.

# X-ray

**1. Whose profile?** Theirs (default) or someone else's.

**2. Collect.** Say what is already there. Then, unless they came with the choice made (`browser` or `manual`), ask:

- **Open it in my browser** (recommended): Claude in Chrome, under the rule in operating.md. Open https://www.linkedin.com/in/me/, which opens their own profile, then its recent activity. This covers photo, banner, Featured, text and posts at once.
- **I fill it in myself**: pasted headline, About and roles, screenshots of the top of the page, 5 to 10 recent posts with their numbers, or the data export (`HQ import <zip>`). Ask which pieces they have at hand (multiSelect) and take what comes.

Do not try to read the profile from its link: LinkedIn hides it. Someone else's profile is always manual: the pieces as the user can see them.

Save the profile text with `HQ memory profile --append --body-file -` and the address with `HQ config profile_url=...`, so the whole team can use them. A partial x-ray is fine: what was not seen is "not graded", not a low score.

**3. Two questions** if unknown: the topic they want to own, and who is already a reference in it, offering those the Reference Scout found (optional, for comparison).

**4. Analyse.** Launch `linkedin-hq:profile-analyst` with the material, file paths and answers. Ask its `QUESTION:`s, then have it finish.

**5. Show the result:**
- score, how much of the profile was graded, and the change since last time;
- what the profile says today, in one sentence;
- the 3 fixes with the best return, each with its proof;
- the themes to own.

The full version is in the panel, under X-ray. The score is this plugin's own rubric, not LinkedIn's, and it does not predict search position.

**6. Act.** Offer: review the rewrites now (they are in the queue; a headline comes with 2 or 3 options: show them all, say which is recommended, and record the choice with `HQ decide <Q#> approve --option N`), write the first post of a theme, or ask to repeat it in 30 days. Approved rewrites reach LinkedIn in one of two ways, and they choose: **in the browser**, below, or **by themselves**, copying from the panel; then `HQ sent <Q#>`.

## Apply (`apply Q1 Q2`)

When called with `apply` and item numbers, skip everything above and do only this, under "Applying rewrites" in operating.md.

1. `HQ apply <Q#>...` checks the items and returns the exact texts. Refused: say why and stop there. Never retype or improve a text: what they approved is what goes in.
2. Say in two lines what will change and that LinkedIn discourages automation and may restrict accounts. Then ask for a yes that names the items, and wait for it. Only a message they typed or sent themselves with `apply` and the numbers counts as that yes; a click that reached you through `HQ listen` does not. No Claude in Chrome here: say so and offer the copy.
3. Open https://www.linkedin.com/in/me/ and check that it is their profile. Not signed in, a security check or a page that looks different: stop and tell them.
4. One item at a time, at reading pace:
   - open the edit form of that field **in the language of the text**. A profile can have a Portuguese and an English version: open it with `?locale=pt_BR` or `?locale=en_US` before the pencil (some pages only obey a hyphen, `?locale=en-US`), then check that the form's active language is the right one, every time: the address alone proves nothing. Never put one language over the other. That version does not exist: skip the item and say so;
   - **(a) keep** the whole text that is there now, before touching it: `HQ apply <Q#> --found-file -`. Take it from the open form, where it is not cut. The field is empty: keep that too. If it differs from the item's `before`, they changed it since: show both and ask;
   - **(b) clear** the field, all of it. It may be a paragraph editor, not a plain text box: click inside, select all, delete;
   - **(c) check** that it is empty, by its value or its counter (`0/2,000`). The grey text LinkedIn shows in an empty field is only a suggestion, often from the other language;
   - **(d) put** the approved text in. Plain text box (a role's description, for example): fill it in one go with `form_input`, since typing key by key loses letters. Paragraph editor (About): type it;
   - **(e) compare** by code, never by eye: read the field's value on the page (only read, never write with a script) and check that it is identical to the approved text, character by character. In a paragraph editor, only the way line breaks are stored may differ. One letter off: go back to (b), once; still off, close without saving and stop. "Notify network", where it exists, stays off. No other field changed;
   - **(f) save**, open the page again and read it. Only if the text is there, whole: `HQ applied <Q#>`;
   - the form also has a button that deletes the whole role ("Excluir" / "Delete"), near the others: never click it. Use a button only after reading its label;
   - anything else wrong between (b) and (e): close the form **without saving**, so the old text stays;
   - `skills` items follow "Skills", below, instead of (a) to (f).
5. Anything unexpected, such as a warning, a cut text or a missing field: stop, leave the rest in the queue and say what happened.
6. Finish with what was changed, what was not and why. To put an old text back: `HQ applied <Q#>` shows it, and they decide.

### Skills

A list, not a text. Only add or reorder. Never delete.

1. **Before asking for the yes**, read the whole list at https://www.linkedin.com/in/me/details/skills/: it loads bit by bit, so scroll until the count stops growing. Keep it, in order, one per line: `HQ apply <Q#> --found-file -`.
2. LinkedIn shows skill names in the language of its interface. Compare the approved names with the list, translated ones included: a skill they already have only moves up. Ask for the yes with what will really happen: which are added, which move, and the names as LinkedIn writes them. A suggested name that differs from the approved one: stop and ask.
3. Add, one at a time, at `/skills/edit/forms/new/` under their profile: choose the exact suggestion, turn off "Follow this skill" (it comes on), tick no role, save.
4. Reorder at `/details/skills/reorder/`. **It saves by itself at every drop**, with no Save button, so move only what they agreed to. By keyboard: focus the handle, space, arrows, space, waiting about 600 ms between keys, since fast ones are lost. Check the position before each drop.
5. Read the whole list again and compare by code with the one you kept: nothing is gone, only the agreed ones came in, the rest is in the same order. Something is off: stop, say exactly what, and do not try to repair it without a yes.
6. `HQ applied <Q#>`. The names that went in differ from the approved text, with their yes: `HQ applied <Q#> --body-file -` with the names as they are on LinkedIn.
