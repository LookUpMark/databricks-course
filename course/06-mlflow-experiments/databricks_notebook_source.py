# Databricks notebook source
# Assignment 06 - MLflow Experiments.
# Trains 3 tiny scikit-learn models with autologging, finds the best run with
# search_runs, and logs an artifact. Optional: register to Unity Catalog.

# COMMAND ----------
# MAGIC %md
# MAGIC # Assignment 06 — MLflow Experiments
# MAGIC
# MAGIC **Goal**: structure experiments properly, compare runs programmatically.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Learning goals
# MAGIC
# MAGIC - Compare three models under the same validation protocol and explain the selection rule.
# MAGIC - Find the relevant runs, metrics, model URI and report in MLflow.
# MAGIC - Trace the path from a logged model to registry approval and serving.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Before you start
# MAGIC
# MAGIC Attach compute with MLflow 3 and scikit-learn available. Use a user folder where you can create experiments. The notebook generates 500 synthetic observations and prints the experiment path. Optional registration uses an assigned writable catalog and schema.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Set up a fair comparison
# MAGIC
# MAGIC Each run uses the same fixed synthetic dataset, target, estimator family, scoring function and number of folds. The variable you change is the logistic-regression `C` value. Smaller `C` means stronger regularization. The experiment keeps the three attempts together so a reviewer can see the alternatives, the chosen metric and the final pick.
# MAGIC
# MAGIC ROC AUC measures how well the scores rank positive examples relative to negative ones across thresholds. The example computes the mean AUC across five validation folds. That mean supports a comparison within this run set. For a real comparison, define data splits before training. Fit transformations inside each fold, choose splits that respect time or entity boundaries when applicable, and leave an independent test set for final evaluation. Otherwise leakage or reuse of validation results can inflate the observed score.
# MAGIC
# MAGIC The notebook fits each logged model again on all the synthetic observations after computing CV. Keep the two facts separate: `cv_auc` measures the cross-validation procedure, and the logged estimator was fitted on the full sample. A high score is a reason to review a candidate. Acceptance would also depend on performance on an independent sample, uncertainty across folds and performance at the operating threshold.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Trace the selection from a query to an artifact
# MAGIC
# MAGIC The setup generates a session ID and each training run logs it as the `course_session` tag. The search applies that tag, sorts by `cv_auc` descending, then breaks ties by earliest start time. This prevents a different notebook session in the same experiment from silently contributing a winning run. Start a fresh setup when repeating the whole exercise so the next group is easy to identify.
# MAGIC
# MAGIC | Question | Where to look |
# MAGIC |---|---|
# MAGIC | Which three settings were compared? | Run names and parameters in the experiment. |
# MAGIC | How was the winner selected? | The session filter, score, sort, and tie rule in the search cell. |
# MAGIC | Which trained model belongs to the winner? | Its logged model URI. |
# MAGIC | Where is the decision recorded? | `evaluation_report.txt` under the selected run's artifacts. |
# MAGIC
# MAGIC If search returns no candidates, confirm the training cell completed and the current session ID matches the tags. If you see many runs in the UI, filter conceptually by the session before choosing a result. Compare the selected metric and run ID with the report. That establishes which run the artifact documents.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Decide how a candidate would move to serving
# MAGIC
# MAGIC Tracking keeps provenance about training. Registration creates a governed model version under a three-part Unity Catalog name such as `<catalog>.<schema>.playbook_classifier`. Assign ownership and an approval rule before promoting an alias. An alias like `champion` can move after review. Keep a fixed version in audit evidence if you need to reconstruct an earlier decision.
# MAGIC
# MAGIC A serving deployment has its own lifecycle. It needs an approved artifact, access for the serving identity, a request and response schema, appropriately configured compute, and monitoring. Agree on one known input and output and confirm the deployed version before opening the endpoint to consumers. To roll back, a team needs a retained approved version and a plan to restore its serving configuration. The optional registration exercise ends at the governed version and gives you an object to describe in that deployment plan.

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Guided walkthrough
# MAGIC
# MAGIC 1. Run setup and locate the printed experiment under **Machine Learning → Experiments**. Keep the actual path in the workspace.
# MAGIC 2. Run the training cell and look for `logreg-c0.1`, `logreg-c1`, and `logreg-c10` in the same session group. Compare the three `cv_auc` values.
# MAGIC 3. Run **find the best run and log its report**. Open the selected run, choose **Artifacts**, and read `evaluation_report.txt`. Compare its value with the notebook output.
# MAGIC 4. If authorized, configure Unity Catalog registration for `<catalog>.<schema>.playbook_classifier` using the selected model URI. Record which fixed version was created and how a champion alias could point to it.
# MAGIC 5. Write the deliverable with the selection rule and your observed metric. Record whether you stopped at tracking or created a registered version.

