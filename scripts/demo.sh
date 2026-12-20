#!/usr/bin/env bash
# Single-purpose launcher for the isolated defense stack; never changes other stacks.
set -euo pipefail
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
action=${1:-}
id=defense
case "$action" in start|stop) ;; *) echo 'Usage: bash scripts/demo.sh {start|stop}' >&2; exit 2 ;; esac
command -v docker >/dev/null && docker compose version >/dev/null 2>&1 && docker info >/dev/null 2>&1 || {
    echo 'Docker is not ready in this WSL distro. Open Docker Desktop and enable WSL integration for this distro.' >&2
    exit 1
}
export TH8_STATE_ROOT="${XDG_STATE_HOME:-$HOME/.local/state}/bank-defense"
case "$action" in
    start)
        if [[ ! -s "$TH8_STATE_ROOT/$id/.env" ]]; then
            command -v openssl >/dev/null || { echo 'Install OpenSSL in WSL, then try again.' >&2; exit 1; }
            bash "$repo/scripts/th8.sh" init "$id"
        fi
        bash "$repo/scripts/th8.sh" up "$id"
        printf '%s\n' 'Web: http://127.0.0.1:25173' 'Mailpit: http://127.0.0.1:28025' 'Eureka: http://127.0.0.1:28761'
        ;;
    stop)
        if [[ -s "$TH8_STATE_ROOT/$id/.env" ]]; then
            bash "$repo/scripts/th8.sh" down "$id"
        else
            echo 'No demo run has been initialized.'
        fi
        ;;
esac
