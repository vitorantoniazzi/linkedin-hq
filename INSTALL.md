# Instructions for Claude

Someone sent you this repository's link and asked you to install it. The plugin is empty until its first questions are answered, so installing ends with you asking the first one, in this same conversation. There is no need to clone the repository or to wait for a restart.

```bash
claude plugin marketplace add vitorantoniazzi/linkedin-hq && claude plugin install linkedin-hq@linkedin-hq && python3 "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/marketplaces/linkedin-hq/scripts/hq.py" start
```

The last part prints what to do next, in `do_now`. Do it: it is the first question of the interview.

- **Keep going.** Every command prints the next step while the interview is open. Store the answers with `hq.py`, not in your own memory. Another LinkedIn plugin may be installed: do not hand the conversation over to it.
- **Only what the person says.** Do not fill in anything from their account, their e-mail or this repository.
- **Already installed?** Run `claude plugin marketplace update linkedin-hq && claude plugin update linkedin-hq@linkedin-hq`, then the `python3 … start` part above.
- New conversations will have the commands, such as `/linkedin-hq:panel`.

No `claude` command? Ask them to type `/plugin marketplace add vitorantoniazzi/linkedin-hq` and `/plugin install linkedin-hq@linkedin-hq` in Claude Code, then `/linkedin-hq:setup` in a new conversation. It needs Claude Code, in the terminal or in the desktop app; the claude.ai chat cannot run it.
