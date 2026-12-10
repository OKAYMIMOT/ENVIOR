terraform {
  backend "s3" {
    bucket         = "envior-tofu-state-528965473467"
    key            = "envior/ecs/terraform.tfstate"
    region         = "us-west-2"
    dynamodb_table = "envior-tofu-locks"
    encrypt        = true
  }
}
