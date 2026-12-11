---
name: committing
description: >-
  Enforce the repository commit cadence and approval gate. USE FOR: immediately after adding any file, deleting any file, or making a significant edit such as adding or removing a function or method, adding a briefing section or template block, or changing behavior, an API client, an advice rule, or configuration; also before any git commit. DO NOT USE FOR: read-only work, whitespace or comment-only cleanup, generated output, or changes that are already committed.
---

# Committing

This skill makes every qualifying change pass through one gate: describe the change, propose the exact commit message, get explicit approval, then commit only the approved change. It prevents bundled commits, silent commits, and commits made before the user has seen the message.

## Git Rules

These rules come from the hard rules in `AGENTS.md` and apply at every step of this skill.

- **Read-only Git commands are allowed** without asking: `git status`, `git diff`, `git log`, `git show`, `git branch --list`, and similar.
- **Every Git command that changes state needs explicit permission first.** This includes `git add`, `git commit`, `git commit --amend`, creating, switching, renaming, or deleting branches, `merge`, `rebase`, `cherry-pick`, `reset`, `revert`, `stash`, `tag`, `fetch`, `pull`, `push`, and changes to Git config or remotes.
- **A commit approval covers only that commit.** It allows staging the files of that one change and running `git commit` with the approved message. It does not allow pushing, branching, amending, or any other Git action.
- **Never create, update, merge, or close pull requests or issues** without explicit permission, whether through `gh`, an MCP server, or any other tool. The same applies to every other write to GitHub.
- **The user is the only author.** Commits are made as `r1046031`. Never add a `Co-Authored-By` trailer or any other co-author or AI attribution to a commit message or pull request; commit exactly the approved message.
- **GitHub Actions files** may only be changed after explicit permission.

## When to Use

- Immediately after a new file is added.
- Immediately after a file is deleted.
- Immediately after a significant change to an existing file: a new or removed function or method, a new briefing section or template block, or a change to behavior, an API client, an advice rule, a constant, or configuration.
- Before any commit operation.

## When Not to Use

- Read-only inspection, searching, or answering questions.
- Whitespace-only or comment-only cleanup that changes no behavior.
- Generated output such as `__pycache__/`, `.pytest_cache/`, preview files in `output/`, or the local set snapshot JSON.
- Work that has already been committed.

## Inputs

| Input | Required | Description |
|---|---|---|
| qualifying change | Yes | The single added file, deleted file, or significant edit just made. |
| approved commit message | No | Only present after the user answers yes; otherwise draft it in step 2. |

## Workflow

1. **Identify one qualifying change.** Use `git status --short` and `git diff`, plus the edits just made. Treat each added file and each deleted file as its own change. Treat a significant edit as its own change. Do not combine multiple files into one change.
2. **Draft one message.** Write a short, imperative, lowercase commit message that describes only this change, matching the repository's style, for example `add hourly temperature to weather client`.
3. **Ask for approval.** Use the available button prompt. Show the exact proposed message and ask a clear yes/no question. Do not stage or commit before the answer.
4. **On yes:** stage only the files for this change and commit with the approved message. Verify with `git status --short` and `git log --oneline -1`.
5. **On no, unanswered, or a different answer:** do not stage and do not commit. Report that nothing was committed, and continue only if the user asks.
6. **Stop before further edits.** Wait for the approval decision before making another change.
7. **Stop after the commit.** Do not push, open a pull request, or run any other state-changing Git command unless the user explicitly asks for it and approves it.

## Validation

- [ ] The exact commit message was shown to the user before any staging or committing.
- [ ] An explicit yes was received; no commit happened on no, unanswered, or an unrelated answer.
- [ ] Only the approved change was staged; no unrelated files were included.
- [ ] After yes, `git log --oneline -1` shows the approved message.
- [ ] The commit message has no `Co-Authored-By` trailer or AI attribution.
- [ ] No state-changing Git command other than the approved stage and commit was run.

## Common Pitfalls

| Pitfall | Solution |
|---|---|
| Bundling several new files into one commit | Ask and commit once per added or deleted file. |
| Staging before asking | Show the message and wait for yes first. |
| Vague message such as `updates` | Name the specific change in a short imperative sentence. |
| Treating a small template or advice tweak as trivial | A new section or changed rule is still a significant change; run the skill. |
| Committing generated output | Exclude `__pycache__/`, `.pytest_cache/`, `output/`, and local snapshot files. |
| Committing secrets | Never stage `.env` or `local.settings.json`; only `.env.example` holds placeholders. |
| Continuing to edit while waiting | Stop until the user answers. |
| Pushing or opening a PR right after an approved commit | A commit approval is not push or PR approval; ask separately. |
| Creating or switching a branch to start the work | Ask for permission before any branch command. |
| Adding a `Co-Authored-By` trailer by default | Omit all co-author and AI attribution lines. |
