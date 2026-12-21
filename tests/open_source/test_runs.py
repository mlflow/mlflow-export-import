from mlflow_export_import.run.export_run import export_run
from mlflow_export_import.run.import_run import import_run
from tests.open_source.oss_utils_test import create_experiment, create_simple_run, mk_dst_experiment_name
from tests.utils_test import create_output_dir
from tests.compare_utils import compare_runs
from tests.open_source.init_tests import mlflow_context

# == Setup

def _init_run_test(mlflow_context,
        run_name = None,
        model_artifact = "model",
        import_source_tags = False,
        use_metric_steps = False
    ):
    exp, run1 = create_simple_run(mlflow_context.client_src,
        run_name = run_name,
        model_artifact = model_artifact,
        use_metric_steps = use_metric_steps
    )
    create_output_dir(mlflow_context.output_run_dir)

    export_run(
        run_id = run1.info.run_id,
        output_dir = mlflow_context.output_run_dir,
        mlflow_client = mlflow_context.client_src
    )
    experiment_name = mk_dst_experiment_name(exp.name)
    run2,_ = import_run(
        input_dir = mlflow_context.output_run_dir,
        experiment_name = experiment_name,
        import_source_tags = import_source_tags ,
        mlflow_client = mlflow_context.client_dst
    )

    return run1, run2

# == Regular tests

def test_run_basic(mlflow_context):
    run1, run2 = _init_run_test(mlflow_context, "test_run_basic")
    compare_runs(mlflow_context, run1, run2)


def test_run_preserves_timestamps(mlflow_context):
    client = mlflow_context.client_src
    exp = create_experiment(client)
    run = client.create_run(exp.experiment_id, start_time=1700000000000)
    client.set_terminated(run.info.run_id, "FINISHED", end_time=1700000012345)
    export_run(run.info.run_id, mlflow_context.output_run_dir, mlflow_client=client)
    imported, _ = import_run(
        mlflow_context.output_run_dir, mk_dst_experiment_name(exp.name),
        mlflow_client=mlflow_context.client_dst,
    )
    assert imported.info.start_time == 1700000000000
    assert imported.info.end_time == 1700000012345


def test_run_with_source_tags(mlflow_context):
    run1, run2 = _init_run_test(mlflow_context, "test_run_with_source_tags", import_source_tags=True)
    compare_runs(mlflow_context, run1, run2, import_source_tags=True)


def test_run_basic_use_metric_steps(mlflow_context):
    run1, run2 = _init_run_test(mlflow_context,
        run_name = "_test_run_basic_use_metric_steps",
        use_metric_steps = True)
    compare_runs(mlflow_context, run1, run2)


def test_model_artifact_at_root(mlflow_context):
    run1, run2 = _init_run_test(mlflow_context, "test_run_basic", model_artifact="")
    compare_runs(mlflow_context, run1, run2)

# == Test for source and exported model prediction equivalence

from tests.sklearn_utils import X_test
import cloudpickle as pickle
import numpy as np


def test_model_predictions(mlflow_context):
    exp1, run1 = create_simple_run(mlflow_context.client_src)
    run_id1 = run1.info.run_id

    export_run(
        run_id = run_id1,
        output_dir = mlflow_context.output_run_dir,
        mlflow_client = mlflow_context.client_src
    )
    exp_name2 = mk_dst_experiment_name(exp1.name)
    res = import_run(
        input_dir = mlflow_context.output_run_dir,
        experiment_name = exp_name2,
        mlflow_client = mlflow_context.client_dst
    )
    run_id2 = res[0].info.run_id

    # Since you cannot load model flavors (such as mlflow.sklearn.load_model()) with the MlflowClient,
    # we have to manually load the model pickle file

    path1 = mlflow_context.client_src.download_artifacts(run_id1, "model/model.pkl")
    with open(path1,"rb") as f:
        model1 = pickle.load(f)
    path2 = mlflow_context.client_src.download_artifacts(run_id2, "model/model.pkl")
    with open(path2, "rb") as f:
        model2 = pickle.load(f)

    predictions1 = model1.predict(X_test)
    predictions2 = model2.predict(X_test)
    assert np.array_equal(predictions1, predictions2)
