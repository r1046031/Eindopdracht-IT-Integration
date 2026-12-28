# Give every section its own Pokémon and make the text easier to read

Issue: [#28](https://github.com/r1046031/Eindopdracht-IT-Integration/issues/28)

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code` and `python-pytest` skills. No MCP lookup is needed.
- Changes to the issue, asked for by the user:
  - "What to wear" gets Zeraora instead of Leavanny.
  - A sleeping Umbreon closes the e-mail, below the footer text.
  - All these sprites are clearly smaller than the Lotad at the top (200 × 205).
- Sprites:

  | Place | Pokémon | Source | Shown at |
  |---|---|---|---|
  | Weather | Castform | PokeAPI sprites | 72 × 72 |
  | What to wear | Zeraora | PokeAPI sprites | 72 × 72 |
  | Today | Rotom | PokeAPI sprites | 72 × 72 |
  | Commute | Cyclizar | PokeAPI sprites | 72 × 72 |
  | News | Pelipper | PokeAPI sprites | 72 × 72 |
  | Pokémon sets | Pikachu | PokeAPI sprites | 72 × 72 |
  | Cat of the day | Meowth | PokeAPI sprites | 72 × 72 |
  | Below the footer | Umbreon, asleep | PMD SpriteCollab (`EventSleep`, first frame) | 96 × 80 |

- The sprites are transparent PNG files at twice their shown size, enlarged without smoothing so the pixels stay sharp. They are prepared once, outside the repository; Pillow does not become a dependency.
- The Lotad image does not change; its dark background belongs to #23. PNG avoids the suspected WebP cause, but only the Gmail check can confirm that.
- The fallback e-mail, the fetcher and the briefing data do not change.
- `python -m src.send_briefing` mails every recipient, so the user runs it.

## Implementation plan

1. [x] **Add the sprites** — put the eight PNG files in `src/sender/templates/assets/`, and credit both sources in `README.md`.
2. [x] **Show and attach the sprites** — in `html_email_formatter.py`, load the sprites and attach only those the rendered HTML refers to. In the template, give `section_header` a sprite with alt text instead of an emoji, and add Umbreon below the footer. Size them in `daily_briefing.css`, including narrow screens. In `test_html_email_formatter.py`, cover the sprite of each section, no unused attachments, and Umbreon as the last image.
3. [ ] **Remove the other emoji** — in the template, drop them from the date, card alert, weather alerts and notices, rain, sunrise and sunset, "Nothing planned today", news headings and footer. The hourly weather icons stay. Add a test that finds no other emoji, and update the tests that expect them.
4. [ ] **Raise the contrast** — in `daily_briefing.css`, fix the colours that measure below 4.5:1: grey text on the ticket (4.28), strip hours (3.87), "on time" (4.48) and "late" (4.21) badges, and the grey text (3.74), subheadings (3.71) and errors (3.76) on the news card. Also darken colours that barely pass, such as the grey text on white (4.54) and the strip label (4.58), and the green headings. Check every text and background pair in both modes and add a contrast test for them.
5. [ ] **Verify** — run `pytest` and `python -m src.preview_briefing`, and inspect the preview in light and dark mode and at phone width. Then ask the user to run `python -m src.send_briefing` and check Gmail in light and dark mode.

## Definition of done

- [ ] Every section title shows its own Pokémon pixel sprite from the table above instead of an emoji.
- [ ] A sleeping Umbreon is the last thing in the e-mail, below the cat of the day and the footer text.
- [ ] All new sprites are shown smaller than the Lotad at the top.
- [ ] The sprites are inline images with alt text, and only the sprites used in the briefing are attached.
- [ ] The hourly weather icons are the only emoji left in the briefing e-mail template.
- [ ] All text has a contrast ratio of at least 4.5:1 with its background, in light and dark mode.
- [ ] The style rules still hold: sentence case, no green backgrounds, Lotad blue news card.
- [ ] A briefing sent with `python -m src.send_briefing` shows the sprites correctly in Gmail, in light and dark mode.
- [ ] The formatter tests cover the section sprites.
- [ ] `python -m src.preview_briefing` runs and the output in `output/` shows the change.
- [ ] `pytest` passes.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
