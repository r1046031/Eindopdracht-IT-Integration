# Remove the dark background behind the Lotad image

Issue: https://github.com/r1046031/Eindopdracht-IT-Integration/issues/23

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code` and `python-pytest` skills. No MCP lookup is needed, except the GitHub access for the issue note.
- The image looks the same as now: same drawing, same size. The template and stylesheet do not change.
- Pillow is only used once, outside the project, to convert the image. It does not become a dependency.
- Sending a test mail and writing on GitHub need separate permission. A test mail goes only to the owner, not to all recipients.

### What is known

- The WebP file is transparent, but its transparent pixels are stored as black. Without the transparency, the image gets exactly the black box from the issue.
- The stylesheet sets no background behind the image in light mode.
- Likely cause, not yet proven: Gmail in the browser drops the transparency of the inline WebP. The other Pokémon are already PNG files, so they are a good comparison.

## Implementation plan

1. [x] **Confirm the cause** — the owner opens a recent briefing in Gmail in the browser in light mode, checks whether the PNG Pokémon have no dark box while Lotad has one, and saves the Lotad image from the mail. Check the format and transparency of the saved file. If this contradicts the likely cause, stop and change this plan. *Result: the owner sees the dark box only behind Lotad, not behind the PNG Pokémon. The saved image was not checked; the test mail in step 5 gives the final proof.*
2. [x] **Switch the logo to PNG** — these changes belong together, because the tests fail with only a part of them:
   - Convert `lotad_good_morning.webp` to `lotad_good_morning.png` without quality loss, store the fully transparent pixels as white instead of black, and delete the WebP file. If a mail app still drops the transparency, the box is then white and not visible on the light page.
   - In `html_email_formatter.py`, point `LOGO_PATH` to the PNG and use one `PNG_MEDIA_TYPE` for the logo and the sprites. Keep the logo out of `load_sprites`, which reads every PNG in the same folder.
   - Expect `image/png` in `test_preview_briefing.py` and `test_briefing_sender.py`.
3. [ ] **Add a test for the logo** — in `test_html_email_formatter.py`, check that the logo is sent as a real PNG with an alpha channel, and that it is not loaded as a sprite.
4. [ ] **Verify locally** — run `pytest` and `python -m src.preview_briefing`, and look at the masthead in light and dark mode.
5. [ ] **Verify in Gmail** — the owner sends a test mail to only their own address and checks it in the browser and in the phone app, in light and dark mode. In PowerShell, a value set in the terminal wins over the one in `.env`:

   ```powershell
   $env:BRIEFING_RECIPIENTS = "<own address>"
   python -m src.send_briefing
   Remove-Item Env:BRIEFING_RECIPIENTS
   ```

6. [ ] **Note the cause in the issue** — draft a short comment and post it on issue #23 after approval.

## Definition of done

- [ ] The cause of the dark background is found and noted in issue #23.
- [ ] A briefing sent with `python -m src.send_briefing` shows Lotad without a dark background in Gmail in the browser in light mode.
- [ ] The same e-mail is checked in the Gmail app on a phone in light mode.
- [ ] Lotad and the speech bubble text are still clearly visible in dark mode.
- [ ] `python -m src.preview_briefing` runs and the output in `output/` shows the change.
- [ ] `pytest` passes.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
