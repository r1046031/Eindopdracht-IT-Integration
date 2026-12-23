# Let Lotad say good morning

Issue: https://github.com/r1046031/Eindopdracht-IT-Integration/issues/9

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code` and `python-pytest` skills. No MCP lookup is needed.
- The image lives in the project; nothing refers to a path outside the repository.
- The image is embedded in the mail, and Gmail cuts off mails over roughly 100 KB, so the 301 KB original is cropped and scaled down to about 15 KB.

## Implementation plan

1. [x] **Add the image**: save the cropped 480 px version, without metadata, as `src/sender/templates/assets/lotad_good_morning.webp`.
2. [x] **Use the image and remove the greeting**: point `LOGO_PATH` to the new file, show it 240 px wide above the title, drop the margins that trimmed the old sprite, remove the greeting line with its CSS, and update the tests.
3. [ ] **Remove the old sprite**: delete `src/sender/templates/assets/lotad.webp`, which is then unused.
4. [ ] **Verify**: run `pytest` and `python -m src.preview_briefing`, then check light mode, dark mode and phone width.

## Definition of done

- [ ] The new Lotad with its speech bubble stands above the title and is readable in light and dark mode.
- [ ] The greeting line is gone.
- [ ] The rendered mail stays under 100 KB.
- [ ] `pytest` passes.
- [ ] `python -m src.preview_briefing` runs and the output in `output/` shows the change.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
