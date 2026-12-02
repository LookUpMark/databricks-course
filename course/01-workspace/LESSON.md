# Assignment 01 — Workspace & Notebooks

[Worked example](solution.py)

## Learning goals

- Locate and identify a notebook in the Workspace and explain where its cells run.
- Distinguish source, runtime, governed data, and job parameters.
- Reproduce a simple parameterized run and collect evidence that can be shared.

## Before you start

Open the [assignment notebook](databricks_notebook_source.py) in your Databricks workspace and attach compute you have permission to use. Run its cells in order; it creates no Unity Catalog objects. Listing workspace assets from Python depends on support for Workspace Files and the selected environment. To list notebooks as workspace files, use Databricks Runtime 16.2 or newer, or serverless environment 2 or newer. If listing is unavailable, use the Workspace browser and record the limitation. See [Workspace Files limitations](https://docs.databricks.com/aws/en/files/workspace#limitations).

## 1. Keep these workspace layers separate

| Layer | What it contains | What this assignment observes |
|---|---|---|
| Workspace | Notebooks, folders, Git folders, and workspace files. It organizes code and collaboration. | The notebook's workspace path and folder permissions. |
| Compute | The process and runtime that execute notebook cells. An interactive notebook is attached to selected compute; a job task starts through a job's configured compute and identity. | Compute type/version, Spark version, and Python version are separate facts. |
| Data | Governed tables and files. Unity Catalog tables hold tabular data; Volumes govern files. | This assignment creates no data objects. |
| Notebook parameters | Widgets expose inputs to interactive runs and job tasks. | The same cell reads the widget value each time it runs. |

A Workspace path such as `/Workspace/Users/<workspace-user>/...` identifies code, not a place to store governed data. A Volume path such as `/Volumes/<catalog>/<schema>/<volume>/...` addresses files protected by Unity Catalog. `%fs` and `dbutils.fs` are access interfaces; they do not make Workspace files, DBFS, and Volumes the same storage layer.

The layers also differ in where they physically run. The web application you open is part of Databricks' control plane, which runs in a Databricks-managed cloud account. Classic compute runs its processes in your own cloud account, in the classic compute plane, while serverless compute runs in a Databricks-managed serverless compute plane. Recording the compute type therefore records where the work happened, not just which versions answered. See [Databricks architecture](https://docs.databricks.com/aws/en/getting-started/high-level-architecture).

Interactive notebook state and a job run are separate executions. A job receives its configured parameters and run identity; it does not inherit values or Python variables from an interactive session. %run evaluates another notebook in the current context, while dbutils.notebook.run starts a separate nested execution and returns an exit value.

A job task can also run on job compute that the scheduler creates when the run starts and terminates when the run finishes, rather than on a shared interactive cluster, which is one more way a job run differs from an interactive attachment.

Further viewing: a community [overview and workspace walkthrough](https://www.youtube.com/watch?v=LqDuKCab1s4) shows the workspace layers, the control and compute planes, and how job compute is created for a run and terminated afterwards.

## 2. Follow a notebook from source to execution

A notebook source export is a text representation of cells. The `# Databricks notebook source` header identifies the format, `# COMMAND ----------` marks a cell boundary, and `# MAGIC %md` marks a Markdown cell in a Python source export. These comments have meaning for Databricks import. Running the file as plain Python does not reproduce the notebook experience or create the Spark session and widgets used here.

Keep the versioned source and the attached environment together in your run notes. The file captures the code and cell order. The selected compute determines which Python packages, Spark behavior, and notebook APIs the code can use. Publishing a change to source control does not rerun an interactive session, and editing a variable in a session does not update the source file.

Notebook cells share execution state within an interactive session. For instance, the listing cell assigns `username` and the widget read assigns `name`. Running a later cell successfully after a prior run can depend on variables you created earlier. When handing off a notebook, read it top to bottom and identify cells that set up state before cells that consume it. A top-to-bottom run on fresh compute is a stronger reproducibility check than rerunning the last cell.

## 3. Trace the input from the widget to the result

A widget defines a named input. The first widget cell creates `name` with `Learner` as its default and the following cell calls `dbutils.widgets.get("name")` at execution time. Enter two different values and rerun the reader after each change. The two greetings demonstrate that the output depends on the argument and that the notebook source can stay the same between runs.

`dbutils` is the notebook toolbox: `dbutils.widgets` for parameters, `dbutils.fs` for files, `dbutils.secrets` for credentials and `dbutils.notebook` for workflow helpers.

Use the same input name in a Lakeflow Jobs task when this pattern is automated. A job task resolves its own configured parameters and starts with its own execution context. For meaningful inputs such as a destination schema, validate the value before starting work and report which target the run selected. In this exercise the value is merely displayed; pick a synthetic value you can safely include in evidence.

Choose a notebook composition mechanism based on the contract you need.

| Mechanism | What the caller gets | Example decision |
|---|---|---|
| `%run` | Definitions from the referenced notebook evaluated in the calling context | Load a small set of shared helpers in an interactive lab. |
| `dbutils.notebook.run` | A nested execution with input arguments and a returned exit string | Run a parameterized notebook and consume a short completion result. |
| Lakeflow Jobs tasks | A stored graph with task settings and observable runs | Schedule several dependent notebooks with task-level run history. |

For shared production code, a source module can make dependencies explicit as imports. A job task can call the module or notebook that contains the entry point. Topic 09 uses that separation to make job configuration and task logic individually inspectable.

## 4. Diagnose paths and environment differences

The workspace breadcrumb is evidence of where the notebook lives. The runtime output identifies the versions of the Spark and Python processes that answered the commands. Use both observations because a correct breadcrumb says nothing about whether compute ran a cell. On classic compute record the Databricks Runtime version shown in the selector. On serverless record the environment version. Keep both separate from the printed language and Spark versions.

The listing cell uses `Path("/Workspace/Users")` and looks up the current identity with Spark SQL. A file listing failure can reflect support or permissions for that path on the attached compute. If the runtime query succeeds and only the listing fails, the Workspace UI path is the useful fallback. If the runtime query itself cannot execute, resolve compute attachment before comparing paths.

A workspace file path is suitable for source files. A Unity Catalog Volume is a separate choice for file data. The local working directory of a Python process can change with the execution environment, so avoid using an incidental relative path as a long-lived data address. In the next topic you will use a fully qualified Volume path to make the data location explicit.

## 5. Guided walkthrough

1. In the Workspace browser, open **Workspace** and locate this notebook under your user folder. Right-click the notebook and choose **Copy > Path** to inspect its full path. In saved notes, represent it with `/Workspace/Users/<workspace-user>/...` rather than your actual account name or path.
2. Select available compute in the notebook compute selector and wait until it is attached. Run **Exercise 1 — inspect the runtime**. Record the compute type and its version separately: Databricks Runtime for classic compute, or the serverless environment version for serverless compute. Also record the Spark and Python versions printed by the notebook as separate values.
3. Workspace files hold notebooks and ordinary files; they are not DBFS. For governed data files use a Unity Catalog Volume (`/Volumes/<catalog>/<schema>/<volume>/...`) with the required `USE CATALOG`, `USE SCHEMA`, and volume privileges. `%fs` and `dbutils.fs` are interfaces, not equivalent storage systems. If your user folder cannot be listed from Python, use the Workspace UI: click **Workspace** in the left sidebar, open **Users**, then your user folder. To get a notebook path, right-click it in the Workspace browser and choose **Copy > Path**.
4. Run **Exercise 3 — widgets**. It creates a text widget named `name` with the default `Learner`; enter a different value in the widget panel and rerun the greeting cell. Change the value again and rerun to confirm the input is read at execution time. The [sample job YAML](../../resources/sample_job.job.yml) shows how Jobs passes parameters to its notebook task.
5. Read the `%run` and `dbutils.notebook.run` explanation. `%run` includes another notebook in the current context; `dbutils.notebook.run` starts a nested execution and returns its exit value. Write one sentence about when you would use each.
6. Run the notebook-path cell and compare its result with the workspace breadcrumb. Note whether they differ; do not save the actual path in shared notes.
7. Complete the deliverable cell at the bottom with a redacted workspace path and the compute/runtime, Spark, and Python versions from your run. Keep the actual path in the workspace UI only.

## Check your work

You should have a redacted workspace path, separate compute environment, Spark and Python versions, a greeting using your widget value, and a written distinction between `%run` and nested notebook execution. If listing from Python is unavailable, right-click the notebook in the Workspace browser and choose **Copy > Path**. Record only the error class or feature limitation, without workspace-specific values.

Explain which observation comes from source, which comes from the attached compute, and which comes from the widget. Confirm that the two greeting outputs use different values and that your recorded path contains `<workspace-user>`.

## Deliverable

Record a redacted notebook path (for example, `/Workspace/Users/<workspace-user>/...`), compute type/version, Spark version, Python version, and one difference between interactive attachment and job execution. Keep full paths only in your workspace copy; redact them before exporting or sharing.

## Cleanup

This assignment creates no persistent workspace objects. Detach compute when you finish if you do not need it.
