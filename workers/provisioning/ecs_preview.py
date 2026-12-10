"""ECS Fargate + ALB preview backend (path-routed, TTL-reaped).

Config comes from environment variables; nothing here runs against AWS unless
`EcsPreviewBackend.start()` is called with a real boto3 session.
"""

from __future__ import annotations

import os
import subprocess
import zlib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from workers.provisioning.builder import ALB_HOST, PreviewInfo, ScaffoldResult, slugify


@dataclass(frozen=True)
class EcsConfig:
    cluster: str = "envior-prod"
    vpc_id: str = ""
    subnets: list[str] = field(default_factory=list)
    security_groups: list[str] = field(default_factory=list)
    listener_arn: str = ""
    execution_role_arn: str = ""
    ecr_repo_url: str = ""  # e.g. 528965473467.dkr.ecr.us-west-2.amazonaws.com/envior-previews
    region: str = "us-west-2"
    rule_priority_base: int = 1000

    @classmethod
    def from_env(cls) -> EcsConfig:
        def lst(name: str) -> list[str]:
            return [s for s in os.environ.get(name, "").split(",") if s]

        return cls(
            cluster=os.environ.get("ENVIOR_ECS_CLUSTER", "envior-prod"),
            vpc_id=os.environ.get("ENVIOR_VPC_ID", ""),
            subnets=lst("ENVIOR_SUBNETS"),
            security_groups=lst("ENVIOR_TASK_SGS"),
            listener_arn=os.environ.get("ENVIOR_LISTENER_ARN", ""),
            execution_role_arn=os.environ.get("ENVIOR_EXEC_ROLE_ARN", ""),
            ecr_repo_url=os.environ.get("ENVIOR_PREVIEW_ECR_URL", ""),
            region=os.environ.get("AWS_REGION", "us-west-2"),
        )

    def missing(self) -> list[str]:
        required = {
            "vpc_id": self.vpc_id,
            "subnets": self.subnets,
            "security_groups": self.security_groups,
            "listener_arn": self.listener_arn,
            "execution_role_arn": self.execution_role_arn,
            "ecr_repo_url": self.ecr_repo_url,
        }
        return [k for k, v in required.items() if not v]


def _tag(slug: str) -> str:
    return f"envior-pv-{slug}"[:32].rstrip("-")


class EcsPreviewBackend:
    """Deploys a scaffolded project as a short-lived Fargate service behind the ALB."""

    def __init__(self, config: EcsConfig, ecs: Any = None, elbv2: Any = None, push: bool = True):
        missing = config.missing()
        if missing:
            raise ValueError(f"EcsConfig incomplete: {', '.join(missing)}")
        self.cfg = config
        self.push = push
        if ecs is None or elbv2 is None:
            import boto3

            ecs = ecs or boto3.client("ecs", region_name=config.region)
            elbv2 = elbv2 or boto3.client("elbv2", region_name=config.region)
        self.ecs, self.elb = ecs, elbv2

    def _push_image(self, scaffold: ScaffoldResult, slug: str) -> str:
        image = f"{self.cfg.ecr_repo_url}:{slug}"
        subprocess.run(["docker", "build", "-t", image, str(scaffold.project_dir)], check=True)
        subprocess.run(["docker", "push", image], check=True)
        return image

    def start(self, manifest: dict[str, Any], scaffold: ScaffoldResult) -> PreviewInfo:
        build = manifest["build"]
        slug = slugify(manifest["project"]["id"])
        name = _tag(slug)
        port = int(build["port"])
        base = _preview_times(build)
        image = self._push_image(scaffold, slug) if self.push else f"{self.cfg.ecr_repo_url}:{slug}"

        td = self.ecs.register_task_definition(
            family=name,
            networkMode="awsvpc",
            requiresCompatibilities=["FARGATE"],
            cpu="256",
            memory="512",
            executionRoleArn=self.cfg.execution_role_arn,
            containerDefinitions=[
                {
                    "name": "app",
                    "image": image,
                    "essential": True,
                    "portMappings": [{"containerPort": port}],
                }
            ],
        )["taskDefinition"]["taskDefinitionArn"]
        tg = self.elb.create_target_group(
            Name=name,
            Protocol="HTTP",
            Port=port,
            VpcId=self.cfg.vpc_id,
            TargetType="ip",
            HealthCheckPath=build["health_check_path"],
        )["TargetGroups"][0]["TargetGroupArn"]
        self.elb.create_rule(
            ListenerArn=self.cfg.listener_arn,
            Priority=self.cfg.rule_priority_base + (zlib.crc32(slug.encode()) % 8000),
            Conditions=[{"Field": "path-pattern", "Values": [f"/preview/{slug}/*"]}],
            Actions=[{"Type": "forward", "TargetGroupArn": tg}],
            Tags=[{"Key": "envior-preview", "Value": slug}],
        )
        self.ecs.create_service(
            cluster=self.cfg.cluster,
            serviceName=name,
            taskDefinition=td,
            desiredCount=1,
            launchType="FARGATE",
            networkConfiguration={
                "awsvpcConfiguration": {
                    "subnets": self.cfg.subnets,
                    "securityGroups": self.cfg.security_groups,
                    "assignPublicIp": "ENABLED",
                }
            },
            loadBalancers=[{"targetGroupArn": tg, "containerName": "app", "containerPort": port}],
            tags=[{"key": "envior-preview", "value": slug}],
        )
        started, expires = base
        return PreviewInfo(
            slug, f"http://{ALB_HOST}/preview/{slug}/", started, expires, image, False
        )

    def stop(self, preview: PreviewInfo) -> None:
        name = _tag(preview.preview_id)
        slug = preview.preview_id
        self.ecs.update_service(cluster=self.cfg.cluster, service=name, desiredCount=0)
        self.ecs.delete_service(cluster=self.cfg.cluster, service=name, force=True)
        rules = self.elb.describe_rules(ListenerArn=self.cfg.listener_arn)["Rules"]
        for rule in rules:
            for cond in rule.get("Conditions", []):
                if f"/preview/{slug}/*" in cond.get("Values", []):
                    self.elb.delete_rule(RuleArn=rule["RuleArn"])
        for tg in self.elb.describe_target_groups(Names=[name]).get("TargetGroups", []):
            self.elb.delete_target_group(TargetGroupArn=tg["TargetGroupArn"])


def _preview_times(build: dict[str, Any]) -> tuple[datetime, datetime]:
    from datetime import timedelta

    ttl = int(build.get("preview_ttl_minutes", 60))
    now = datetime.now(UTC)
    return now, now + timedelta(minutes=ttl)
