#!/usr/bin/env bash
docker compose logs -f --tail=100 "${1:-odoo}"
