terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    tls = {
      source  = "hashicorp/tls"
      version = "~> 4.0"
    }
  }

  backend "s3" {
    # S3 bucket and DynamoDB lock table must exist before running `terraform init`.
    # Create them manually or via AWS CLI before first use:
    #   aws s3api create-bucket --bucket platform-sentinel-tfstate --region us-east-1 --profile abody-user
    #   aws s3api put-bucket-versioning --bucket platform-sentinel-tfstate --versioning-configuration Status=Enabled --profile abody-user
    #   aws s3api put-bucket-encryption --bucket platform-sentinel-tfstate --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}' --profile abody-user
    #   aws dynamodb create-table --table-name platform-sentinel-tf-lock --attribute-definitions AttributeName=LockID,AttributeType=S --key-schema AttributeName=LockID,KeyType=HASH --billing-mode PAY_PER_REQUEST --region us-east-1 --profile abody-user
    bucket         = "platform-sentinel-tfstate"
    key            = "platform-sentinel/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "platform-sentinel-tf-lock"
    profile        = "abody-user"
  }
}

provider "aws" {
  region  = var.region
  profile = var.aws_profile
}
