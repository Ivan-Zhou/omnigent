from pathlib import Path

import yaml


WORKFLOW = yaml.safe_load(Path(".github/workflows/server-compat.yml").read_text())
JOBS = WORKFLOW["jobs"]
CANONICAL_REPO_GUARD = "github.repository == 'omnigent-ai/omnigent'"


def test_scheduled_backcompat_sweep_runs_only_on_canonical_repository() -> None:
    for job_name in ("resolve-latest", "setup", "setup-ui"):
        condition = JOBS[job_name]["if"]
        assert "github.event_name != 'schedule'" in condition
        assert CANONICAL_REPO_GUARD in condition


def test_backcompat_pr_and_manual_entries_remain_ungated_downstream() -> None:
    assert "pull_request" not in JOBS["resolve-latest"]["if"]
    for job_name in (
        "compat-smoke-config1",
        "compat-smoke-config2",
        "compat-smoke-ui-config-a",
        "compat-smoke-ui-config-b",
    ):
        assert JOBS[job_name]["needs"] == "resolve-latest"

    for job_name in ("backcompat-e2e", "backcompat-integration"):
        assert JOBS[job_name]["needs"] == "setup"
    assert JOBS["backcompat-e2e-ui"]["needs"] == "setup-ui"
