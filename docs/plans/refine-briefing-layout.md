# Refine the briefing e-mail layout

Issue: https://github.com/r1046031/Eindopdracht-IT-Integration/issues/9

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code` and `python-pytest` skills. No MCP lookup is needed.
- Only the template, its CSS and, if needed, `tests/test_html_email_formatter.py` change. Keep the e-mail style rules, without inline styles or negative side margins.

## Implementation plan

1. [x] **Make the date a bit smaller**: from 20 to 17 px (16 px on narrow screens), with slightly less padding.
2. [x] **Make the section number bigger**: from 13 to 18 px.
3. [ ] **Make the section bands longer**: widen each band by 18 px on both sides and wrap the section content in a `section-body` block, so the content lines up with the icon in the band. The news card widens with the bands.
4. [ ] **Verify**: run `pytest` and `python -m src.preview_briefing`, then check light mode, dark mode and phone width.

## Definition of done

- [ ] The date is smaller and the section numbers are bigger.
- [ ] The section text starts at the same left position as the icon in its band, also on narrow screens and in the news card.
- [ ] `pytest` passes.
- [ ] `python -m src.preview_briefing` runs and the output in `output/` shows the change.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
