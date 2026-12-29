#!/bin/sh
# One schema and one login role per service. A role owns its schema and cannot see the others.
set -eu

create_service_role() {
  psql -v ON_ERROR_STOP=1 -v role="$1" -v password="$2" \
    --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
CREATE ROLE :"role" LOGIN PASSWORD :'password';
CREATE SCHEMA :"role" AUTHORIZATION :"role";
SQL
}

create_service_role network "$NETWORK_DB_PASSWORD"
create_service_role tracking "$TRACKING_DB_PASSWORD"
create_service_role arrivals "$ARRIVALS_DB_PASSWORD"
