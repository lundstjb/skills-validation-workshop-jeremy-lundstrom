#!/usr/bin/env bash
# Deploy one MCP server to Cloud Run (IAM-authenticated, single instance).
#
# Usage: scripts/deploy_mcp.sh ads_backend|osrm
#
# The server packages import as `mcp_servers.<name>`, so the script stages a
# minimal build context (package plus Dockerfile) and deploys from source.
set -euo pipefail

PKG="${1:?usage: deploy_mcp.sh ads_backend|osrm}"
PROJECT="${GOOGLE_CLOUD_PROJECT:-qwiklabs-gcp-00-530687b04b9e}"
REGION="${REGION:-us-east1}"

case "$PKG" in
  ads_backend) SERVICE="ads-backend-mcp" ;;
  osrm) SERVICE="osrm-mcp" ;;
  *) echo "unknown package: $PKG" >&2; exit 2 ;;
esac

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

mkdir -p "$STAGE/mcp_servers"
cp "$ROOT/mcp_servers/__init__.py" "$STAGE/mcp_servers/"
cp -R "$ROOT/mcp_servers/$PKG" "$STAGE/mcp_servers/$PKG"
find "$STAGE" -name __pycache__ -type d -prune -exec rm -rf {} +
mv "$STAGE/mcp_servers/$PKG/Dockerfile" "$STAGE/Dockerfile"

gcloud run deploy "$SERVICE" \
  --project "$PROJECT" \
  --region "$REGION" \
  --source "$STAGE" \
  --no-allow-unauthenticated \
  --max-instances 1 \
  --quiet

gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" \
  --format 'value(status.url)'
