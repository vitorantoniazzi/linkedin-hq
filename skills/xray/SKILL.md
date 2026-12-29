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

**6. Act.** Offer: review the rewrites now (they are in the queue), write the first post of a theme, or ask to repeat it in 30 days. Approved rewrites are applied by the user on LinkedIn; then `HQ sent <Q#>`.
