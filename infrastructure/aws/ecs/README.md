# ECS OpenTofu state

This root module uses the shared S3 state bucket and DynamoDB lock table created
by `../state-backend`. Initialize it with `tofu init` before planning.

The state key must be reconciled with the already-deployed ECS infrastructure
before applying. If the state is empty, import the existing resources and review
the resulting plan; do not apply a plan that proposes recreating resources that
already exist in AWS.
