"""Tests for the ECS/ALB preview backend using fake AWS clients."""

from __future__ import annotations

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
        return {
            "Rules": [
                {
                    "RuleArn": "arn:rule",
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
