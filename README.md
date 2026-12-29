# LinkedIn HQ

**Seven connected agents that run your LinkedIn from Claude, in English or Portuguese.** They study your profile, track what matters in your field, find the people who shape it, write in your voice and help your network grow. They ask before they write, and nothing goes out without you.

[Leia em português](README.pt-BR.md)

![The LinkedIn HQ panel, with the manager in the middle and the agents around it](assets/panel-en.png)

## Install

**The easy way:** send this to Claude Code, and it does the rest:

> Install this plugin for me and start the questions: https://github.com/vitorantoniazzi/linkedin-hq

**Or in the terminal.** Paste this. It installs the plugin and opens the questions:

```bash
claude plugin marketplace add vitorantoniazzi/linkedin-hq && claude plugin install linkedin-hq@linkedin-hq && claude "/linkedin-hq:setup"
```

Prefer the Claude app on a Mac? Change the last part. A conversation opens with the command typed in, and you just press Enter:

```bash
claude plugin marketplace add vitorantoniazzi/linkedin-hq && claude plugin install linkedin-hq@linkedin-hq && open "claude://code/new?q=%2Flinkedin-hq%3Asetup"
```

Either way, everyone starts from the same place, empty, and this happens:

1. **Questions.** The language first, then who you are, who you want to reach and how you write. Stop any time and go on with `/linkedin-hq:setup`.
2. **Panel.** It opens right after the first answer, beside the conversation (in a terminal, in your browser), and fills in by itself with every answer.
3. **Pin it.** At the end, or with the **Pin panel** button: a chat pinned in Claude's sidebar or, on a Mac, an app that opens the panel in one click.

Claude may ask if you trust the folder and for permission to run `hq.py`, which stores the answers. That is expected: you decide, and can choose not to be asked again.

To update: `claude plugin marketplace update linkedin-hq && claude plugin update linkedin-hq@linkedin-hq`.

### Instructions for Claude

When someone sends you this repository's link and asks you to install it, do it for them, in this order. Do not clone the repository.

1. In the terminal: `claude plugin marketplace add vitorantoniazzi/linkedin-hq`, then `claude plugin install linkedin-hq@linkedin-hq`. Already installed? Run `claude plugin marketplace update linkedin-hq`, then `claude plugin update linkedin-hq@linkedin-hq`.
2. Find the folder: `claude plugin list --json`, field `installPath` of `linkedin-hq@linkedin-hq`.
3. Start the interview in this same conversation, without waiting for a restart: read `<installPath>/skills/setup/SKILL.md` and follow it, with `<installPath>` wherever it says `${CLAUDE_PLUGIN_ROOT}`. For another skill it names, read `<installPath>/skills/<name>/SKILL.md`. The first question is the language, and the panel opens right after it.
4. Every answer comes from the person. Do not fill in anything from their account, their e-mail or this repository. If `HQ status` shows a finished setup, keep it and ask what they want to do.
5. New conversations will have the commands, such as `/linkedin-hq:panel`.

No `claude` command? Ask them to type `/plugin marketplace add vitorantoniazzi/linkedin-hq` and `/plugin install linkedin-hq@linkedin-hq` in Claude Code, then `/linkedin-hq:setup` in a new conversation. It needs Claude Code, in the terminal or in the desktop app; the claude.ai chat cannot run it.

### Requirements

You need Claude Code and Python 3.9 or newer. There is nothing else to install. Tested on macOS. Publishing straight through the LinkedIn API is optional and has not been tested with a real account yet.

## What you can say

