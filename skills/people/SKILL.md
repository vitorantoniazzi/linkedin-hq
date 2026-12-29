---
name: people
description: Searches for reference people and peers in the user's field and helps grow their network with personal invitations and comments. Use for find experts, who to follow, who are the references in, grow my network, or connect with.
---
Read `${CLAUDE_PLUGIN_ROOT}/references/operating.md` first. `HQ` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hq.py"`.

# People

Run `HQ status`.

**1. What are they after?** If unclear, ask in one call, with answers taken from the profile first:
1. **Subject** (multiSelect): their main topic, one of the x-ray themes, or another.
2. **Who:** references to follow and learn from, peers to trade ideas with, or both (recommended).
3. **Where** (multiSelect): Brazil, Latin America, United States, Europe.
4. **Kind:** executives, practitioners, creators, researchers (multiSelect).

**2. Search.** Launch `linkedin-hq:reference-scout` with those answers.

**3. Choose together.** Show who was found, by role: name, why they matter, the proof link. Ask who interests them (multiSelect). For the others: `HQ stage <N#> skipped`, which teaches the next search. Already connected or following: `HQ stage <N#> connected|following`.

**4. Get closer.** For the chosen ones, launch `linkedin-hq:network-builder`. Show the drafts and let them approve, edit or drop each. They send it on LinkedIn; then `HQ sent <Q#>`.

Explain once why comments come before invitations for well-known people: it is how a stranger becomes a familiar name. Quality over volume; there is a weekly limit on purpose.
