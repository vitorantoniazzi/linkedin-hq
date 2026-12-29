---
name: panel
description: Opens the LinkedIn HQ panel beside this conversation and keeps the chat at hand, pinned in the sidebar. Use for open the panel, show my queue, or pin the panel to a chat.
---
Read `${CLAUDE_PLUGIN_ROOT}/references/operating.md` first. `HQ` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hq.py"`.

# Panel

1. Run `HQ panel`. It opens the panel, or finds it already open, and leaves it running after this conversation ends. Use the `url` it returns. After a restart of the computer it comes back with the next Claude session.
2. Show it beside the chat with the app's own browser pane (for example `preview_start` with that url, then `show_pane` with `preview`). No such tool, as in a terminal: `HQ panel --browser`, which opens it in their browser.
3. **Listen**, so its buttons answer here instead of opening another window: run `HQ listen` with Bash, `run_in_background` true, alone in the call. It waits, at no cost, and ends when the person clicks; you are then notified. Read its output and do what it says: **listen again first**, then the command. Do not wait for it, poll it or announce it. No background Bash here: skip this, the panel offers to copy the command.
4. **Pin.** When they ask to pin it (`pin`), or at the end of the setup, offer what exists here (multiSelect):
   - **This chat, in the sidebar** (recommended, only with the tools `set_pinned` and `set_session_title`): pin `self` and name it "LinkedIn".
   - **An app on the computer** (macOS): `HQ shortcut` creates "LinkedIn HQ" in their Applications folder. It opens the panel in one click, even with Claude closed. Tell them to drag it to the Dock.
   - **Browser bookmark**, elsewhere: http://localhost:4517.
5. Say in two lines: this is their LinkedIn chat now; the panel's buttons answer here, and they can also just write here ("approve Q3", "write about I2", "run the team"), and the panel updates by itself. If it ever looks closed, `/linkedin-hq:panel` brings it back.

Only one chat listens at a time, the last one that ran `HQ listen`. A click is not a typed message: see "Clicks from the panel" in operating.md.

From then on, act on what they write here without sending them to another conversation.

To turn it off, and keep it from coming back by itself: `HQ panel --stop`.
