# ECS Fargate Runtime for Control Plane & Dashboard
terraform {
  required_version = ">= 1.7.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
}

variable "region" {
  type    = string
  default = "us-west-2"
}

variable "environment_name" {
  type    = string
  default = "prod"
}

resource "aws_ecs_cluster" "envior" {
  name = "envior-${var.environment_name}"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

resource "aws_cloudwatch_log_group" "control_plane" {
  name              = "/ecs/envior-${var.environment_name}/control-plane"
  retention_in_days = 30
}

resource "aws_iam_role" "ecs_task_execution" {
  name = "envior-${var.environment_name}-ecs-exec"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "ecs_task_execution" {
  role       = aws_iam_role.ecs_task_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_ecr_repository" "control_plane" {
  name                 = "envior-control-plane"
  image_tag_mutability = "MUTABLE"
  force_delete         = true
}

resource "aws_ecr_repository" "dashboard" {
  name                 = "envior-dashboard"
  image_tag_mutability = "MUTABLE"
  force_delete         = true
}

output "cluster_arn" {
  value = aws_ecs_cluster.envior.arn
}

output "log_group_name" {
  value = aws_cloudwatch_log_group.control_plane.name
}

output "task_execution_role_arn" {
  value = aws_iam_role.ecs_task_execution.arn
}

output "control_plane_ecr_url" {
  value = aws_ecr_repository.control_plane.repository_url
}

output "dashboard_ecr_url" {
  value = aws_ecr_repository.dashboard.repository_url
}
