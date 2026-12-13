#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
docker run --rm -i -v "$root/component/data/sample:/data:ro" ubuntu:24.04 bash -s <<'INNER'
set -eu
groupadd dispatch
useradd -m -G dispatch disp1
useradd -m tech1
mkdir -p /srv/tenantdesk/acts
chown root:dispatch /srv/tenantdesk/acts
chmod 2770 /srv/tenantdesk/acts
ls -ld /srv/tenantdesk/acts
su disp1 -c 'umask 007; echo "Учебный акт по заявке 212" > /srv/tenantdesk/acts/akt_212.txt'
ls -l /srv/tenantdesk/acts
if su tech1 -c 'cat /srv/tenantdesk/acts/akt_212.txt'; then echo 'Ошибка: доступ разрешен'; exit 1; fi
wc -l /data/service_request.csv
awk -F, 'NR > 1 && $7 != "выполнена" { n[$6]++ } END { for (c in n) print n[c],c }' /data/service_request.csv | sort -rn
INNER
