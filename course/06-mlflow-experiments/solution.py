# Databricks notebook source
# Assignment 06 — MLflow Experiments.
# Trains 3 tiny scikit-learn models with autologging, finds the best run with
# search_runs, and logs an artifact. Optional: register to Unity Catalog.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 06 — worked solution
# MAGIC
# MAGIC The assignment code with a note on each output, then the optional registration and an example deliverable.

# COMMAND ----------
# MAGIC %md
# MAGIC Expected output: `Experiment: /Users/<workspace-user>/databricks-course-experiments`.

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
# MAGIC Expected output: a `View Logged Model at: <url>` line per training run; the experiment gains `logreg-c0.1`, `logreg-c1` and `logreg-c10`.
# MAGIC Each run carries a `cv_auc` metric and a `logged_model_uri` parameter.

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
# MAGIC Expected output: `Best run: <best-run-id> (cv_auc=<value>)`, then `Best model URI: models:/<model_id>`.
# MAGIC The same run then holds `evaluation_report.txt` with `Best cv_auc: <value>`.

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
# MAGIC Optional Exercise 4, only with the Unity Catalog privileges listed in the exercise notebook:
# MAGIC
# MAGIC ```python
# MAGIC # Register the URI returned by mlflow.sklearn.log_model for the best run.
# MAGIC mlflow.set_registry_uri("databricks-uc")
# MAGIC mlflow.register_model(best_model_uri, "YOUR_CATALOG.YOUR_SCHEMA.playbook_classifier")
# MAGIC # Registration requires Unity Catalog privileges to create/use the model and
# MAGIC # create versions. Setting an alias also requires ownership of the registered model.
# MAGIC ```

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example deliverable
# MAGIC
# MAGIC Illustrative only: take the values from your own run.
# MAGIC
# MAGIC - Experiment: `<experiment-path>`. Best run: `<best-run-id>`.
# MAGIC - Metric: the `cv_auc` printed by the search cell, recorded as printed.
# MAGIC - Registration: skipped for lack of privileges, or the version created from the best run's model URI.
# MAGIC
# MAGIC Real paths, run IDs and model URIs never leave the workspace.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Example answer to the written step
# MAGIC
# MAGIC A fixed model version is useful for reproducible rollback; an alias such as `@champion` is useful when a
# MAGIC consumer should follow an approved model promotion.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Remove the experiment only if you own it and no longer need its runs or artifacts.
