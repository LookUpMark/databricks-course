# Assignment 02 — Unity Catalog

[Worked example](solution.py)

## Learning goals

- Choose a managed table or Volume based on how consumers will access data.
- Explain how object names, ownership and grants control each step.
- Verify the table and file independently and plan their handoff.

## Before you start

Open the [assignment notebook](databricks_notebook_source.py) in the workspace, attach Unity Catalog-compatible compute, and run the setup cells. Enter your assigned catalog and personal scratch schema in the `catalog` and `schema` widgets; both default to empty because the notebook writes objects. You need `USE CATALOG` and `USE SCHEMA`, plus `CREATE TABLE` and `CREATE VOLUME` on the lab schema. Reading and writing files requires `READ VOLUME` and `WRITE VOLUME`, supplied by ownership or grants. See [volume privileges](https://docs.databricks.com/aws/en/volumes/privileges). If the schema already exists and you are allowed to use it, no schema creation privilege is needed. Do not use a production schema.

## 1. The Unity Catalog object and permission model

Unity Catalog uses a three-level namespace: catalog → schema → object. The final object can be a table, view, volume, function, or another securable. A fully qualified table name such as <catalog>.<schema>.sample_features says which governed object a query reads or changes.

That namespace sits inside a metastore, the top-level Unity Catalog object. A metastore is scoped to a single cloud region; an account has one metastore per region, and the workspaces attached to it share its catalogs and privilege grants. Data isolation typically begins at the catalog, not at the metastore, which is why this lab names its catalog and schema explicitly on every object. See the [securable objects reference](https://docs.databricks.com/aws/en/data-governance/unity-catalog/securable-objects).

Permissions have two parts. Usage on the parent catalog and schema lets a principal reach an object; an operation privilege on the object controls what it can do. For example, reading a table requires USE CATALOG, USE SCHEMA, and SELECT. Creating a table requires the parent usage privileges and CREATE TABLE on the schema. Possessing MANAGE or object ownership is different from having permission to read or modify the data.

| Object | Stores | Lifecycle |
|---|---|---|
| Managed table | Structured rows in a supported table format, with Unity Catalog managing the data location and lifecycle. | Dropping it removes its managed data after the applicable retention behavior. |
| Volume | Non-tabular files such as JSON, CSV, images, or model files, accessed by path. | A managed volume is governed and its files are managed by Unity Catalog. |
| External table or volume | Data at a location selected by the organization. | Unity Catalog governs Databricks access; the cloud location and file lifecycle remain external. |

Use a table for tabular data and a Volume for files. This lab creates a managed table and managed Volume in a personal scratch schema. The table write uses overwrite, so rerun it only when you own the assignment table. Keep the Volume for later topics; its cleanup cell is intentionally deferred.

Managed objects get their storage location through an inheritance chain. Managed storage can be declared at the metastore, catalog, or schema level, and data is written to the lowest available location in that hierarchy, so a schema without its own storage inherits its catalog's. Databricks recommends giving preference to catalog-level storage; that is what `DESCRIBE EXTENDED` is reporting as "managed" in this lab.

See [Unity Catalog permissions](https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/permissions-concepts), [managed and external tables](https://docs.databricks.com/aws/en/data-governance/unity-catalog/best-practices#managed-and-external-tables), and [Volumes](https://docs.databricks.com/aws/en/volumes).

Further viewing: the Data + AI Summit session [Unity Catalog Deep Dive: Practitioner's Guide to Best Practices and Patterns](https://www.youtube.com/watch?v=Xm2H3qlmgdo) walks metastore setup, admin roles, storage credentials and external locations, and managed storage inheritance, and the official [Unity Catalog: Setting Up Volumes](https://www.youtube.com/watch?v=j_yfuLDbyN4) demo creates managed and external volumes in Catalog Explorer.

## 2. Choose by access pattern and ownership

A table has a row and column contract. A SQL consumer can select a subset of columns, aggregate by a key or inspect metadata through the catalog. In this example, `sample_features` contains 100 synthetic rows with the columns `id`, `value`, and `label`. Use a Volume when the consumer needs a file such as a CSV, JSON document or model asset at a path. A file in a Volume becomes queryable as a table only when a separate process reads it and publishes rows.

A managed object ties storage management to Unity Catalog and fits a lab with a dedicated owner and cleanup lifecycle. An external object points to an organization-managed location. Before using external storage, identify the owner of the cloud location, where consumers will access the data, and who can delete the underlying files. Dropping external metadata is a distinct action from managing those files.

An external volume is registered against an existing cloud object storage path rather than created inside Unity Catalog-managed storage, and setting up that path — its storage credential and external location — is an administrator-level step, which is why this lab uses a managed volume: its only prerequisite is the schema.

Follow the name through each call. The SQL identifier is `<catalog>.<schema>.sample_features`. The file path is `/Volumes/<catalog>/<schema>/playbook_files/hello.txt`. The setup cell validates the namespace before writes. The table write uses an explicit fully qualified name, and the Volume file operation includes the namespace in the path. Review both before a rerun.

## 3. Map privileges to actions

Resolving an object and operating on it are separate checks. A user with `USE CATALOG` and `USE SCHEMA` can reach permitted objects in the namespace. Table readers also need `SELECT`, while Volume readers need `READ VOLUME`. Creating a table or Volume delegates a different action at the schema level. Updating an existing object can require additional rights. A teammate asked to review the resulting rows and file needs read permissions appropriate to each object.

| Operation | Evidence to collect |
|---|---|
| Resolve the schema | The notebook shows the expected scratch schema and you can locate it under the intended catalog. |
| Write the table | `DESCRIBE EXTENDED` identifies the result as managed and shows the expected columns. |
| Inspect grants | `SHOW GRANTS` or the catalog Permissions panel is visible to an authorized principal. |
| Write and read the Volume file | The browser shows `hello.txt` and the notebook reads the expected text. |

Grant inspection may be restricted even when the data operation works. Record the identity, operation, and error class separately if an operation is denied. Use the exact catalog and schema only in your workspace notes. Export placeholder paths in the exercise deliverable.

## 4. Plan reruns and downstream use

The table uses overwrite and the file write replaces `hello.txt` at the named path. Confirm the schema is yours and that each existing object is the lab artifact before repeating the write. For example, an unrelated table with the same unqualified name in another schema should stay outside the scope because the notebook uses a fully qualified identifier.

The file is also an input for topic 10. Treat that dependency as part of the output contract and retain the Volume through the CLI exercise. A successful Volume write gives you a known read target for the CLI. Keep the table and its file evidence separate in your deliverable so a reviewer can reproduce each access check.

When both exercises are complete, identify the two objects by fully qualified name and review cleanup with the owner. The enclosing schema can hold other assignment objects and remains the workspace for later topics.

## 5. Guided walkthrough

1. In the left sidebar click **Catalog**, select the assigned catalog, and note the current context. In the notebook enter the catalog and personal scratch schema widgets (simple SQL identifiers only).
2. Run the validation/context cell. If the schema exists and access is allowed, use it. If it does not exist and you have `CREATE SCHEMA` on the catalog, open **Catalog → your catalog → Create schema**, enter your unique lab schema name, and save. Otherwise ask your administrator to create it. Confirm the fully qualified schema.
3. Run **Create a managed table with synthetic rows**, then the `DESCRIBE` cells. Confirm the fully qualified `sample_features` table name and that its type is managed. Rerunning overwrites `sample_features`; use a table you own or confirm you have the privileges to replace it.
4. Run the grants cell. Review the effective privileges returned for the schema; if access is denied, note the error class and ask the workspace administrator for the required catalog/schema permissions. Do not copy workspace-specific values from the error into shared notes.
5. Run **Create and use a governed Volume** to create `playbook_files` and write/read `hello.txt`. In Catalog Explorer, navigate to the catalog, scratch schema, then `playbook_files`. Confirm the file appears; its path follows `/Volumes/<catalog>/<schema>/playbook_files/hello.txt`. Replace each angle-bracket item with the actual widget value; the brackets are notation, not part of the path.
6. Add a Markdown cell at the end with the redacted table and volume paths (for example, `<catalog>.<schema>.sample_features` and `/Volumes/<catalog>/<schema>/playbook_files/hello.txt`) and why managed tables suit scratch or curated data.

## Check your work

The fully qualified schema is correct, the table is reported as managed, and the sample file can be read from the Volume. Grant inspection may require additional permissions.

Check that the table is managed and in the assigned schema, then independently read `hello.txt`. Explain why observing one successful read does not prove access to the other object.

## Deliverable

Keep executed outputs in the workspace and record only redacted table and volume paths plus one sentence on why managed tables are preferable for scratch/curated data. Do not save your actual catalog or schema names in shared notes.

## Cleanup

Keep the Volume and its `hello.txt` file through topic 10. After the dependent labs and after saving your evidence, uncomment and run the notebook cleanup cell to drop only the assignment's `sample_features` table and `playbook_files` Volume. Keep your personal scratch schema. Volume deletion requires appropriate privileges; if denied, ask its owner or administrator to remove it.
