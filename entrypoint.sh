#!/bin/sh
set -eu
password=$(cat /run/booking/password)
export DATABASE_URL="postgresql+asyncpg://booking:${password}@postgres:5432/meeting_rooms"
exec "$@"
