resource "aws_ecs_cluster" "poc_lab" {
  name = "universal-poc-lab-cluster"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

resource "aws_sqs_queue" "provisioning_jobs" {
  name                      = "universal-poc-lab-provisioning-jobs"
  visibility_timeout_seconds = 300
  message_retention_seconds  = 86400
  sqs_managed_sse_enabled    = true
}
