#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p evidence
{ cat /etc/os-release; uname -r; uname -m; git --version; uv --version; uvx --from ansible-core ansible --version; docker version; docker compose version; } > evidence/versions.txt 2>&1
(cd component && uv run pytest -q && uv run tenantdesk plan && uv run tenantdesk energy) | tee evidence/local.txt
uvx --from ansible-core ansible-playbook -i infra/ansible/inventory.ini infra/ansible/deploy.yml | tee evidence/deploy.txt
uvx --from ansible-core ansible-playbook -i infra/ansible/inventory.ini infra/ansible/deploy.yml | tee evidence/redeploy.txt
(cd infra && docker compose ps && docker compose exec -T db psql -U tenantdesk -d tenantdesk -f /docker-entrypoint-initdb.d/queries/q1_overdue.sql && curl -fsS http://127.0.0.1:8081/plan) | tee evidence/stand.txt
bash infra/linux_lab.sh | tee evidence/linux.txt
