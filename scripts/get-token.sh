#!/usr/bin/env bash
# Creates a test user (if needed) and prints a Cognito ID token.
# Usage: ./scripts/get-token.sh [stack-name] [region] [email] [password]
set -euo pipefail
STACK=${1:-serverless-todo}; REGION=${2:-eu-west-1}
EMAIL=${3:-tester@example.com}; PASS=${4:-'Test1234!pass'}

out() { aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }
POOL=$(out UserPoolId); CLIENT=$(out UserPoolClientId)

aws cognito-idp admin-create-user --user-pool-id "$POOL" --username "$EMAIL" \
  --user-attributes Name=email,Value="$EMAIL" Name=email_verified,Value=true \
  --message-action SUPPRESS --region "$REGION" >/dev/null 2>&1 || true
aws cognito-idp admin-set-user-password --user-pool-id "$POOL" --username "$EMAIL" \
  --password "$PASS" --permanent --region "$REGION"

aws cognito-idp initiate-auth --auth-flow USER_PASSWORD_AUTH --client-id "$CLIENT" \
  --auth-parameters USERNAME="$EMAIL",PASSWORD="$PASS" --region "$REGION" \
  --query 'AuthenticationResult.IdToken' --output text
