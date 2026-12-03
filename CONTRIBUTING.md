# Contributing

> **Status: PROPOSED** (decision log P-17 / O-19). `GIT_WORKFLOW.md` currently describes
> pushing directly to `main`. Once the team approves this workflow, `main` should be
> protected on GitHub so changes can only arrive through reviewed pull requests.

## The workflow

1. **Update `main`:** `git checkout main && git pull`
2. **Create a branch for one small task:** `git checkout -b task/1.2-core-plumbing`
   (names: `task/…`, `fix/…`, `docs/…`)
3. **Make the change, with tests.** Every business rule needs at least one test.
4. **Check locally (inside `backend/`):**
   ```bash
   uv run ruff format .
   uv run ruff check .
   uv run pytest
   ```
5. **Commit with a clear message:** `git add <files>` then `git commit -m "Add health endpoint"`
6. **Push and open a pull request:** `git push -u origin <branch-name>`, then open the PR on GitHub.
7. **Wait for CI to pass and at least one reviewer to approve**, then merge.

## Rules

- Keep pull requests small (ideally under ~300 changed lines) so they can be reviewed properly.
- Never commit `.env`, passwords, API keys, or real student/teacher data. **This repository is public.**
- Never edit `uv.lock` by hand; use `uv add` / `uv remove`.
- Never change a migration that has already been merged; create a new one instead.
- Do not turn an open question into a decision in code. If a rule is unclear, check
  `docs/13-decisions-log.md` and ask.
- Use clear, descriptive names. Prefer simple code the whole team can read.
