import json

import pytest

from mlflow_export_import.common.version_utils import has_logged_model_support
from mlflow_export_import.logged_model.import_logged_model import import_logged_model
from tests.open_source.init_tests import mlflow_context
from tests.open_source.oss_utils_test import mk_test_object_name_default


@pytest.mark.skipif(not has_logged_model_support(), reason="Requires MLflow 3")
def test_import_logged_model_returns_destination_metadata(mlflow_context, tmp_path):
    client = mlflow_context.client_dst
    experiment_name = mk_test_object_name_default()
    source = {
        "name": "example-model",
        "source_run_id": "source-run",
        "model_type": "classifier",
        "tags": {},
        "params": {},
        "metrics": [],
        "status": "READY",
    }
    (tmp_path / "logged_model.json").write_text(json.dumps({"mlflow": source}))

    result = import_logged_model(str(tmp_path), experiment_name, mlflow_client=client)

    experiment = client.get_experiment_by_name(experiment_name)
    model = client.get_logged_model(result["model_id"])
    assert model.name == source["name"]
    assert model.experiment_id == experiment.experiment_id
    assert model.source_run_id != source["source_run_id"]
    assert client.get_run(result["run_id"]).info.status == "FINISHED"
    assert result == {
        "run_id": model.source_run_id,
        "model_id": model.model_id,
        "experiment_id": experiment.experiment_id,
        "experiment_name": experiment_name,
        "model_name": model.name,
        "status": "success",
    }