# COMMAND ----------
# MAGIC %md
# MAGIC ## How to read the MLflow record
# MAGIC
# MAGIC An experiment groups related training runs; each run is one execution. Parameters describe
# MAGIC the configuration, metrics record results, tags support search, logged models preserve
# MAGIC trained models, and artifacts hold output files. This exercise uses the regularization
# MAGIC parameter C and compares mean five-fold cross-validation ROC AUC, where higher is better.
# MAGIC
# MAGIC In MLflow 3, the logged model is a first-class tracked object associated with the run.
# MAGIC Optional Unity Catalog registration creates a governed model and version. An alias is a
# MAGIC movable name for a selected version. Neither tracking nor registration creates a serving
# MAGIC endpoint; serving is a separate deployment decision outside this assignment.

# COMMAND ----------
# DBTITLE 1,Exercise 1 — experiment setup
from uuid import uuid4

import mlflow

current_user = spark.sql("SELECT current_user() AS user").first()["user"]
EXPERIMENT_PATH = f"/Users/{current_user}/databricks-course-experiments"
experiment = mlflow.set_experiment(EXPERIMENT_PATH)
session_id = uuid4().hex
print(f"Experiment: {EXPERIMENT_PATH}")

# COMMAND ----------
# DBTITLE 1,Exercise 2 — three training runs
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score

mlflow.sklearn.autolog(log_models=False)

X, y = make_classification(n_samples=500, n_features=10, random_state=42)

for regularization in [0.1, 1.0, 10.0]:
    with mlflow.start_run(run_name=f"logreg-c{regularization:g}") as run:
        mlflow.set_tag("assignment", "06-mlflow")
        mlflow.set_tag("course_session", session_id)
        model = LogisticRegression(C=regularization, max_iter=200)
        auc = cross_val_score(model, X, y, cv=5, scoring="roc_auc").mean()
        model.fit(X, y)
        mlflow.log_metric("cv_auc", auc)
        logged_model = mlflow.sklearn.log_model(model, name="model", input_example=X[:5])
        mlflow.log_param("logged_model_uri", logged_model.model_uri)

# COMMAND ----------
# DBTITLE 1,Exercise 3 — find the best run and log its report
best = mlflow.search_runs(
    experiment_ids=[experiment.experiment_id],
    filter_string=f"tags.course_session = '{session_id}'",
    order_by=["metrics.cv_auc DESC", "attributes.start_time ASC"],
    max_results=1,
    output_format="list",
)[0]
best_model_uri = best.data.params["logged_model_uri"]
print(f"Best run: {best.info.run_id} (cv_auc={best.data.metrics['cv_auc']:.4f})")
print(f"Best model URI: {best_model_uri}")

with mlflow.start_run(run_id=best.info.run_id):
    mlflow.log_text(f"Best cv_auc: {best.data.metrics['cv_auc']}", "evaluation_report.txt")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Exercise 4 (optional) — register to Unity Catalog
# MAGIC
# MAGIC ```python
# MAGIC # Register the URI returned by mlflow.sklearn.log_model for the best run.
# MAGIC mlflow.set_registry_uri("databricks-uc")
# MAGIC mlflow.register_model(best_model_uri, "YOUR_CATALOG.YOUR_SCHEMA.playbook_classifier")
# MAGIC # Registration requires Unity Catalog privileges to create/use the model and
# MAGIC # create versions. Setting an alias also requires ownership of the registered model.
# MAGIC ```
# MAGIC An alias such as `@champion` follows the approved version when it is reassigned.
# MAGIC Setting an alias requires ownership of the model, `USE CATALOG`, and `USE SCHEMA`.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Check your work
# MAGIC
# MAGIC Check that the three compared runs have the same session tag and that the report is attached to the run selected by the metric and tie rule. Explain which artifact or record you would use to identify a specific registered version.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Deliverable
# MAGIC
# MAGIC Record `<experiment-path>`, `<best-run-id>`, the selected synthetic CV AUC, and the expected source of the model URI. State whether you registered a version and explain the difference between selecting by alias and recording a fixed version.

# COMMAND ----------
# MAGIC %md
# MAGIC ## Cleanup
# MAGIC
# MAGIC Keep the runs and report until you have saved the exercise evidence. Remove only your own assignment experiment when it is no longer needed. Treat an optionally registered model as a separate governed resource and review its consumers before removal.
