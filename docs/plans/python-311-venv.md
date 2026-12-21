# Recreate the venv on Python 3.11+

Issue: [#2 Python venv update](https://github.com/r1046031/Eindopdracht-IT-Integration/issues/2)

The project requires Python 3.11 or newer (`pyproject.toml`, `AGENTS.md`), but `.venv` was built with Python 3.10.11. Python 3.10 is also the only version installed (`py -0`). The fix is to install a newer Python and rebuild `.venv` with it. No project files change: `.venv` is in `.gitignore`.

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- `.env` is not touched. The new venv reads the same `.env` through `python-dotenv`.
- Step 1 is done by the owner, because it installs software on the computer. Claude can run steps 2–5 after approval.
- No code changes are expected. A search found no 3.11-only features in `src/` (such as `tomllib`, `StrEnum` or `datetime.UTC`), so the code should behave the same on 3.12.
- No MCP lookup is needed.

## Implementation plan

1. [x] **Install Python 3.12** (owner) — download it from [python.org](https://www.python.org/downloads/windows/), with "Add python.exe to PATH" ticked. Pick the same version the Azure Function App will run. 3.12 is a safe choice because Azure Functions supports it. Check with `py -0`, which should now list `-3.12`.
2. [x] **Remove the old venv** — `Remove-Item -Recurse -Force .venv`.
3. [x] **Create a new venv** — `py -3.12 -m venv .venv`, then `.venv\Scripts\Activate.ps1`.
4. [x] **Install the dependencies** — `python -m pip install --upgrade pip`, then `pip install -r requirements.txt`.
5. [x] **Verify** — `python --version` shows 3.12.x. `pytest` passes. `python -m src.preview_briefing` writes an HTML file to `output/`.

## Definition of done

- [x] All tests pass (`pytest`, no failures or errors).
- [x] The project runs: `python -m src.preview_briefing` writes an HTML file to `output/`.
- [x] `python --version` inside the activated `.venv` shows 3.12.x.
- [x] No tracked project files changed apart from this plan (`git status` is clean).
- [x] No secrets are hardcoded or logged, and `.env` was not read or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
