# Repository Guidelines

## Project Structure & Module Organization

This checkout currently contains no source files, tests, or assets. As the project is added, keep production code in a clearly named source directory (for example, `src/` or `backend/`), tests in `tests/`, and static resources in `assets/`. Group related modules by feature and update this guide when the layout changes. Avoid committing generated files unless they are required to build or run the project.

## Build, Test, and Development Commands

No build system or development commands are configured yet. When adding one, provide reproducible setup and run commands in the project README and keep dependency manifests and lockfiles in the repository. Use the project's documented test command before submitting changes; do not assume a particular language or package manager until one is selected.

## Coding Style & Naming Conventions

Follow the formatter and linter adopted by the project, and run them before opening a pull request. Use descriptive names that match the language's conventions, keep modules focused, and prefer small changes that are easy to review. Add configuration for formatting and linting alongside the relevant dependency manifest.

## Testing Guidelines

There is no test framework or coverage requirement configured. Add tests with new behavior and bug fixes, place them under `tests/` (or the framework's standard location), and use clear names that describe the behavior being checked. Document how to run the suite when introducing it.

## Commit & Pull Request Guidelines

No Git history is available here to establish a commit-message convention. Use concise imperative commit subjects (for example, `Add resume upload validation`). Pull requests should explain the change and its motivation, list relevant verification commands and results, link related issues when applicable, and include screenshots for user-facing changes.

## Security & Configuration

Keep credentials and local environment files out of version control. Provide a sanitized `.env.example` if configuration is introduced, and document required variables without including secret values.
