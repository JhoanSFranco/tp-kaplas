#!/usr/bin/env bash
# Phase C: one RabbitMQ user per certificate CN, and the least privilege each one needs.
#
# set_permissions -p <vhost> <user> <configure> <write> <read>   (three regexes on resource names)
#   configure: declare/delete exchanges and queues
#   write:     publish to an exchange
#   read:      consume from a queue (and bind from an exchange)
# "^$" matches nothing = no right at all. A user with no permissions on a vhost cannot even enter it.
#
# Usage: bash scripts/setup_security.sh   (from the resilience/ folder, broker running)
set -euo pipefail
export MSYS_NO_PATHCONV=1   # Git Bash: keep "/hospital" as a vhost name
ctl() { docker exec resilience-rabbitmq rabbitmqctl -q "$@"; }

for user in hospital-admin reception ambulance doctor telemetry-device monitor; do
  ctl add_user "$user" "unused-$RANDOM$RANDOM" 2>/dev/null || true
  ctl clear_password "$user"         # no password: the only way in is the certificate (EXTERNAL)
done
ctl set_user_tags hospital-admin administrator

#                    vhost       user              configure  write                     read
ctl set_permissions -p /hospital  hospital-admin   '.*'       '.*'                      '.*'
ctl set_permissions -p /telemetry hospital-admin   '.*'       '.*'                      '.*'
ctl set_permissions -p /hospital  reception        '^$'       '^hospital\.triage$'      '^$'
ctl set_permissions -p /hospital  ambulance        '^$'       '^hospital\.triage$'      '^$'
ctl set_permissions -p /hospital  doctor           '^$'       '^$'                      '^room\.(standard|emergency)$'
ctl set_permissions -p /telemetry telemetry-device '^$'       '^telemetry\.in$'         '^$'
ctl set_permissions -p /telemetry monitor          '^$'       '^$'                      '^telemetry\.vitals$'

echo "--- users ---";        ctl list_users
for vhost in /hospital /telemetry; do echo "--- permissions $vhost ---"; ctl list_permissions -p "$vhost"; done
