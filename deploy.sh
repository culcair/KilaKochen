#!/usr/bin/env bash
# Manuelles Deploy per SSH: git pull + Post-Deploy-Schritte.
# Auf Plesk mit Git-Webhook genügt ein Push – siehe docs/DEPLOY_PLESK.md.
set -euo pipefail
cd "$(dirname "$0")"

git pull --ff-only
./scripts/post-deploy.sh
