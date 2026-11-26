#!/usr/bin/env bash
# Usage: ./scripts/deploy.sh [stack-name] [region] [comma-separated-blocked-country-codes]
set -euo pipefail
cd "$(dirname "$0")/.."
STACK=${1:-serverless-todo}      # lowercase letters, digits and hyphens only
REGION=${2:-eu-west-1}

(cd frontend && npm ci && npm run build)
sam build
PARAM_OVERRIDES=()
if [[ $# -ge 3 ]]; then
  PARAM_OVERRIDES=(--parameter-overrides "GeoBlockedCountries=$3")
fi
sam deploy --stack-name "$STACK" --region "$REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset --no-fail-on-empty-changeset \
  "${PARAM_OVERRIDES[@]}"

out() { aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }

API_KEY_ID=$(aws cloudformation describe-stack-resource --stack-name "$STACK" --region "$REGION" \
  --logical-resource-id ApiApiKey --query 'StackResourceDetail.PhysicalResourceId' --output text)
API_KEY=$(aws apigateway get-api-key --api-key "$API_KEY_ID" --include-value \
  --region "$REGION" --query 'value' --output text)
if [[ -z "$API_KEY" || "$API_KEY" == "None" ]]; then
  echo "Could not retrieve the API key generated for the API usage plan." >&2
  exit 1
fi

cat > frontend/dist/config.js <<CFG
window.APP_CONFIG = { clientId: "$(out UserPoolClientId)", cognitoDomain: "$(out CognitoDomain)", apiKey: "$API_KEY" };
CFG

aws s3 sync frontend/dist/ "s3://$(out BucketName)/" --delete --region "$REGION"
aws cloudfront create-invalidation --distribution-id "$(out DistributionId)" --paths "/*" >/dev/null
echo
echo "Deployed. Open: $(out SiteUrl)"
