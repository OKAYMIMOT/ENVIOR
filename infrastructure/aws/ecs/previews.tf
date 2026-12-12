# Ephemeral preview infrastructure for the Automated Project Builder.
# Preview services/target groups/listener rules themselves are created at runtime
# by workers/provisioning/ecs_preview.py and reaped by TTL; this file only provides
# the shared prerequisites and least-privilege permissions.

resource "aws_ecr_repository" "previews" {
  name                 = "envior-previews"
  image_tag_mutability = "MUTABLE"
  force_delete         = true

  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "previews" {
  repository = aws_ecr_repository.previews.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Expire preview images after 7 days"
      selection = {
        tagStatus   = "any"
        countType   = "sinceImagePushed"
        countUnit   = "days"
        countNumber = 7
      }
      action = { type = "expire" }
    }]
  })
}

# Preview tasks accept traffic only from the ALB, on non-privileged ports.
resource "aws_security_group" "previews" {
  name        = "envior-${var.environment_name}-preview-sg"
  description = "ALB to ephemeral preview tasks"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    from_port       = 1024
    to_port         = 9999
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# Air-gapped preview SG: ALB ingress only, zero outbound internet egress.
resource "aws_security_group" "previews_airgapped" {
  name        = "envior-${var.environment_name}-preview-airgap-sg"
  description = "Air-gapped ALB-only preview tasks (zero egress)"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    from_port       = 1024
    to_port         = 9999
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }
}

# Task role for the control plane so it can manage previews.
resource "aws_iam_role" "control_plane_task" {
  name = "envior-${var.environment_name}-control-plane-task"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "control_plane_previews" {
  name = "manage-previews"
  role = aws_iam_role.control_plane_task.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "PreviewEcs"
        Effect = "Allow"
        Action = [
          "ecs:RegisterTaskDefinition",
          "ecs:DeregisterTaskDefinition",
          "ecs:CreateService",
          "ecs:UpdateService",
          "ecs:DeleteService",
          "ecs:DescribeServices",
          "ecs:ListServices",
          "ecs:TagResource",
        ]
        Resource = "*"
      },
      {
        Sid    = "PreviewAlb"
        Effect = "Allow"
        Action = [
          "elasticloadbalancing:CreateTargetGroup",
          "elasticloadbalancing:DeleteTargetGroup",
          "elasticloadbalancing:CreateRule",
          "elasticloadbalancing:DeleteRule",
          "elasticloadbalancing:DescribeRules",
          "elasticloadbalancing:DescribeTargetGroups",
          "elasticloadbalancing:AddTags",
        ]
        Resource = "*"
      },
      {
        Sid      = "PassExecRole"
        Effect   = "Allow"
        Action   = "iam:PassRole"
        Resource = aws_iam_role.ecs_task_execution.arn
      },
      {
        Sid      = "PreviewArtifacts"
        Effect   = "Allow"
        Action   = ["s3:PutObject", "s3:GetObject"]
        Resource = "${aws_s3_bucket.artifacts.arn}/*"
      },
      {
        Sid      = "PreviewEcrPoll"
        Effect   = "Allow"
        Action   = ["ecr:DescribeImages"]
        Resource = aws_ecr_repository.previews.arn
      },
      {
        Sid      = "PreviewGithubPat"
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = aws_secretsmanager_secret.github_preview_pat.arn
      },
      {
        Sid      = "DispatchJobsQueue"
        Effect   = "Allow"
        Action   = ["sqs:SendMessage"]
        Resource = aws_sqs_queue.jobs.arn
      },
    ]
  })
}

output "preview_ecr_url" {
  value = aws_ecr_repository.previews.repository_url
}

output "preview_security_group_id" {
  value = aws_security_group.previews.id
}

output "preview_listener_arn" {
  value = local.active_listener_arn
}

resource "aws_secretsmanager_secret" "github_preview_pat" {
  name        = "envior/${var.environment_name}/github-preview-pat"
  description = "Fine-grained GitHub PAT (Actions: write on OKAYMIMOT/envior) for preview image builds"
}

resource "aws_iam_role_policy" "github_actions_preview_s3" {
  name = "read-preview-scaffolds"
  role = aws_iam_role.github_actions_ecr.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "ReadPreviewScaffolds"
      Effect   = "Allow"
      Action   = ["s3:GetObject"]
      Resource = "${aws_s3_bucket.artifacts.arn}/previews/*"
    }]
  })
}

output "github_preview_pat_secret_arn" {
  value = aws_secretsmanager_secret.github_preview_pat.arn
}
