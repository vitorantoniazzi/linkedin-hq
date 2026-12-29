# Instructions for Claude

Someone sent you this repository's link and asked you to install it. **Installing is only half of what they asked for: the plugin is empty until its first questions are answered, so finish by asking the first one.** Follow this order. Do not clone the repository.

1. In the terminal: `claude plugin marketplace add vitorantoniazzi/linkedin-hq`, then `claude plugin install linkedin-hq@linkedin-hq`. Already installed? Run `claude plugin marketplace update linkedin-hq`, then `claude plugin update linkedin-hq@linkedin-hq`.
2. Find the folder: `claude plugin list --json`, field `installPath` of `linkedin-hq@linkedin-hq`.
3. Start the interview in this same conversation, without waiting for a restart: read `<installPath>/skills/setup/SKILL.md` and follow it, with `<installPath>` wherever it says `${CLAUDE_PLUGIN_ROOT}`. For another skill it names, read `<installPath>/skills/<name>/SKILL.md`. The first question is the language, and the panel opens right after it.
4. Every answer comes from the person. Do not fill in anything from their account, their e-mail or this repository. If `HQ status` shows a finished setup, keep it and ask what they want to do.
5. New conversations will have the commands, such as `/linkedin-hq:panel`.

No `claude` command? Ask them to type `/plugin marketplace add vitorantoniazzi/linkedin-hq` and `/plugin install linkedin-hq@linkedin-hq` in Claude Code, then `/linkedin-hq:setup` in a new conversation. It needs Claude Code, in the terminal or in the desktop app; the claude.ai chat cannot run it.
