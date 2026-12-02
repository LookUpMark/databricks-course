# Assignment 06 — MLflow Experiments

[Worked example](solution.py)

## Learning goals

- Compare three models under the same validation protocol and explain the selection rule.
- Find the relevant runs, metrics, model URI and report in MLflow.
- Trace the path from a logged model to registry approval and serving.

## Before you start

Open the [assignment notebook](databricks_notebook_source.py) and attach compute with [MLflow 3](https://docs.databricks.com/aws/en/mlflow/mlflow-3-install) and scikit-learn available. The notebook creates an experiment under your signed-in user's folder; use the path it prints rather than substituting a different experiment.

## 1. What the experiment records

An experiment groups related training runs. A run is one execution of the training code. In this lab:

| Logged item | Meaning here |
|---|---|
| Parameters | The regularization value `C` used to fit one model. |
| Metric | Mean five-fold cross-validation ROC AUC; higher is better for this comparison. |
| Tag | Assignment and session labels that let the notebook search only its own runs. |
| Model | A separately logged scikit-learn model linked to the run. |
| Artifact | `evaluation_report.txt`, a small human-readable record associated with the selected run. |

In MLflow 3 the logged model is its own entity with a unique model ID, not only an artifact under a run: training runs produce models as outputs, and a later evaluation run can link its metrics to the same model. The experiment's **Models** tab lists these logged models with their parameters and metrics so they can be compared directly, and the model URIs this notebook prints point at those entities. See [MLflow Logged Models](https://docs.databricks.com/aws/en/mlflow/logged-model).

The synthetic dataset and fixed random seed make this a repeatable exercise. Choosing the run with the highest CV AUC is a selection rule for this sample only; it does not prove the model generalizes or is ready for users. Review the metric definition and validation method before comparing models.

### Tracking, registration, and serving are different stages

MLflow tracking records experiments and models produced during development. Registering a model in Unity Catalog creates a governed, versioned model resource with ownership and permissions. A numeric version identifies a fixed model revision; an alias such as `champion` is a mutable label that can be reassigned after review. Registration does not deploy a serving endpoint. A separate serving workflow must select an approved model version and configure its compute, permissions, and monitoring.

This topic stops at experiment tracking and optional Unity Catalog registration. It does not create a Model Serving endpoint.

See [MLflow tracking concepts](https://docs.databricks.com/aws/en/mlflow/tracking), [MLflow runs](https://docs.databricks.com/aws/en/mlflow/runs), and [model aliases](https://docs.databricks.com/aws/en/machine-learning/manage-model-lifecycle#set-and-delete-aliases-on-models).

Further viewing: a community [end-to-end tutorial](https://www.youtube.com/watch?v=9AenofD8GZ8) walks experiments, autologging, nested runs, Unity Catalog registration, and serving on Databricks, and the [MLflow 3 talk](https://www.youtube.com/watch?v=UezTglxJC88) by the MLflow engineering team explains Logged Models and deployment jobs.

## 2. Set up a fair comparison

Each run uses the same fixed synthetic dataset, target, estimator family, scoring function and number of folds. The variable you change is the logistic-regression `C` value. Smaller `C` means stronger regularization. The experiment keeps the three attempts together so a reviewer can see the alternatives, the chosen metric and the final pick.

When one experiment must cover several comparisons at once, runs can be nested: a parent run can hold child runs created with a nested flag and the parent's run ID, and the UI displays them as a tree, for example one parent per hypothesis and one child per hyperparameter setting. This lab keeps its three runs flat because the session tag already groups them; reach for nesting when a single experiment would otherwise hold many unrelated comparisons.

ROC AUC measures how well the scores rank positive examples relative to negative ones across thresholds. The example computes the mean AUC across five validation folds. That mean supports a comparison within this run set. For a real comparison, define data splits before training. Fit transformations inside each fold, choose splits that respect time or entity boundaries when applicable, and leave an independent test set for final evaluation. Otherwise leakage or reuse of validation results can inflate the observed score.

The notebook fits each logged model again on all the synthetic observations after computing CV. Keep the two facts separate: `cv_auc` measures the cross-validation procedure, and the logged estimator was fitted on the full sample. A high score is a reason to review a candidate. Acceptance would also depend on performance on an independent sample, uncertainty across folds and performance at the operating threshold.

## 3. Trace the selection from a query to an artifact

The setup generates a session ID and each training run logs it as the `course_session` tag. The search applies that tag, sorts by `cv_auc` descending, then breaks ties by earliest start time. This prevents a different notebook session in the same experiment from silently contributing a winning run. Start a fresh setup when repeating the whole exercise so the next group is easy to identify.

| Question | Where to look |
|---|---|
| Which three settings were compared? | Run names and parameters in the experiment. |
| How was the winner selected? | The session filter, score, sort, and tie rule in the search cell. |
| Which trained model belongs to the winner? | Its logged model URI. |
| Where is the decision recorded? | `evaluation_report.txt` under the selected run's artifacts. |

If search returns no candidates, confirm the training cell completed and the current session ID matches the tags. If you see many runs in the UI, filter conceptually by the session before choosing a result. Compare the selected metric and run ID with the report. That establishes which run the artifact documents.

## 4. Decide how a candidate would move to serving

Tracking keeps provenance about training. Registration creates a governed model version under a three-part Unity Catalog name such as `<catalog>.<schema>.playbook_classifier`. Assign ownership and an approval rule before promoting an alias. An alias like `champion` can move after review. Keep a fixed version in audit evidence if you need to reconstruct an earlier decision.

A consumer can load a model version by its number or through an alias, written after an `@` at the end of the model URI, for example `models:/<catalog>.<schema>.playbook_classifier@champion`. A workload that loads through the alias receives the version it points to each time it runs, so a reassignment takes effect without a change to that workload.

A serving deployment has its own lifecycle. It needs an approved artifact, access for the serving identity, a request and response schema, appropriately configured compute, and monitoring. Agree on one known input and output and confirm the deployed version before opening the endpoint to consumers. To roll back, a team needs a retained approved version and a plan to restore its serving configuration. The optional registration exercise ends at the governed version and gives you an object to describe in that deployment plan.

On Databricks, where available, a [deployment job](https://docs.databricks.com/aws/en/mlflow/deployment-job) can automate part of that lifecycle as a workflow of tasks: when a new model version is registered it can run an evaluation task, wait for a human approval that is recorded on the model version, and then deploy the approved version to serving, with each step kept in the version's activity log.

## 5. Guided walkthrough

1. Run the setup cell to set the experiment. Confirm the experiment path printed by MLflow.
2. Run the training cell once to create three runs (`logreg-c0.1`, `logreg-c1`, and `logreg-c10`) with different regularization values. In the Databricks workspace, open **Machine Learning → Experiments**, find the printed experiment path, and confirm all three runs appear.
3. Run the search and report cell. It selects the run with the highest `cv_auc` from this notebook session (earliest start time breaks a tie) and adds `evaluation_report.txt` to that run. Confirm the printed run ID and metric, open the run, select **Artifacts**, and inspect the report.
4. The notebook explicitly logs each model with MLflow 3 and saves the returned model URI with its run. Optionally register the best run using that URI in Unity Catalog if you have privileges to create the registered model and model version. In the optional example, replace `YOUR_CATALOG` and `YOUR_SCHEMA` in `YOUR_CATALOG.YOUR_SCHEMA.playbook_classifier` with your actual Unity Catalog names before running it; the literal placeholder name will fail. If you lack the required privileges, leave the model at the logged-artifact stage and record that registration was skipped.
5. Add a Markdown cell with `<experiment-path>` and `<best-run-id>` placeholders, the metric value from the synthetic exercise, and when you would use an alias instead of a fixed model version. Keep actual workspace paths and run IDs in the workspace only.

## Check your work

The UI shows three runs and the report artifact; `search_runs` identifies the best run by the chosen metric.

Check that the three compared runs have the same session tag and that the report is attached to the run selected by the metric and tie rule. Explain which artifact or record you would use to identify a specific registered version.

## Deliverable

Keep the executed notebook in the workspace and record redacted experiment/run placeholders, the synthetic exercise metric, and one sentence comparing aliases with fixed versions. If registered, the model owner can set an alias such as `champion` on the approved version with `USE CATALOG` and `USE SCHEMA`. See [alias permissions](https://docs.databricks.com/aws/en/machine-learning/manage-model-lifecycle#set-and-delete-aliases-on-models).

## Cleanup

UC model registration is optional and requires privileges to create/use the registered model and create a model version; use the best run's logged model URI. If you use the URI pattern `models:/<model_id>`, replace `<model_id>` with the actual model ID; do not paste the angle brackets literally. Creating a model version on an existing model requires ownership or `CREATE MODEL VERSION`, plus `USE CATALOG` and `USE SCHEMA`. Setting an alias requires ownership and the same usage privileges. Remove only your experiment when its evidence is no longer needed.
