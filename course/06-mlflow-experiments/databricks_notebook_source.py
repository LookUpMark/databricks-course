# Databricks notebook source
# Assignment 06 — MLflow Experiments.
# Trains 3 tiny scikit-learn models with autologging, finds the best run with
# search_runs, and logs an artifact. Optional: register to Unity Catalog.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 06 — MLflow Experiments
# MAGIC
# MAGIC Train and log three logistic-regression models on a synthetic dataset, then pick the best run by `cv_auc`.
# MAGIC
# MAGIC Theory, prerequisites and detailed guidance: `LESSON.md`.
# MAGIC
# MAGIC Environment: notebook compute with MLflow 3 and scikit-learn, and an identity that may create an experiment
# MAGIC under its own user folder.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 1 — Set the experiment
# MAGIC
# MAGIC 1. Run **Exercise 1 — experiment setup** and confirm the path it prints: it sits in your own user folder.
# MAGIC 2. Keep that experiment for all the steps below; do not switch to a different one.
# MAGIC
# MAGIC Repeating the whole exercise? Start again from this cell, so that the new runs get a new session ID.

# COMMAND ----------
# DBTITLE 1,Exercise 1 — experiment setup
from uuid import uuid4

import mlflow

# Builds the experiment path from the signed-in user, so the experiment sits in that user's own folder.
current_user = spark.sql("SELECT current_user() AS user").first()["user"]
EXPERIMENT_PATH = f"/Users/{current_user}/databricks-course-experiments"
experiment = mlflow.set_experiment(EXPERIMENT_PATH)
# New session ID for this notebook run; the training cell tags each run with it and the search cell filters on it.
session_id = uuid4().hex
print(f"Experiment: {EXPERIMENT_PATH}")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 2 — Train three runs and find them in the UI
# MAGIC
# MAGIC 1. Run **Exercise 2 — three training runs** once: it creates `logreg-c0.1`, `logreg-c1` and `logreg-c10`.
# MAGIC 2. Open **Machine Learning → Experiments** and click the experiment at the path printed in Step 1.
# MAGIC 3. Confirm all three runs are listed and share one `course_session` tag, then compare their `cv_auc` values.

# COMMAND ----------
# DBTITLE 1,Exercise 2 — three training runs
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score

# Turns on autologging without model logging: each model is logged explicitly further down.
mlflow.sklearn.autolog(log_models=False)

# One fixed synthetic dataset (500 observations, 10 features, fixed seed), shared by the three runs.
X, y = make_classification(n_samples=500, n_features=10, random_state=42)

# One run per regularization value; the run name drops trailing zeros from it, as in logreg-c1.
for regularization in [0.1, 1.0, 10.0]:
    with mlflow.start_run(run_name=f"logreg-c{regularization:g}") as run:
        # The session tag lets the search cell pick only the runs started by this notebook run.
        mlflow.set_tag("assignment", "06-mlflow")
        mlflow.set_tag("course_session", session_id)
        model = LogisticRegression(C=regularization, max_iter=200)
        # Mean ROC AUC over five folds: the metric that decides which run wins.
        auc = cross_val_score(model, X, y, cv=5, scoring="roc_auc").mean()
        # Refits the estimator on all observations; this fitted model is the one that gets logged.
        model.fit(X, y)
        mlflow.log_metric("cv_auc", auc)
        logged_model = mlflow.sklearn.log_model(model, name="model", input_example=X[:5])
        # Stores the logged model's URI as a run parameter, which the search cell reads back.
        mlflow.log_param("logged_model_uri", logged_model.model_uri)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 3 — Pick the best run and read its report
# MAGIC
# MAGIC 1. Run **Exercise 3 — find the best run and log its report**: it picks this session's run with the top `cv_auc`.
# MAGIC 2. On a tie the earliest run wins; the cell then writes `evaluation_report.txt` into that run's artifacts.
# MAGIC 3. Note the printed run ID and metric.
# MAGIC 4. In the experiment, open that run by its ID.
# MAGIC 5. Select **Artifacts** and compare `evaluation_report.txt` with the printed metric.
# MAGIC
# MAGIC No run found, or too many in the list: LESSON.md, section "Trace the selection from a query to an artifact".

# COMMAND ----------
# DBTITLE 1,Exercise 3 — find the best run and log its report
# Searches only runs tagged with this session ID, highest cv_auc first; on a tie the earliest run comes first.
best = mlflow.search_runs(
    experiment_ids=[experiment.experiment_id],
    filter_string=f"tags.course_session = '{session_id}'",
    order_by=["metrics.cv_auc DESC", "attributes.start_time ASC"],
    max_results=1,
    output_format="list",
)[0]
# The winning run's model, reached through the parameter that the training cell stored.
best_model_uri = best.data.params["logged_model_uri"]
print(f"Best run: {best.info.run_id} (cv_auc={best.data.metrics['cv_auc']:.4f})")
print(f"Best model URI: {best_model_uri}")

# Reopens the winning run to attach the report to it.
with mlflow.start_run(run_id=best.info.run_id):
    # The file holds the metric unrounded; the printed line above shows four decimals.
    mlflow.log_text(f"Best cv_auc: {best.data.metrics['cv_auc']}", "evaluation_report.txt")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 4 — Exercise 4 (optional): register in Unity Catalog
# MAGIC
# MAGIC Only if your identity can create the registered model and a model version in Unity Catalog.
# MAGIC Otherwise skip this step, leave the model logged, and note that registration was skipped.
# MAGIC
# MAGIC 1. Paste the block into a new cell. Replace `YOUR_CATALOG` and `YOUR_SCHEMA` with your Unity Catalog names.
# MAGIC 2. Run it only after that edit: the literal placeholders fail.
# MAGIC 3. Note the version that was created.
# MAGIC
# MAGIC ```python
# MAGIC # Register the URI returned by mlflow.sklearn.log_model for the best run.
# MAGIC mlflow.set_registry_uri("databricks-uc")
# MAGIC mlflow.register_model(best_model_uri, "YOUR_CATALOG.YOUR_SCHEMA.playbook_classifier")
# MAGIC # Registration requires Unity Catalog privileges to create/use the model and
# MAGIC # create versions. Setting an alias also requires ownership of the registered model.
# MAGIC ```
# MAGIC
# MAGIC Only the model owner can set an alias such as `champion`.
# MAGIC Stop at the registered version: do not create a serving endpoint.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Step 5 — Write the alias sentence
# MAGIC
# MAGIC In a new Markdown cell, write one sentence: when would you use an alias instead of a fixed model version?
# MAGIC
# MAGIC **Your answer:**
# MAGIC
# MAGIC Background: LESSON.md, section "Decide how a candidate would move to serving".

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Add a Markdown cell below this one and record:
# MAGIC
# MAGIC - The experiment path and the best run ID, written as `<experiment-path>` and `<best-run-id>`.
# MAGIC - The `cv_auc` of the selected run, exactly as the search cell printed it.
# MAGIC - Your sentence from Step 5.
# MAGIC - The registered version number, or that registration was skipped.
# MAGIC
# MAGIC Real paths, run IDs and model URIs never leave the workspace.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Keep the runs and the report until the evidence is saved, then delete only your own experiment.
# MAGIC A registered model is a separate governed resource: review its consumers before removing it.
