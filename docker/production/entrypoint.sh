#!/bin/sh
set -e

# Settings come from environment variables at runtime, so the caches are built here, not in the image.
php artisan optimize

# Only the web container migrates, so two containers starting together don't race.
if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
    php artisan migrate --force
fi

exec "$@"
