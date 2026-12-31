# Repository Guidelines

## Project Structure & Module Organization

The current `dock_talk` workspace has no visible application source, tests, or assets. When adding the first module, keep related code together and document the location of source files, tests, and any fixtures or assets in the root README. Keep generated build output and local configuration out of version control.

## Build, Test, and Development Commands

The workspace has no build manifest or task runner configuration. When introducing tooling, document the dependency installation, local run, build, and test commands in the README. For each command, include the working directory and any required runtime version or configuration. Update those examples whenever a command changes.

## Coding Style & Naming Conventions

Match the indentation, naming, and file layout of neighboring code once those conventions exist. Use descriptive names that reflect each module’s purpose. If you add a formatter or linter, check in its configuration and document how to run it locally.

## Testing Guidelines

The workspace has no configured test framework or coverage threshold. When adding behavior, include tests for the expected result and relevant edge cases. For a bug fix, cover the failure that prompted the change. Follow the chosen framework’s test discovery conventions and document how to run a focused test and the full suite.

## Commit & Pull Request Guidelines

Git history is unavailable in this workspace. Use short, imperative commit subjects such as `Document local setup`. In a pull request, explain what changed and why, list the checks you ran, and link the related issue if one exists. Include screenshots when a change affects the interface.
