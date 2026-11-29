#!/usr/bin/env bash
# Prepares the throw-away SonarQube Community server that runs as a service container in CI:
# waits for it, replaces the default admin password, creates an analysis token (exported as
# SONAR_TOKEN) and installs the SQE quality gate from tests/team/ci/thresholds.json.
set -euo pipefail
SONAR="${SONAR_HOST_URL:-http://localhost:9000}"
NEWPASS="${SONAR_ADMIN_PASSWORD:-SqeCiAdmin#2026}"
status=""
for _ in $(seq 1 120); do
  status=$(curl -s "$SONAR/api/system/status" | python3 -c "import sys,json; print(json.load(sys.stdin).get('status',''))" 2>/dev/null || echo "")
  if [ "$status" = "UP" ]; then break; fi
  sleep 5
done
if [ "$status" != "UP" ]; then echo "SonarQube did not reach UP (last status: $status)"; exit 1; fi
curl -sf -u admin:admin -X POST "$SONAR/api/users/change_password" \
  --data-urlencode "login=admin" --data-urlencode "previousPassword=admin" --data-urlencode "password=$NEWPASS"
AUTH="admin:$NEWPASS"
TOKEN=$(curl -sf -u "$AUTH" -X POST "$SONAR/api/user_tokens/generate" \
  --data-urlencode "name=ci-$(date +%s)" --data-urlencode "type=GLOBAL_ANALYSIS_TOKEN" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")
echo "::add-mask::$TOKEN"
echo "SONAR_TOKEN=$TOKEN" >> "${GITHUB_ENV:-/dev/null}"
echo "SONAR_AUTH=$AUTH" >> "${GITHUB_ENV:-/dev/null}"
python3 tests/team/ci/sonar_admin.py --host "$SONAR" --auth "$AUTH" setup --config tests/team/ci/thresholds.json
