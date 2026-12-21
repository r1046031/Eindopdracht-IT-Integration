# Agentic workflow: GitHub issues, /start and /end

Issue: none

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits. These are documentation files only; no Python code, Azure resources, hosting configuration, or GitHub Actions files change.
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit, one file per commit.
- Follow the `clean-code` skill for the documentation.
- Source of the examples: `25-27-Biezoender-admin-frontend` (`.agents/commands/`, `.claude/commands/`, `.claude/skills/project-skills/`, `issue-making`, `plan-making`, `committing`).
- Agreed decisions:
  - Issues live only on GitHub (`r1046031/Eindopdracht-IT-Integration`) and are added to the repository's GitHub project. No YouTrack.
  - Issue description format: first a detailed description of the problem or the feature, then a `## Definition of done` checklist. Nothing else.
  - The issue skill sets no time estimate or duration.
  - Existing issues in this repository are not edited, and nothing in the Biezoender repository changes.
  - The planning skill keeps its name `plan-making` (renaming to `plan-making` would only add churn). It gets the Biezoender updates: read the issue from the branch number, resolve "this bug/issue/task" to the branch issue, and build the definition of done from the issue's own definition of done.
  - The committing skill gets no change: the Biezoender version has nothing this one lacks.
  - Branches for an issue are named `<issue number>-<short-slug>`. Creating or switching a branch still needs explicit permission.
- GitHub project: "IT Integration Eindproject" (user project 1, id `PVT_kwHOCu_wks4BwqED`). Fields the issue skill sets: Status (`Open`), Priority (`P0`, `P1`, `P2`), Size (`XS`–`XL`). Estimate, Start date and Target date are left empty.
- Needs from the owner (done): `gh` must have the `project` scope to read and set the GitHub project fields (`! gh auth refresh -s project`). The project's fields (for example Status, Priority, Size) are read in step 1 and written into the issue skill.

## Implementation plan

1. [x] **Read the GitHub project** — after the scope refresh, list the project and its fields and options with `gh project list` and `gh project field-list`. Read-only.
2. [x] **Issue skill** — add `.agents/skills/issue-making/SKILL.md`: questions asked with the button prompt (type, priority and the other project fields found in step 1), the two-part description template, one approval gate, create the issue, add it to the project and set its fields with `gh project item-add` / `gh project item-edit`, then verify and report.
3. [x] **Planning skill** — update `.agents/skills/plan-making/SKILL.md` with the Biezoender issue-first workflow, validation items and pitfalls.
4. [x] **Start command** — add `.agents/commands/start.md`: read `AGENTS.md`, make a plan for the branch's issue with the planning skill, ask for approval.
5. [x] **End command** — add `.agents/commands/end.md`: push the current issue branch and open one pull request into `main` (`Closes #<n>`), never merge, never push `main`, no AI attribution.
6. [x] **Claude pointers** — add `.claude/commands/start.md`, `.claude/commands/end.md` and `.claude/skills/project-skills/SKILL.md`, each pointing to `.agents/`.
7. [ ] **Skills lock** — add the `issue-making` entry to `.agents/skills-lock.json`.
8. [x] **AGENTS.md** — add `issue-making` to the skills table, and a "Workflow" section: GitHub issues and project, branch naming, `/start`, `/end`; state that writes to GitHub (issues, project items, PRs) need explicit permission, and that `/end` is that permission for one push and one PR.
9. [x] **Rename the planning skill** — rename `project-planning` to `plan-making` (folder, title, lock entry and every reference), as one change.
10. [ ] **Verify** — read every new file once, check the links between them resolve, and check `/start` and `/end` show up as commands.

## Definition of done

- [ ] `/start` and `/end` exist in `.agents/commands/` with pointers in `.claude/commands/`.
- [ ] The `issue-making` skill creates GitHub issues only, adds them to the GitHub project with its fields set, and uses the format: detailed description, then `## Definition of done`.
- [ ] The planning skill reads the branch's issue and builds the plan's definition of done from it.
- [ ] `AGENTS.md` documents the issue workflow, the commands, and the new skill.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
