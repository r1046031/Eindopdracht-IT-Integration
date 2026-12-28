# Update and shorten the README

Issue: https://github.com/r1046031/Eindopdracht-IT-Integration/issues/32

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code` skill for the documentation. No MCP server is needed.
- Only `README.md` changes. The code, the briefing, `.env.example` and `AGENTS.md` stay the same.
- The work happens on a branch for issue 32, made from an up-to-date `main`. Creating it needs the user's permission.
- The text is short, plain English, and only states what the code does now.

New order of the README:

1. Title and description
2. Stack
3. How the project works
4. Getting started
5. Source and destination systems
6. Data flow in Azure
7. Deployment
8. Image credits

## Implementation plan

1. [x] **Rewrite the description** — first the assignment: an automated system that gathers public data every day, stores it, communicates asynchronously, and delivers a briefing. Then the app: "Lotad's News Letter", mailed at 07:00 Belgian time to a configurable list of recipients. Then a short list of its contents: weather, what to wear, calendar, commute, news, API App task, Pokémon sets, cat of the day, and the Lotad card alert. Sections that only show on some days are marked as such.
2. [ ] **Replace "Current status" with "Stack" and "How the project works"** — the stack is a short list: Python 3.11+, Azure Functions, Service Bus, Blob Storage, httpx, Pydantic, Jinja2, Gmail SMTP, pytest, OpenTofu and GitHub Actions. The explanation has one or two sentences each on the fetcher, the sender, and the tests, which use fixtures and mocks and need no network or secrets.
3. [ ] **Move and update "Getting started"** — add a short part about `.env` near the start: copy `.env.example` to `.env`, fill in the values, and never commit it. It does not list the variables again; it only says that the preview works without the Gmail and recipient values. Remove the link to "Configuration". The install, preview, send and test commands stay.
4. [ ] **Remove "Configuration"** — the whole section, including the Azure settings table.
5. [ ] **Shorten "Deployment"** — two or three sentences: `.github/workflows/deploy.yml` runs on every push to `main`, runs the tests, and deploys to both Function Apps when they pass. The GitHub variables, secrets and publish profile text go.
6. [ ] **Remove "Repository layout" and "Scope"** — both whole sections.
7. [ ] **Extend "Image credits"** — add that the Lotad image (`lotad_good_morning.png`) was created by the project owner with ChatGPT. The other credits stay.
8. [ ] **Verify** — check that "Source and destination systems" and "Data flow in Azure" kept their content, that every link and path in the README works, that the removed sections are gone, and that `pytest` passes.

## Definition of done

- [ ] The introduction describes the assignment first, then the current app and its contents, and uses the name "Lotad's News Letter".
- [ ] The README has a "Stack" section and a short explanation of the fetcher, the sender and the tests.
- [ ] The "Current status", "Configuration", "Repository layout" and "Scope" sections are gone.
- [ ] The "Deployment" section is a few sentences at most and names no GitHub variables or secrets.
- [ ] "Source and destination systems" and "Data flow in Azure" are still there with the same content.
- [ ] "Getting started" explains how to run the app locally and points to `.env.example` without repeating its variables as a list.
- [ ] "Image credits" says the Lotad image was created by the project owner with ChatGPT.
- [ ] No link in the README points to a removed section.
- [ ] `pytest` passes.
- [ ] No secrets are hardcoded or logged, and only `README.md` changed, apart from this plan.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
