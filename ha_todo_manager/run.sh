#!/usr/bin/env bashio
# shellcheck shell=bash
set -e

bashio::log.info "Starting ha-todo-manager..."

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

DB_PATH=/data/todo.db
LOG_LEVEL=$(option log_level info)
WEBHOOK_SECRET=$(option ha_webhook_secret "")
PERSON_SYNC_INTERVAL_HOURS=$(option person_sync_interval_hours 6)
MATERIALISE_INTERVAL_MINUTES=$(option materialise_interval_minutes 60)

exec python -m ha_todo_manager \
    --host 0.0.0.0 \
    --port 8100 \
    --db-path "${DB_PATH}" \
    --log-level "${LOG_LEVEL}" \
    --webhook-secret "${WEBHOOK_SECRET}" \
    --person-sync-interval-hours "${PERSON_SYNC_INTERVAL_HOURS}" \
    --materialise-interval-minutes "${MATERIALISE_INTERVAL_MINUTES}"
