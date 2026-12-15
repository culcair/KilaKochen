#!/usr/bin/env bash
# Einmalig auf dem Server per SSH ausführen (im Repo-Root):
#   ssh <user>@<host> "cd /var/www/vhosts/<sub>/httpdocs/kilakochen && ./scripts/install-server-hooks.sh"
# Installiert git-Hooks, damit Plesk-Git-Pulls (Webhook-Deployment) automatisch
# scripts/post-deploy.sh ausführen.
set -euo pipefail
cd "$(dirname "$0")/.."

HOOK_DIR=.git/hooks
mkdir -p "$HOOK_DIR" logs

for hook in post-merge post-checkout; do
  cat > "$HOOK_DIR/$hook" <<'EOF'
#!/bin/sh
# Plesk git pull -> Post-Deploy ausführen (Logs nach logs/deploy.log)
ROOT="$(git rev-parse --show-toplevel)"
mkdir -p "$ROOT/logs"
if "$ROOT/scripts/post-deploy.sh" >> "$ROOT/logs/deploy.log" 2>&1; then
  echo "post-deploy OK ($(date -Is))" >> "$ROOT/logs/deploy.log"
else
  echo "post-deploy FEHLGESCHLAGEN ($(date -Is))" >> "$ROOT/logs/deploy.log"
fi
EOF
  chmod +x "$HOOK_DIR/$hook"
done

echo "Hooks installiert: $HOOK_DIR/post-merge, $HOOK_DIR/post-checkout"
echo "Tipp: 'vendor/' und '.env' müssen vorher auf dem Server liegen (siehe docs/DEPLOY_PLESK.md)."
