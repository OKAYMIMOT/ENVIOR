"""ECS Fargate + ALB preview backend (path-routed, tag-reaped, collision-safe)."""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from workers.provisioning.builder import ALB_HOST, PreviewInfo, ScaffoldResult, slugify
from workers.provisioning.traffic_capture import sidecar_container_def

MAX_PREVIEW_TTL_MINUTES = 60
RESERVED_CONTROL_PLANE_MAX_PRIORITY = 999
MAX_RULE_PRIORITY = 50000
MAX_PRIORITY_RETRIES = 5


@dataclass(frozen=True)
class EcsConfig:
    cluster: str = "envior-prod"
    vpc_id: str = ""
    subnets: list[str] = field(default_factory=list)
    security_groups: list[str] = field(default_factory=list)
    airgapped_security_groups: list[str] = field(default_factory=list)
    listener_arn: str = ""
    execution_role_arn: str = ""
    ecr_repo_url: str = ""  # e.g. 528965473467.dkr.ecr.us-west-2.amazonaws.com/envior-previews
    region: str = "us-west-2"
    rule_priority_base: int = 1000
    build_mode: str = "ci"  # "ci" (S3 + GitHub Actions + ECR poll) or "local"
    use_spot: bool = True
    artifacts_bucket: str = "envior-artifacts-528965473467"

    @classmethod
    def from_env(cls) -> EcsConfig:
        def lst(name: str) -> list[str]:
            return [s for s in os.environ.get(name, "").split(",") if s]

        return cls(
            cluster=os.environ.get("ENVIOR_ECS_CLUSTER", "envior-prod"),
            vpc_id=os.environ.get("ENVIOR_VPC_ID", ""),
            subnets=lst("ENVIOR_SUBNETS"),
            security_groups=lst("ENVIOR_TASK_SGS"),
            airgapped_security_groups=lst("ENVIOR_AIRGAPPED_SGS"),
            listener_arn=os.environ.get("ENVIOR_LISTENER_ARN", ""),
            execution_role_arn=os.environ.get("ENVIOR_EXEC_ROLE_ARN", ""),
            ecr_repo_url=os.environ.get("ENVIOR_PREVIEW_ECR_URL", ""),
            region=os.environ.get("AWS_REGION", "us-west-2"),
            build_mode=os.environ.get("ENVIOR_PREVIEW_BUILD_MODE", "ci"),
            use_spot=os.environ.get("ENVIOR_USE_FARGATE_SPOT", "true").lower() != "false",
            artifacts_bucket=os.environ.get(
                "ENVIOR_ARTIFACTS_BUCKET", "envior-artifacts-528965473467"
            ),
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

    def __init__(
        self,
        config: EcsConfig,
        ecs: Any = None,
        elbv2: Any = None,
        push: bool = True,
        image_builder: Any = None,
        s3: Any = None,
    ):
        missing = config.missing()
        if missing:
            raise ValueError(f"EcsConfig incomplete: {', '.join(missing)}")
        self.cfg = config
        self.push = push
        self.image_builder = image_builder
        if ecs is None or elbv2 is None:
            import boto3

            ecs = ecs or boto3.client("ecs", region_name=config.region)
            elbv2 = elbv2 or boto3.client("elbv2", region_name=config.region)
        self.ecs, self.elb, self.s3 = ecs, elbv2, s3

    def _allocate_priority(self, exclude: set[int] | None = None) -> int:
        """Return the lowest unused ALB listener rule priority >= max(rule_priority_base, 1000)."""
        base = max(self.cfg.rule_priority_base, RESERVED_CONTROL_PLANE_MAX_PRIORITY + 1)
        rules = self.elb.describe_rules(ListenerArn=self.cfg.listener_arn).get("Rules", [])
        used: set[int] = set(exclude or ())
        for rule in rules:
            prio = str(rule.get("Priority", ""))
            if prio.isdigit():
                used.add(int(prio))
        for candidate in range(base, MAX_RULE_PRIORITY):
            if candidate not in used:
                return candidate
        raise RuntimeError("No available ALB listener rule priorities.")

    def _create_rule_with_retry(
        self, slug: str, target_group_arn: str, expires: datetime
    ) -> int:
        """Create (or safely replace) a preview ALB rule with collision detection and retry."""
        path_pattern = f"/preview/{slug}/*"
        existing = self.elb.describe_rules(ListenerArn=self.cfg.listener_arn).get("Rules", [])
        for rule in existing:
            for cond in rule.get("Conditions", []):
                if path_pattern in cond.get("Values", []):
                    self.elb.delete_rule(RuleArn=rule["RuleArn"])

        tried: set[int] = set()
        for _attempt in range(MAX_PRIORITY_RETRIES):
            priority = self._allocate_priority(exclude=tried)
            tried.add(priority)
            try:
                self.elb.create_rule(
                    ListenerArn=self.cfg.listener_arn,
                    Priority=priority,
                    Conditions=[{"Field": "path-pattern", "Values": [path_pattern]}],
                    Actions=[{"Type": "forward", "TargetGroupArn": target_group_arn}],
                    Tags=[
                        {"Key": "envior-preview", "Value": slug},
                        {"Key": "envior-expires-at", "Value": expires.isoformat()},
                    ],
                )
                return priority
            except Exception as exc:
                if "PriorityInUse" not in str(exc):
                    raise
        raise RuntimeError("Failed to allocate a collision-free ALB rule priority after retries.")

    def _push_image(self, scaffold: ScaffoldResult, slug: str) -> str:
        if self.image_builder is not None:
            return str(self.image_builder.build_and_push(scaffold.project_dir, slug))
        if self.cfg.build_mode == "ci":
            from workers.provisioning.ci_builder import CiBuildConfig, CiPreviewImageBuilder

            builder = CiPreviewImageBuilder(CiBuildConfig.from_env())
            return builder.build_and_push(scaffold.project_dir, slug)
        image = f"{self.cfg.ecr_repo_url}:{slug}"
        subprocess.run(["docker", "build", "-t", image, str(scaffold.project_dir)], check=True)
        subprocess.run(["docker", "push", image], check=True)
        return image

    def start(self, manifest: dict[str, Any], scaffold: ScaffoldResult) -> PreviewInfo:
        build = manifest["build"]
        slug = slugify(manifest["project"]["id"])
        name = _tag(slug)
        port = int(build["port"])
        started, expires = _preview_times(build)
        image = self._push_image(scaffold, slug) if self.push else f"{self.cfg.ecr_repo_url}:{slug}"

        containers: list[dict[str, Any]] = [
            {
                "name": "app",
                "image": image,
                "essential": True,
                "portMappings": [{"containerPort": port}],
            }
        ]
        if build.get("capture_traffic"):
            containers.append(sidecar_container_def(port, self.cfg.artifacts_bucket, slug))

        td = self.ecs.register_task_definition(
            family=name,
            networkMode="awsvpc",
            requiresCompatibilities=["FARGATE"],
            cpu="256",
            memory="512",
            executionRoleArn=self.cfg.execution_role_arn,
            containerDefinitions=containers,
        )["taskDefinition"]["taskDefinitionArn"]
        tg = self.elb.create_target_group(
            Name=name,
            Protocol="HTTP",
            Port=port,
            VpcId=self.cfg.vpc_id,
            TargetType="ip",
            HealthCheckPath=build["health_check_path"],
        )["TargetGroups"][0]["TargetGroupArn"]
        self._create_rule_with_retry(slug, tg, expires)
        outbound = manifest.get("network", {}).get("outbound_policy", "restricted")
        sgs = (
            self.cfg.airgapped_security_groups
            if outbound == "deny" and self.cfg.airgapped_security_groups
            else self.cfg.security_groups
        )
        service_kwargs: dict[str, Any] = {
            "cluster": self.cfg.cluster,
            "serviceName": name,
            "taskDefinition": td,
            "desiredCount": 1,
            "networkConfiguration": {
                "awsvpcConfiguration": {
                    "subnets": self.cfg.subnets,
                    "securityGroups": sgs,
                    "assignPublicIp": "ENABLED",
                }
            },
            "loadBalancers": [
                {"targetGroupArn": tg, "containerName": "app", "containerPort": port}
            ],
            "tags": [
                {"key": "envior-preview", "value": slug},
                {"key": "envior-expires-at", "value": expires.isoformat()},
            ],
        }
        if self.cfg.use_spot:
            service_kwargs["capacityProviderStrategy"] = [
                {"capacityProvider": "FARGATE_SPOT", "weight": 1}
            ]
        else:
            service_kwargs["launchType"] = "FARGATE"
        self.ecs.create_service(**service_kwargs)
        scheme = os.environ.get("ENVIOR_PUBLIC_SCHEME", "https")
        return PreviewInfo(
            slug, f"{scheme}://{ALB_HOST}/preview/{slug}/", started, expires, image, False
        )

    def _stop_slug(self, slug: str) -> None:
        name = _tag(slug)
        self.ecs.update_service(cluster=self.cfg.cluster, service=name, desiredCount=0)
        self.ecs.delete_service(cluster=self.cfg.cluster, service=name, force=True)
        rules = self.elb.describe_rules(ListenerArn=self.cfg.listener_arn).get("Rules", [])
        for rule in rules:
            for cond in rule.get("Conditions", []):
                if f"/preview/{slug}/*" in cond.get("Values", []):
                    self.elb.delete_rule(RuleArn=rule["RuleArn"])
        for tg in self.elb.describe_target_groups(Names=[name]).get("TargetGroups", []):
            self.elb.delete_target_group(TargetGroupArn=tg["TargetGroupArn"])

    def stop(self, preview: PreviewInfo) -> None:
        self._stop_slug(preview.preview_id)

    def _forensic_snapshot(self, slug: str, svc: dict[str, Any]) -> str | None:
        """Archive service metadata and tags to S3 before reaping an expired preview."""
        if self.s3 is None or not self.cfg.artifacts_bucket:
            return None
        key = f"forensics/{slug}/snapshot.json"
        payload = {
            "slug": slug,
            "cluster": self.cfg.cluster,
            "captured_at": datetime.now(UTC).isoformat(),
            "service_name": svc.get("serviceName"),
            "status": svc.get("status"),
            "running_count": svc.get("runningCount", 0),
            "tags": svc.get("tags", []),
        }
        self.s3.put_object(
            Bucket=self.cfg.artifacts_bucket,
            Key=key,
            Body=json.dumps(payload, indent=2).encode("utf-8"),
            ContentType="application/json",
        )
        return key

    def scale_idle_services(self, service_names: list[str], desired_count: int = 0) -> list[str]:
        """Scale specified ECS services (e.g. idle control-plane/dashboard) to `desired_count`."""
        for svc_name in service_names:
            self.ecs.update_service(
                cluster=self.cfg.cluster, service=svc_name, desiredCount=desired_count
            )
        return service_names

    def reap_expired(self, now: datetime | None = None) -> list[str]:
        """Discover ECS services tagged with `envior-preview`, snapshot, and delete expired ones."""
        current = now or datetime.now(UTC)
        arns = self.ecs.list_services(cluster=self.cfg.cluster).get("serviceArns", [])
        if not arns:
            return []
        reaped: list[str] = []
        for idx in range(0, len(arns), 10):
            batch = arns[idx : idx + 10]
            services = self.ecs.describe_services(
                cluster=self.cfg.cluster, services=batch, include=["TAGS"]
            ).get("services", [])
            for svc in services:
                tags = {t["key"]: t["value"] for t in svc.get("tags", [])}
                slug = tags.get("envior-preview")
                exp_raw = tags.get("envior-expires-at")
                if not slug or not exp_raw:
                    continue
                try:
                    expires_at = datetime.fromisoformat(exp_raw)
                except ValueError:
                    continue
                if expires_at <= current:
                    self._forensic_snapshot(slug, svc)
                    self._stop_slug(slug)
                    reaped.append(slug)
        return reaped


def _preview_times(build: dict[str, Any]) -> tuple[datetime, datetime]:
    raw_ttl = int(build.get("preview_ttl_minutes", MAX_PREVIEW_TTL_MINUTES))
    ttl = min(max(1, raw_ttl), MAX_PREVIEW_TTL_MINUTES)
    now = datetime.now(UTC)
    return now, now + timedelta(minutes=ttl)
