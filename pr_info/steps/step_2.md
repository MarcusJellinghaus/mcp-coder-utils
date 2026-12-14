# Step 2 — CI pylint with `--jobs 0`

See `pr_info/steps/summary.md` for context (issue #98, decision 5).

## LLM prompt

> Read `pr_info/steps/summary.md` and this file (`pr_info/steps/step_2.md`). Implement only this step: change the `pylint` entry of the `test` job matrix in `.github/workflows/ci.yml` as specified below, run the project's checks, and make exactly one commit.

## WHERE

- `.github/workflows/ci.yml`, job `test`, `strategy.matrix.check`, the `pylint` entry.

## WHAT

Replace:

```yaml
          - {name: "pylint", cmd: "pylint --version && pylint ./src ./tests"}
```

with:

```yaml
          - {name: "pylint", cmd: "pylint --version && pylint --jobs 0 ./src ./tests"}  # configuration via pyproject.toml; --jobs 0: runners aren't shared
```

## HOW

- Keep the entry's position in the matrix, its name `pylint`, and the default `.[dev]` install (no `install:` key).
- The targets stay `./src ./tests`.
- Leave every other job and comment unchanged, including "Architecture checks - only run on pull requests".

## ALGORITHM

```
locate the pylint matrix line in the test job
insert "--jobs 0 " before "./src ./tests"
append the trailing comment
run the project's checks; commit
```

## DATA

None.

## Tests

None: no test pins `ci.yml`. CI on the pushed branch verifies the change (manual check after merge).

## Commit message

```
ci: run pylint with --jobs 0

GitHub runners aren't shared, and parallel results are identical
(mcp-tools-py#333).
```
