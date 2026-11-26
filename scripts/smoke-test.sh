#!/usr/bin/env bash
# End-to-end checks: auth (401/200), CRUD, and WAF rate limiting (403).
# Usage: ./scripts/smoke-test.sh [stack-name] [region]
set -euo pipefail
STACK=${1:-serverless-todo}; REGION=${2:-eu-west-1}
DIR="$(dirname "$0")"
SITE=$(aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='SiteUrl'].OutputValue" --output text)
API="$SITE/api/todos"
TOKEN=$("$DIR/get-token.sh" "$STACK" "$REGION")
API_KEY_ID=$(aws cloudformation describe-stack-resource --stack-name "$STACK" --region "$REGION" \
  --logical-resource-id ApiApiKey --query 'StackResourceDetail.PhysicalResourceId' --output text)
API_KEY=$(aws apigateway get-api-key --api-key "$API_KEY_ID" --include-value \
  --region "$REGION" --query 'value' --output text)
if [[ -z "$API_KEY" || "$API_KEY" == "None" ]]; then
  echo "Could not retrieve the API key generated for the API usage plan." >&2
  exit 1
fi
AUTH=(-H "Authorization: $TOKEN" -H "x-api-key: $API_KEY")

echo "1) No token       -> expected 401"
curl -s -o /dev/null -w "   HTTP %{http_code}\n" "$API" -H "x-api-key: $API_KEY"

echo "2) Create todo    -> expected 201"
CREATED=$(curl -s -w "\n%{http_code}" -X POST "$API" "${AUTH[@]}" \
  -H "Content-Type: application/json" -d '{"title":"Pass the SAA exam"}')
echo "   HTTP $(echo "$CREATED" | tail -1)"
ID=$(echo "$CREATED" | head -1 | python3 -c 'import sys,json; print(json.load(sys.stdin)["todoId"])')

echo "3) List todos     -> expected 200"
curl -s -w "\n   HTTP %{http_code}\n" "$API" "${AUTH[@]}"

echo "4) Mark done      -> expected 200"
curl -s -o /dev/null -w "   HTTP %{http_code}\n" -X PUT "$API/$ID" "${AUTH[@]}" \
  -H "Content-Type: application/json" -d '{"status":"done"}'

echo "5) Delete         -> expected 204"
curl -s -o /dev/null -w "   HTTP %{http_code}\n" -X DELETE "$API/$ID" "${AUTH[@]}"

echo "6) Flood (WAF rate limit) -> expect 403 after ~100+ requests within 5 min"
for i in $(seq 1 250); do
  curl -s -o /dev/null -w "%{http_code}\n" "$API" "${AUTH[@]}"
done | sort | uniq -c
