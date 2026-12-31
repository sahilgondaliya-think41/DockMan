# Repository Guidelines

## Before Making Changes

- Read `README.md` for project setup and development commands.
- Inspect the worktree and relevant history before editing. Preserve existing user or agent changes.
- Identify the owning module before implementing behavior. Reuse its public APIs and ports. Do not import another module's internal files. See `skills/scalable-modular-monolith/SKILL.md` for boundary rules.
- Use a descriptive task branch for each feature or fix. Do not make feature changes directly on `main`.

## Implementation and Verification

- Keep each change focused on one coherent outcome and follow conventions in nearby code.
- Add comments for non-obvious behavior or constraints. Add file-level descriptions only when a file's purpose is not clear from its name and contents.
- Add or update tests for changed behavior and relevant edge cases. Run the relevant project checks documented in `README.md` before committing.
- Review `git status` and the full diff before staging. Stage only files related to the task.

## Git and Collaboration

- Use concise, descriptive commit subjects, preferably in `type(scope): summary` form, such as `fix(auth): handle expired authorization`.
- Never commit secrets, `.env` files, credentials, generated dependencies, or build output.
- Do not overwrite another contributor's work, force-push shared branches, or rewrite shared history.
- Ask the user before creating a pull request. Push only the intended branch when the task authorizes it.
- Read `skills/git-essentials/SKILL.md` for the complete Git workflow.
