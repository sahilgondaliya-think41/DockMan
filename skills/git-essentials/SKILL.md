---
name: git-essentials
description: Use Git safely for repository tasks, including branch setup, history inspection, change review, verification, commits, and pushes by autonomous agents.
metadata:
  short-description: Safe and clear Git workflow for agents
---

# Git Essentials for Autonomous Agents

Use this skill when a task requires Git operations or changes to a repository's history. Follow repository-specific contribution rules and the user's instructions first. Inspect the current worktree before taking actions, and preserve changes made by the user or other agents.

## Before Editing

Check the current branch, worktree status, remotes, and recent history. Read relevant commit history when modifying existing code because it may explain current design choices. Pull recent changes before significant work when the current branch and remote setup make that safe and appropriate. Never discard or overwrite local work to make the worktree clean.

Create or verify a task-specific branch for feature work. Use a descriptive name such as `feature/dealer-supplier` or `fix/order-validation`. Do not do feature work directly on `main` or `master`. If branch creation is blocked by repository state or the user explicitly directs another workflow, explain the constraint and continue only in a way that preserves existing changes.

## Make and Verify Changes

Keep changes focused on one logical outcome. Avoid mixing unrelated fixes into a commit. Use `.gitignore` for generated output, logs, local configuration, and environment files. Inspect `git status` and the complete diff before committing. Run the relevant project tests, lint, and type checks. Do not commit changes that have not been checked when checks are available, or bypass required checks to force a commit through.

Keep each commit reversible and usable where practical. Use concise, descriptive, scoped commit subjects in the form `type(scope): summary`, for example:

```text
feat(dealer): add supplier lookup port
fix(auth): handle expired authorization
```

Only commit changes you understand. Never stage unrelated pre-existing changes. Do not commit `.env` files, credentials, API keys, passwords, tokens, certificates, generated dependencies, or build output.

## Shared History and Collaboration

Do not casually use `git reset --hard`. Never force-push to shared or protected branches. Do not rewrite shared history with rebase, reset, or filter-branch. Do not squash or rewrite commits that another agent may depend on. Understand existing edits before changing the same files, and coordinate ownership when several contributors are working in parallel. Git branch movement does not replace sound module boundaries.

Push only the intended branch and only when authorized by the user or task. Before pushing, confirm the branch and remote. Prefer a pull request for review and merging when the project uses that workflow. Create tags or releases for meaningful milestones when requested or established by project practice.

## Workflow

1. Understand the task and inspect status, branch, remotes, and relevant history.
2. Choose or create a descriptive task branch, preserving all existing work.
3. Implement one coherent change and run the relevant checks.
4. Review the full diff and stage only task-related files.
5. Commit with a descriptive scoped message.
6. Push the intended branch when authorized, then report the branch, commit, checks, and any remaining limits.

A clear Git history should let the next human or agent understand what changed, why it changed, and which part of the project it affects.
