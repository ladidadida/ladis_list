#!/usr/bin/env bashio
# shellcheck shell=bash
set -e

bashio::log.info "Starting ha-shopping-list..."

# Options are read from the file the Supervisor writes, so startup needs no
# Supervisor API access.
OPTIONS=/data/options.json
option() {
    if [[ -f "${OPTIONS}" ]]; then
        jq -r --arg key "$1" --arg default "$2" '.[$key] // $default' "${OPTIONS}"
    else
        echo "$2"
    fi
}

DB_PATH=/data/shoppinglist.db
LOG_LEVEL=$(option log_level info)
API_KEY=$(option api_key "")
exec python -m ha_shopping_list \
    --host 0.0.0.0 \
    --port 8099 \
    --db-path "${DB_PATH}" \
    --log-level "${LOG_LEVEL}" \
    --api-key "${API_KEY}"
