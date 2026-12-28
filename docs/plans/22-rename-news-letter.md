# Rename the news letter to "Lotad's News Letter"

Issue: [#22](https://github.com/r1046031/Eindopdracht-IT-Integration/issues/22)

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit. Each step below is one commit, together with this plan file.
- Use the `clean-code` and `python-pytest` skills. No MCP lookup is needed.
- `NEWSLETTER_NAME` in `src/shared/constants/email.py` stays the only place that defines the name. The sender name, both subjects, both plain texts and the whole fallback e-mail already use it.
- The template escapes variables, so the apostrophe becomes `&#39;` in the HTML source. Mail apps show it as a normal `'`. Keep the escaping on; the test must compare the unescaped text.

## Implementation plan

1. [x] **Let the template use the constant** — in `src/sender/formatters/html_email_formatter.py`, pass `newsletter_name=NEWSLETTER_NAME` to the template. In `src/sender/templates/daily_briefing.html.j2`, use `{{ newsletter_name }}` in the `<title>` and the masthead heading. In `tests/test_html_email_formatter.py`, make the title test check both places on the unescaped HTML. The visible name does not change yet.
2. [x] **Rename the news letter** — set `NEWSLETTER_NAME` to `"Lotad's News Letter"` and update the expected name in `tests/test_html_email_formatter.py` and `tests/test_fallback_email_formatter.py`. In the fallback tests, also check the name in the page title, heading and plain text.
3. [x] **Verify** — run `pytest`, search `src/` and `tests/` for the old name, and run `python -m src.preview_briefing` to check the page title and masthead in `output/`.

## Definition of done

- [x] The sender name, subject, page title, masthead and plain text show "Lotad's News Letter" in the normal and the fallback e-mail, wherever the old name was shown.
- [x] The name is defined only in `NEWSLETTER_NAME`; the template no longer has it written out.
- [x] "Ilona's News Letter" no longer appears in `src/` or `tests/`.
- [x] `python -m src.preview_briefing` runs and the output in `output/` shows the change.
- [x] `pytest` passes.
- [x] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
