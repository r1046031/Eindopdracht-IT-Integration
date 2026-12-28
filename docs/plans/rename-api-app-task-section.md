# Rename the "API App taak" section to "API App task"

Issue: https://github.com/r1046031/Eindopdracht-IT-Integration/issues/36

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code` and `python-pytest` skills. No MCP lookup is needed.
- Only the name changes: the content, position and image of the section stay the same.
- The HTML and the plain text both use `MEAL_PLANNER_SECTION_NAME`, so `html_email_formatter.py` needs no change.
- The tests find the section by its template comment, so step 3 is done before step 2. They fail until both are done.

## Implementation plan

1. [x] **Rename the constant** — set `MEAL_PLANNER_SECTION_NAME` to "API App task" in `src/shared/constants/meal_planner.py`.
2. [x] **Update the tests** — use the new name in the five places in `tests/test_html_email_formatter.py`, then run that file.
3. [x] **Update the template comment** — use the new name in `src/sender/templates/daily_briefing.html.j2`.
4. [x] **Update the README** — use the new name in the sources table of `README.md`.
5. [x] **Verify** — run `pytest` and `python -m src.preview_briefing`, check the section name in `output/`, and search the repository for the old name.

## Definition of done

- [x] The section is called "API App task" in both the HTML and the plain text of the e-mail.
- [x] The template comment, the tests and `README.md` use the new name, and the old name no longer appears in the repository (apart from this plan, until it is removed).
- [x] `python -m src.preview_briefing` runs and the output in `output/` shows the change.
- [x] `pytest` passes.
- [x] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [x] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
