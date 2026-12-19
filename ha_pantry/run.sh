#!/usr/bin/env bashio
# shellcheck shell=bash
set -e

bashio::log.info "Starting ha-pantry..."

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

DB_PATH=/data/pantry.db
LOG_LEVEL=$(option log_level info)
SHOPPING_LIST_URL=$(option shopping_list_url "")
SHOPPING_LIST_API_KEY=$(option shopping_list_api_key "")
exec python -m ha_pantry \
    --host 0.0.0.0 \
    --port 8101 \
    --db-path "${DB_PATH}" \
    --log-level "${LOG_LEVEL}" \
    --shopping-list-url "${SHOPPING_LIST_URL}" \
    --shopping-list-api-key "${SHOPPING_LIST_API_KEY}"
