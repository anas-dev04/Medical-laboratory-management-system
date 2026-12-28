#!/usr/bin/env bash
set -e
mkdir -p backups
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
DB_NAME="${1:-postgres}"
docker exec -t laborax_postgres pg_dump -U odoo -F c "$DB_NAME" > "backups/${DB_NAME}_${TIMESTAMP}.dump"
echo "Backup saved to backups/${DB_NAME}_${TIMESTAMP}.dump"
