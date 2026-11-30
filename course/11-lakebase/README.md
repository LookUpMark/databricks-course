# Assignment 11 — Lakebase

Inspect Lakebase projects and understand Unity Catalog-to-Postgres synced tables. Free Edition learners reuse the account's one project or, if none exists, create it through **Lakebase Postgres** → **New project**. Learners in shared workspaces use an assigned project.

## Materials

- [Step-by-step lesson](LESSON.md)
- [Databricks notebook](databricks_notebook_source.py)
- [Worked solution and example deliverable](solution.py)
- [CLI project request JSON](project-request.json), used by the PowerShell create-project command from the repository root

## Exercise and deliverable

Follow the lesson, complete the notebook exercises, and submit the requested evidence:

- Executed notebook: the synthetic UC table and synced-table checklist in a Markdown cell with
  the applicable project path (existing or newly created Free Edition project, assigned shared-workspace project, or unavailable), redacted project/branch/table references, or why Lakebase/sync work was skipped.
- One markdown cell: where would you put this in a real system — which tables become synced
  (read-only snapshots) and which stay in Postgres as the source of truth?
