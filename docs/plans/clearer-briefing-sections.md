# Make the briefing e-mail sections clearer and more playful

Issue: https://github.com/r1046031/Eindopdracht-IT-Integration/issues/9

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code` and `python-pytest` skills. No MCP lookup is needed.
- Only `daily_briefing.html.j2`, `daily_briefing.css` and `tests/test_html_email_formatter.py` change. The fetcher, the briefing data and the formatter stay the same.
- Section order and section content stay as they are; only the masthead, section headers and separation change.
- Keep the e-mail style: sentence case only, no green backgrounds, Lotad blue (`#317394`) news card, light and dark mode, no scripts and no inline styles.
- Icons are emoji, so no new images are hosted or embedded.

## Implementation plan

1. [x] **Rework the masthead**: put Lotad centred on its own line, enlarged from 88 to 256 px (208 px on narrow screens; the sprite itself fills less than half of that), with the title below it instead of beside it. Trim the transparent edges above and below the sprite with negative margins.
2. [x] **Make the date clearer**: keep the yellow pill below the title, but raise the text from 14 to 20 px (17 px on narrow screens, so it stays on one line), add padding and a 📅 icon, and use a stronger text contrast in both light and dark mode.
3. [x] **Make the section headers clearer**: replace the small 13 px pill with a full-width light blue band holding an icon and the section name in 22 px bold, with the section number kept small at the right. Icons: 🌤️ Weather, 👕 What to wear, 📅 Today, 🚆 Commute, 📰 News, 🃏 Pokémon sets, 🐱 Cat of the day. Mark the section name up as `h2` and the line below it as `h3`, reduced from 26 to 20 px so it does not compete with the header.
4. [x] **Separate the sections**: increase the space between sections so each band clearly starts a new block. The news card keeps its blue background with a darker blue band.
5. [ ] **Fix the disruption links**: `.story-list a` is white everywhere, so the commute disruption links are unreadable on the white background in light mode. Limit the white links to the news card.
6. [ ] **Update the tests**: adapt the assertions that match the old section header markup, and cover Lotad above the title, the icon in each section header, and numbering without gaps.
7. [ ] **Verify**: run `pytest` and `python -m src.preview_briefing`, then check the output in light mode, dark mode and at phone width.

## Definition of done

- [ ] Every section in the briefing e-mail is visually distinct and easy to tell apart at a glance.
- [ ] At least one fun visual element (icons, images or illustrations) is added to the layout.
- [ ] Lotad is bigger and stands above the title, and the date is larger and easier to read.
- [ ] The section order and content are unchanged.
- [ ] The existing e-mail style rules (sentence case, no green backgrounds, Lotad blue news, light and dark mode) still hold.
- [ ] `python -m src.preview_briefing` runs and the output in `output/` shows the new layout.
- [ ] `pytest` passes.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
