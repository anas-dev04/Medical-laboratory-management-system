#!/usr/bin/env bash
set -e
if [ -z "$1" ] || [ -z "$2" ]; then
  echo "Usage: ./scripts/restore_db.sh <target_db_name> <path_to_dump_file>"
  exit 1
fi
TARGET_DB="$1"
DUMP_FILE="$2"
docker exec -t laborax_postgres createdb -U odoo "$TARGET_DB" || true
docker exec -i laborax_postgres pg_restore -U odoo -d "$TARGET_DB" --no-owner --role=odoo < "$DUMP_FILE"
echo "Restored $DUMP_FILE into $TARGET_DB"
