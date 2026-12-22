"""Supply-chain rules for this repository's workflows.

A product's CI caller grants `id-token: write`, and the deploy identity trusts
every repository of the organization. Any job that can mint an OIDC token can
therefore deploy to Databricks: only the jobs that deploy or validate a bundle
may, and the tools the other jobs install must not be able to.
"""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
REUSABLE = [
    "python-data-product-ci.yml",
    "scala-data-product-ci.yml",
    "databricks-bundle-deploy.yml",
]
# The only jobs that talk to Databricks.
OIDC_JOBS = {"bundle", "deploy"}
PIN = re.compile(r"^([A-Za-z0-9_.-]+)==([^\s;\\]+)", re.MULTILINE)


def jobs(name):
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))["jobs"]


def pins(path):
    return {
        name.lower(): version
        for name, version in PIN.findall((ROOT / path).read_text(encoding="utf-8"))
    }


def test_every_job_of_a_reusable_workflow_declares_its_permissions():
    # A job without `permissions` inherits the caller's, id-token included.
    missing = [
        f"{name}: {key}"
        for name in REUSABLE
        for key, job in jobs(name).items()
        if "permissions" not in job
    ]
    assert missing == []


def test_only_the_databricks_jobs_can_request_an_oidc_token():
    granted = {
        f"{name}: {key}"
        for name in REUSABLE
        for key, job in jobs(name).items()
        if (job.get("permissions") or {}).get("id-token") == "write"
    }
    expected = {
        f"{name}: {key}"
        for name in REUSABLE
        for key in jobs(name)
        if key in OIDC_JOBS
    }
    assert granted == expected


def test_pip_installs_only_hash_pinned_requirements():
    unpinned = [
        f"{path.name}: {line.strip()}"
        for path in sorted(WORKFLOWS.glob("*.yml"))
        for line in path.read_text(encoding="utf-8").splitlines()
        if "pip install" in line and "--require-hashes -r " not in line
    ]
    assert unpinned == []


def test_self_test_runs_the_versions_the_product_ci_installs():
    ci, self_test = pins("scripts/requirements.txt"), pins("tests/requirements.txt")
    assert {"pyyaml", "jsonschema"} <= ci.keys()
    assert {name: self_test.get(name) for name in ci} == ci


def test_bundle_and_deploy_take_the_client_id_from_platform_yaml():
    # The product's domain principal (platform.yaml) first; the organization-wide
    # principal only while repositories still move to their domain.
    found = {}
    for name in REUSABLE:
        for key, job in jobs(name).items():
            value = (job.get("env") or {}).get("DATABRICKS_CLIENT_ID")
            if value is None:
                continue
            found[f"{name}: {key}"] = value
            assert "outputs.client_id" in value, f"{name}: {key}"
            assert value.index("outputs.client_id") < value.index(
                "vars.DATABRICKS_DEV_CLIENT_ID"
            ), f"{name}: {key}"
    assert set(found) == {
        "python-data-product-ci.yml: bundle",
        "scala-data-product-ci.yml: bundle",
        "databricks-bundle-deploy.yml: deploy",
    }


def test_the_client_id_is_read_by_a_job_that_cannot_mint_a_token():
    for name, reader in (
        ("python-data-product-ci.yml", "descriptor"),
        ("scala-data-product-ci.yml", "descriptor"),
        ("databricks-bundle-deploy.yml", "identity"),
    ):
        workflow = jobs(name)
        assert "client_id" in workflow[reader]["outputs"], name
        assert workflow[reader]["permissions"] == {"contents": "read"}, name
        oidc = "deploy" if reader == "identity" else "bundle"
        needs = workflow[oidc]["needs"]
        assert reader in ([needs] if isinstance(needs, str) else needs), name


def steps_using(job, action):
    return [
        step for step in job["steps"] if step.get("uses", "").startswith(f"{action}@")
    ]


def test_the_python_tests_choose_their_java():
    # The products' tests start a local Spark, and Spark 4.0 runs on Java 17 or
    # 21 only. The runner image's default Java moves without notice.
    path = WORKFLOWS / "python-data-product-ci.yml"
    # YAML 1.1 reads the key `on` as the boolean True.
    trigger = yaml.safe_load(path.read_text(encoding="utf-8"))[True]
    assert trigger["workflow_call"]["inputs"]["java-version"]["default"] == "17"

    java = steps_using(jobs(path.name)["test"], "actions/setup-java")
    assert [step["with"]["java-version"] for step in java] == [
        "${{ inputs.java-version }}"
    ]


def test_the_uv_cache_accepts_a_product_without_a_lock_file():
    # setup-uv fails the job when its cache pattern matches no file, and a
    # freshly generated product has no uv.lock.
    caches = {
        key: step["with"].get("cache-dependency-glob", "")
        for key, job in jobs("python-data-product-ci.yml").items()
        for step in steps_using(job, "astral-sh/setup-uv")
        if (step.get("with") or {}).get("enable-cache")
    }
    assert caches.keys() == {"lint", "test", "security"}
    for key, glob in caches.items():
        assert glob.split() == ["**/uv.lock", "**/pyproject.toml"], key
