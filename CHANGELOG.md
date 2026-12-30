# Changelog

## 1.6.0

The panel follows the chat: what changes in the conversation is saved in the panel in the same turn, and shows up there without losing what you are typing. A text changed in the chat always comes back for approval, and an old text can no longer be approved over a new one. Headlines: the warning starts at 140 characters, and short credentials may each be a block.

## 1.5.2

The reason on a card follows its text: `revise` takes `--why`, and `explain` corrects only the reason.

## 1.5.1

Shorter profile headlines: up to 120 characters and 3 blocks (role, specialty, one proof), with a warning above that. Each comes with 2 or 3 options to pick from in the panel or in the chat. Texts with gaps such as "[fill in: ...]" are refused.

## 1.5.0

Ideas you can work on: edit, keep for later, discard with a reason, and ask for a preview, with changes, before any post is written. Their order follows what you choose, says why, and can be overruled. The radar starts with the sites you follow, joins repeated news and marks what was read second-hand.

## 1.4.4

Skills have their own steps: compared with the ones you already have, never deleted, and checked at the end. A text redone at your request says so, and appears in what comes next.

## 1.4.3

Profile texts are compared character by character before saving, and plain text boxes are filled in one go, so no letter is lost.

## 1.4.2

Applying a profile text follows a fixed order: keep the old text, clear, check it is empty, put the new one, compare, save and read again.

## 1.4.1

The top of the panel is now called "LinkedIn Boost".

## 1.4.0

The panel's buttons answer in the chat beside it, instead of opening another window. With no chat listening, the panel shows the command to copy. A click never replaces your yes for changes on LinkedIn.

## 1.3.0

The profile card can be folded down to its top strip. It starts open, and the panel remembers your choice.

## 1.2.1

Every example is made up, and the privacy check also refuses numbers and sentences saved by whoever publishes.

## 1.2.0

Approved profile rewrites can be applied for you, in your browser: one by one or all at once. Optional, only on your own profile, and the text that was there is kept.

## 1.1.8

The analysis card says when the profile was last analysed, and its score. The token steps list the three required scopes and ask to check them before copying.

## 1.1.7

A single install command for everyone. Its last part, `hq.py start`, begins the questions, in a terminal or inside Claude.

## 1.1.6

During the first interview, the commands themselves say the next step, and choosing the language opens the panel.

## 1.1.5

The first interview keeps going from one answer to the next, even with other LinkedIn plugins installed.

## 1.1.4

The install guide for Claude is a file of its own, INSTALL.md, pointed to from everywhere Claude looks first.

## 1.1.3

The plugin card points Claude to the install guide, so the questions start even when only the link is sent.

## 1.1.2

Send the repository link to Claude Code and it installs the plugin and starts the questions in the same conversation. A test now refuses personal data in the repository.

## 1.1.1

The panel starts at once on slow networks, where it could be mistaken for another program using the port.

## 1.1.0

One command installs the plugin and opens the questions. The panel opens after the first answer, comes back after a restart and can be pinned: beside a chat, or as a macOS app.

## 1.0.3

Each interview answer is saved as it arrives and the panel shows it within a second, marked as new. The page reloads itself after a plugin update.

## 1.0.2

The panel shows everything the team knows about you. A refused LinkedIn token leaves its reason on the page, with what to do next, and tokens pasted with line breaks or quotes are accepted.

## 1.0.1

The panel stays open on its own and can live beside a pinned chat (`/linkedin-hq:panel`). Profile analysis from the browser or by hand; reading it from the link was removed, since LinkedIn hides it. Several answers can be ticked in the interviews.

## 1.0.0

First version: seven connected agents, setup interview in Portuguese or English, post interview, idea bank, topic radar, reference search, network building, profile x-ray, decision queue, local panel, optional publishing through LinkedIn's official API. Portuguese by default, English one click away; posts can switch language and keep both versions.
