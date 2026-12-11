"""Tests for the ECS/ALB preview backend using fake AWS clients."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.unit.test_builder import _manifest
from workers.provisioning.builder import scaffold_project
from workers.provisioning.ecs_preview import EcsConfig, EcsPreviewBackend


class FakeEcs:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def register_task_definition(self, **kw: Any) -> dict[str, Any]:
        self.calls.append(("register_task_definition", kw))
        return {"taskDefinition": {"taskDefinitionArn": "arn:td"}}

    def create_service(self, **kw: Any) -> dict[str, Any]:
        self.calls.append(("create_service", kw))
        return {}

    def update_service(self, **kw: Any) -> dict[str, Any]:
        self.calls.append(("update_service", kw))
        return {}

    def delete_service(self, **kw: Any) -> dict[str, Any]:
        self.calls.append(("delete_service", kw))
        return {}

    def list_services(self, **kw: Any) -> dict[str, Any]:
        return {"serviceArns": getattr(self, "service_arns", [])}

    def describe_services(self, **kw: Any) -> dict[str, Any]:
        return {"services": getattr(self, "services", [])}


class FakeElb:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def create_target_group(self, **kw: Any) -> dict[str, Any]:
        self.calls.append(("create_target_group", kw))
        return {"TargetGroups": [{"TargetGroupArn": "arn:tg"}]}

    def create_rule(self, **kw: Any) -> dict[str, Any]:
        self.calls.append(("create_rule", kw))
        return {}

    def describe_rules(self, **kw: Any) -> dict[str, Any]:
        if hasattr(self, "custom_rules"):
            return {"Rules": self.custom_rules}
        return {
            "Rules": [
                {
                    "RuleArn": "arn:rule",
                    "Priority": "1000",
                    "Conditions": [{"Values": ["/preview/my-demo-app/*"]}],
                }
            ]
        }

    def describe_target_groups(self, **kw: Any) -> dict[str, Any]:
        return {"TargetGroups": [{"TargetGroupArn": "arn:tg"}]}

    def delete_rule(self, **kw: Any) -> None:
        self.calls.append(("delete_rule", kw))

    def delete_target_group(self, **kw: Any) -> None:
        self.calls.append(("delete_target_group", kw))


CFG = EcsConfig(
    vpc_id="vpc-1",
    subnets=["s-1"],
    security_groups=["sg-1"],
    listener_arn="arn:listener",
    execution_role_arn="arn:role",
    ecr_repo_url="123.dkr.ecr.us-west-2.amazonaws.com/envior-previews",
)


def test_incomplete_config_rejected() -> None:
    with pytest.raises(ValueError, match="incomplete"):
        EcsPreviewBackend(EcsConfig(), FakeEcs(), FakeElb())


def test_start_and_stop_create_and_remove_everything(tmp_path: Path) -> None:
    ecs, elb = FakeEcs(), FakeElb()
    backend = EcsPreviewBackend(CFG, ecs, elb, push=False)
    m = _manifest()
    preview = backend.start(m, scaffold_project(m, tmp_path))
    assert preview.url.endswith("/preview/my-demo-app/")
    assert not preview.dry_run
    ecs_names = [c[0] for c in ecs.calls]
    assert ecs_names == ["register_task_definition", "create_service"]
    rule = next(kw for n, kw in elb.calls if n == "create_rule")
    assert rule["Conditions"][0]["Values"] == ["/preview/my-demo-app/*"]

    backend.stop(preview)
    assert [c[0] for c in ecs.calls][-2:] == ["update_service", "delete_service"]
    elb_names = [c[0] for c in elb.calls]
    assert "delete_rule" in elb_names and "delete_target_group" in elb_names


def test_priority_avoids_collisions_and_ttl_capped_at_60(tmp_path: Path) -> None:
    ecs, elb = FakeEcs(), FakeElb()
    elb.custom_rules = [
        {"RuleArn": "arn:r1", "Priority": "1000", "Conditions": []},
        {"RuleArn": "arn:r2", "Priority": "1001", "Conditions": []},
        {"RuleArn": "arn:default", "Priority": "default", "Conditions": []},
    ]
    backend = EcsPreviewBackend(CFG, ecs, elb, push=False)
    m = _manifest()
    m["build"]["preview_ttl_minutes"] = 240  # exceeds 60-min max
    preview = backend.start(m, scaffold_project(m, tmp_path))
    rule = next(kw for n, kw in elb.calls if n == "create_rule")
    assert rule["Priority"] == 1002
    assert (preview.expires_at - preview.started_at) <= timedelta(minutes=60)


def test_reap_expired_uses_aws_tags() -> None:
    ecs, elb = FakeEcs(), FakeElb()
    now = datetime.now(UTC)
    ecs.service_arns = ["arn:svc/expired", "arn:svc/active"]
    ecs.services = [
        {
            "serviceName": "envior-pv-old-app",
            "tags": [
                {"key": "envior-preview", "value": "old-app"},
                {"key": "envior-expires-at", "value": (now - timedelta(minutes=5)).isoformat()},
            ],
        },
        {
            "serviceName": "envior-pv-fresh-app",
            "tags": [
                {"key": "envior-preview", "value": "fresh-app"},
                {"key": "envior-expires-at", "value": (now + timedelta(minutes=30)).isoformat()},
            ],
        },
    ]
    backend = EcsPreviewBackend(CFG, ecs, elb, push=False)
    reaped = backend.reap_expired(now=now)
    assert reaped == ["old-app"]
    deleted = [kw["service"] for n, kw in ecs.calls if n == "delete_service"]
    assert deleted == ["envior-pv-old-app"]


def test_ci_image_builder_delegation(tmp_path: Path) -> None:
    class FakeCiBuilder:
        def build_and_push(self, project_dir: Path, slug: str) -> str:
            return f"123.dkr.ecr.us-west-2.amazonaws.com/envior-previews:{slug}-ci"

    ecs, elb = FakeEcs(), FakeElb()
    backend = EcsPreviewBackend(CFG, ecs, elb, push=True, image_builder=FakeCiBuilder())
    m = _manifest()
    preview = backend.start(m, scaffold_project(m, tmp_path))
    assert preview.image_tag.endswith(":my-demo-app-ci")


def test_fargate_spot_and_forensic_snapshot_before_reap() -> None:
    class FakeS3:
        def __init__(self) -> None:
            self.puts: list[dict[str, Any]] = []

        def put_object(self, **kw: Any) -> dict[str, Any]:
            self.puts.append(kw)
            return {}

    ecs, elb, s3 = FakeEcs(), FakeElb(), FakeS3()
    now = datetime.now(UTC)
    ecs.service_arns = ["arn:svc/expired"]
    ecs.services = [
        {
            "serviceName": "envior-pv-old-app",
            "status": "ACTIVE",
            "runningCount": 1,
            "tags": [
                {"key": "envior-preview", "value": "old-app"},
                {"key": "envior-expires-at", "value": (now - timedelta(minutes=1)).isoformat()},
            ],
        }
    ]
    backend = EcsPreviewBackend(CFG, ecs, elb, push=False, s3=s3)
    reaped = backend.reap_expired(now=now)
    assert reaped == ["old-app"]
    assert len(s3.puts) == 1
    assert s3.puts[0]["Key"] == "forensics/old-app/snapshot.json"

    backend.scale_idle_services(["envior-prod-dashboard"], desired_count=0)
    assert ecs.calls[-1] == (
        "update_service",
        {"cluster": "envior-prod", "service": "envior-prod-dashboard", "desiredCount": 0},
    )


def test_airgapped_sg_and_traffic_tap_sidecar(tmp_path: Path) -> None:
    ecs, elb = FakeEcs(), FakeElb()
    cfg = EcsConfig(
        vpc_id="vpc-1",
        subnets=["s-1"],
        security_groups=["sg-standard"],
        airgapped_security_groups=["sg-airgap"],
        listener_arn="arn:listener",
        execution_role_arn="arn:role",
        ecr_repo_url="123.dkr.ecr.us-west-2.amazonaws.com/envior-previews",
    )
    backend = EcsPreviewBackend(cfg, ecs, elb, push=False)
    m = _manifest()
    m["network"]["outbound_policy"] = "deny"
    m["build"]["capture_traffic"] = True
    backend.start(m, scaffold_project(m, tmp_path))

    td_call = next(kw for n, kw in ecs.calls if n == "register_task_definition")
    assert [c["name"] for c in td_call["containerDefinitions"]] == ["app", "traffic-tap"]
    svc_call = next(kw for n, kw in ecs.calls if n == "create_service")
    assert svc_call["networkConfiguration"]["awsvpcConfiguration"]["securityGroups"] == [
        "sg-airgap"
    ]
