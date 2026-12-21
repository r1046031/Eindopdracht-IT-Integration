---
name: project-planning
description: >-
  Create concise, actionable implementation plans for this repository and guide approval-gated work. USE FOR: when asked to make a plan, or before implementing a requested change under AGENTS.md. DO NOT USE FOR: requirement discovery before the design is settled (use grill-me), or questions about the existing codebase (use grilling).
---

# Project Planning

Create a short, repository-aware plan that makes the intended work, constraints, approval gate, and verification clear. Use this skill for explicit planning requests and for the plan required before implementing a change in this repository.

## When to Use

- The user asks for an implementation plan.
- A requested change requires a plan and approval under `AGENTS.md`.

## When Not to Use

- The requirements or design are still open; settle them with `grill-me` first.
- The user asks a straightforward project question that does not request planning or changes.
- The user explicitly says not to make a plan.

## Workflow

1. **Read the issue.** Find the issue the task belongs to: use the number at the start of the branch name (for example `12-...`) or a number the user gave, and ask the user if neither exists. When the request refers to "this bug", "this issue" or "this task" without describing it, it means the branch's issue: read that issue instead of asking the user to describe it. Read it with `gh issue view <number>` or the GitHub MCP server. Reading is allowed; never write to GitHub without permission. Base the plan's goal, scope, steps and definition of done on the issue's description and its `## Definition of done`. When the issue has no definition of done, derive the items from its description. If there is no issue, say so and base the plan on the user's request.
2. **Check applicable guidance.** Read relevant repository files and check available skills first. Use an applicable skill before consulting an MCP server; consult a configured MCP server only when relevant and needed. Keep research proportional to the task.
3. **Write a concise plan.** Use Markdown with a title, a constraints and guidance section, numbered actionable steps with `[ ]` status markers, and a definition of done as the last section. Put the constraints and guidance section first, directly under the title. Include constraints, dependencies, and verification. Build the definition of done from the issue's own definition of done; when it has none, derive the items from the issue's description or the user's request. Then add the standard items from the plan format. Keep steps small enough to report progress accurately.
4. **Include project guidance.** State that the rules in `AGENTS.md` apply, including its scope limits, and that every commit follows the [committing skill](../committing/SKILL.md). Keep MCP lookups targeted and do not expose credentials or unrelated source.
5. **Save and request approval.** Save the plan under `docs/plans/` with a descriptive filename, including plan-only requests. Present the saved plan and wait for approval before changing implementation files. If the user asked only for a plan, stop after presenting it and keep the saved plan as the deliverable.
6. **Execute approved work.** Follow the approved steps and report changes and verification truthfully. Do not mark a step or item complete if it failed or remains unverified. Ask permission before any Git command or Git-related action outside an approved commit.
7. **Commit each done step.** A step is done once its edit is made and checked. Then tick its checkbox in the plan, summarize what you did and why, propose a short, imperative commit message, and use the available button prompt to ask for explicit yes/no approval to commit the step's changed file(s) together with the updated plan file; wait for the answer. A yes authorizes only that commit, and only those files may be staged. A no means do not commit; continue only if the user otherwise wants the task to continue. The plan may also be committed on its own, for example right after it is saved, with the same approval gate.
8. **Check the definition of done before removing the plan.** Go through the definition of done one item at a time: verify the item, tick it only if it is met, then move to the next. If any item is not met or cannot be verified, stop, report it, and keep the plan. Remove the plan file only when every item is ticked, and only if the user did not ask to keep it; the removal is its own change under the committing skill.

## Committing Plans and Steps

- Committing a done step together with its plan file is the expected exception to the committing skill's one-file-per-change rule; every other rule of that skill still applies.
- Plan files under `docs/plans/` are committed like any other file, after explicit approval.

## Plan Format

```markdown
# <Short task title>

Issue: <GitHub issue link, or "none">

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use relevant skills (`clean-code`, `python-pytest`, `python-api-client`, `azure-functions-python`) and MCP servers as applicable.
- <Task-specific constraints, tests, and dependencies>

## Implementation plan

1. [ ] **<Action>** — <brief description and outcome>
2. [ ] **Verify** — <specific validation>

## Definition of done

- [ ] <Each item of the issue's definition of done, or items derived from its description>
- [ ] `pytest` passes.
- [ ] `python -m src.preview_briefing` runs and the output in `output/` shows the change, when the briefing is affected.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
```

## Validation

- [ ] The plan is based on the issue description and links the issue, or states that there is none.
- [ ] "This bug/issue/task" was resolved to the branch's issue and its description was read, instead of asking the user to describe it.
- [ ] The plan is saved under `docs/plans/` and contains clear, ordered actions.
- [ ] The constraints and guidance section comes first, before the implementation steps.
- [ ] Project constraints, scope limits, the committing skill, relevant skills/MCP use, and specific verification are stated.
- [ ] The plan ends with a definition of done that includes the standard items plus concrete, checkable task-specific criteria.
- [ ] Approval is obtained before implementation changes.
- [ ] Progress markers and verification results reflect what actually completed.
- [ ] Each done step was summarized and offered for commit together with the updated plan file.
- [ ] The plan was removed only after every definition-of-done item was verified and ticked, one by one.

## Common Pitfalls

| Pitfall | Solution |
|---|---|
| Starting implementation after presenting a plan but before approval | Stop and wait for explicit user approval. |
| Using generic steps that do not identify project constraints | Inspect the relevant code and state applicable architecture, testing, and dependency requirements. |
| Treating a plan-only request as permission to implement | Present and save the plan, then stop. |
| Planning from the user's one-line request while an issue exists | Read the issue description first and plan from it. |
| Asking the user to describe "this bug" while the branch names an issue | Read the branch's issue description and plan from it. |
| Leaving out the definition of done because the issue has none | Derive the items from the issue's description. |
| Planning work outside the scope in `AGENTS.md` | Leave Azure resources, hosting configuration, and deployment to the owner; name any needed setting instead. |
| Leaving out the definition of done, or putting it before the steps | End every plan with a definition of done. |
| Writing vague criteria such as "it works" | Use specific, verifiable conditions. |
| Marking validation complete after a failed or unavailable check | Report the failure or limitation accurately and leave the step incomplete. |
| Declaring the work finished with unchecked definition-of-done items | Check each item, or report which ones are not met. |
| Deleting the plan while a definition-of-done item is unticked | Verify and tick each item in order; keep the plan if any item fails. |
| Committing a done step without its updated plan file | Ask to commit the step's file(s) and the plan file together. |
| Calling an unrelated MCP server to satisfy a checklist | Use a configured MCP server only when relevant; state when no lookup is needed. |