| Say, or type | What happens |
|---|---|
| "Write a post" `/linkedin-hq:post` | It asks topic, language, audience, tone and goal, then for the real story behind it. Then it writes. |
| "What is happening in my field?" `/linkedin-hq:radar` | News, studies and debates with source and date, and an angle you can defend. |
| "Who are the references?" `/linkedin-hq:people` | People to follow and peers to know, with proof of why, then personal comments and invitations. |
| "Open the panel here" `/linkedin-hq:panel` | The panel beside the chat, which stays pinned in the sidebar. |
| "What should I post?" `/linkedin-hq:ideas` | Topics from your profile, your readers' questions, the radar and your results, or a plan for the week. |
| "Analyse my profile" `/linkedin-hq:xray` | Photo, banner, headline, About, experience and posts: a score with proof, rewrites and a 30-day plan. |
| `/linkedin-hq:startwork` | The morning run: every agent that has work does it, in the right order. |
| `/linkedin-hq:handoff` | The evening close: what went out, what came back, what to learn. |
| "Automate this" `/linkedin-hq:automations` | Scheduled runs on your computer and, if you connect it, posting of approved posts. |
| "What now?" `/linkedin-hq:hq` | The next best step. |

## How the agents feed each other

```mermaid
flowchart LR
  P[Profile Analyst] -- "themes, keywords" --> I(("Idea bank"))
  T[Topic Scout] -- "topics with source" --> I
  I --> G[Ghostwriter]
  G -- "published post" --> C[Concierge]
  R[Reference Scout] -- "references and peers" --> N[Network Builder]
  C -- "people who commented well" --> N
  C -- "readers' questions" --> I
  C -- "conversations" --> A[Growth Analyst]
  N -- "accepted invitations" --> A
  A -- "lessons" --> I
```

The Head of LinkedIn runs them. After each one finishes, `hq.py next` works out from the data who has work now, so a fresh topic becomes a post, a good comment on it becomes a new connection, and a reader's question becomes your next post. Your edits are kept too: the Ghostwriter sees how you changed past drafts.

## You decide

Every text waits in a queue. Approve, edit, ask for changes, schedule or reject, in the chat or in the panel (`"open the panel"`, at http://localhost:4517).

These rules are code, not requests to a model:
- no post without your answers on language, audience, tone and goal;
- no invitation that reads like another one or sounds like a sales pitch, and one per person;
- weekly limit on invitations, daily limit on comments; people who ask to stop are never approached again;
- a radar topic needs a recent source, a person needs proof, an x-ray grade needs evidence;
- only approved posts can be published. There is no code here that sends messages, invitations, comments or reactions.

Numbers that are not in your memory are flagged before you approve. Limits are in [`config/rulebook.json`](config/rulebook.json); put your own values in `~/linkedin-hq/rulebook.json`.

## Connecting LinkedIn

It works with no connection. Each step below is optional.

| Option | Gives | Mind that |
|---|---|---|
| Your browser, with Claude in Chrome | reads your own profile and posts | only when you ask; uses your account, and LinkedIn discourages automation |
| [Your data export](https://www.linkedin.com/mypreferences/d/download-my-data) | profile, roles, skills, recommendations, your posts | official; takes time to arrive; messages and contacts are never read |
| Official API token | publishes your approved text posts, on schedule | you create a LinkedIn app and paste the token in the panel; it lasts about 60 days; the panel must be open at the time; it cannot read your profile |
| Apify connector | comments on public posts | paid per use |
| A LinkedIn MCP server | profiles and inbox | uses your session, and LinkedIn may restrict automated accounts |

It does not prospect: no leads, no sales messages, no pipeline.

## Privacy

Your data stays in `~/linkedin-hq` on your computer. There is no server and no telemetry. What the agents read is processed by Claude, like anything else in your sessions. The panel only answers your own machine. To erase everything, delete that folder.

You are responsible for how you use it: follow LinkedIn's terms and the data protection law that applies to you, such as GDPR or LGPD, when you keep notes about people.

## Try the demo

```bash
git clone https://github.com/vitorantoniazzi/linkedin-hq && cd linkedin-hq
python3 scripts/demo.py en
```

Open http://localhost:4518. Everyone in it is fictional.

## Good to know

- The x-ray score is this project's own rubric. It measures how ready a profile is to be found, not its position in search.
- Scheduled runs need your computer on. Images, carousels, videos and polls are posted by hand.
- Not affiliated with LinkedIn.

## Develop

[CLAUDE.md](CLAUDE.md) explains the structure. Run `claude --plugin-dir .` to try changes and `python3 -m unittest discover -s tests` to test.

MIT license.
