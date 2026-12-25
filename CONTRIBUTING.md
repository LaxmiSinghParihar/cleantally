# Contributing

## Branches
- `main`: released code.
- `develop`: integration branch.
- Work on `feature/<name>` or `fix/<name>` created from `develop`.

## Commits
Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`.

## Pull requests
1. Target `develop`.
2. Run `pytest`; all tests must pass, and new behaviour needs tests.
3. Keep SQL in `app/models.py` (and `schema.sql`), and money in integer cents.
4. Describe what changed and why.
