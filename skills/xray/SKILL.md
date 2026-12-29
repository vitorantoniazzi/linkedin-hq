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

**6. Act.** Offer: review the rewrites now (they are in the queue), write the first post of a theme, or ask to repeat it in 30 days. Approved rewrites reach LinkedIn in one of two ways, and they choose: **in the browser**, below, or **by themselves**, copying from the panel; then `HQ sent <Q#>`.

## Apply (`apply Q1 Q2`)

When called with `apply` and item numbers, skip everything above and do only this, under "Applying rewrites" in operating.md.

1. `HQ apply <Q#>...` checks the items and returns the exact texts. Refused: say why and stop there. Never retype or improve a text: what they approved is what goes in.
2. Say in two lines what will change and that LinkedIn discourages automation and may restrict accounts. Then ask for a yes that names the items, and wait for it. Only a message they typed or sent themselves with `apply` and the numbers counts as that yes; a click that reached you through `HQ listen` does not. No Claude in Chrome here: say so and offer the copy.
3. Open https://www.linkedin.com/in/me/ and check that it is their profile. Not signed in, a security check or a page that looks different: stop and tell them.
4. One item at a time, at reading pace:
   - open the edit form of that field **in the language of the text**. A profile can have a Portuguese and an English version: check which one the form edits, and never put one language over the other. That version does not exist: skip the item and say so;
   - keep what is there now: `HQ apply <Q#> --found-file -`. If it differs from the item's `before`, they changed it since: show both and ask;
   - replace the text, leave "Notify network" off, touch no other field, and save;
   - read the page again. Only if the text is there, whole: `HQ applied <Q#>`.
   - Skills: only add or reorder, never delete.
5. Anything unexpected, such as a warning, a cut text or a missing field: stop, leave the rest in the queue and say what happened.
6. Finish with what was changed, what was not and why. To put an old text back: `HQ applied <Q#>` shows it, and they decide.
