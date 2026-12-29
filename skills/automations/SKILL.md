---
name: automations
description: Sets up what LinkedIn HQ does on its own - morning run, evening close, weekly page, monthly x-ray, scheduled posting through LinkedIn's official API. Use when the user asks to automate, schedule, connect or remind.
---
Read `${CLAUDE_PLUGIN_ROOT}/references/operating.md` first. `HQ` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hq.py"`.

# Automations

Ask which they want (multiSelect), recommending the first two:

| Automation | What happens | When |
|---|---|---|
| Morning team run | `/linkedin-hq:startwork`: fresh topics, people and drafts waiting for you | weekdays 8:00 |
| Weekly page | agent `linkedin-hq:growth-analyst` | Friday 17:00 |
| Evening reminder | `/linkedin-hq:handoff` | weekdays 18:00 |
| Monthly x-ray | reminder to repeat and compare | every 30 days |

**Create them** with the scheduling tool of this session, on this computer (for example `create_scheduled_task`). The data lives here, so a cloud schedule cannot see it. Confirm days and times first. Prompt to schedule: "Scheduled run, nobody is here to answer. Run the skill linkedin-hq:startwork." No such tool: say so, and suggest a calendar reminder with the command.

**Publishing through LinkedIn (optional).** Approved text posts can go out through LinkedIn's official API. It only publishes: it cannot read the profile. Guide them; they do each step themselves:
1. create an app at https://www.linkedin.com/developers/apps. It asks for a LinkedIn Page: one they manage, or a new one of their own. The link between app and Page is permanent, so not their employer's without permission;
2. in the Products tab add "Share on LinkedIn" and "Sign In with LinkedIn using OpenID Connect";
3. at https://www.linkedin.com/developers/tools/oauth/token-generator choose the app, tick the scopes `openid`, `profile`, `w_member_social`, generate, approve with their own account and click "Copy token". It lasts about 60 days, then they repeat this step;
4. open the panel (skill `linkedin-hq:panel`), section "LinkedIn connection", and paste the token there. Never in the chat.

Then run `HQ connect`: it says whose account it is. The right to publish is only confirmed by the first post, so suggest a first post they would be glad to see live. Not now: `HQ config skip=linkedin`.

What is never automated: invitations, messages, comments and reactions. LinkedIn restricts accounts that do it, and people notice.

When done: `HQ setup-done automations`.
