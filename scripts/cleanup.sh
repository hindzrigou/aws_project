#!/usr/bin/env bash
# Usage: ./scripts/cleanup.sh [stack-name] [region]
set -euo pipefail
cd "$(dirname "$0")/.."
STACK=${1:-serverless-todo}; REGION=${2:-eu-west-1}
BUCKET=$(aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='BucketName'].OutputValue" --output text)
aws s3 rm "s3://$BUCKET" --recursive --region "$REGION"
sam delete --stack-name "$STACK" --region "$REGION" --no-prompts
echo "Stack $STACK deleted."
