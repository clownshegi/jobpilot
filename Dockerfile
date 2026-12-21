# syntax=docker/dockerfile:1
# Production image. The same image runs the web server (FrankenPHP), Horizon, Reverb and the scheduler;
# docker-compose.prod.yml picks the command. Local development does not use it.

# PHP dependencies, without dev packages.
FROM composer:2 AS vendor
WORKDIR /app
COPY composer.json composer.lock ./
RUN composer install --no-dev --no-scripts --no-autoloader --prefer-dist --ignore-platform-reqs
COPY . .
RUN composer dump-autoload --optimize --no-dev --no-scripts

# Front-end build. Ziggy's Vue plugin is imported from vendor/, hence the PHP stage first.
# VITE_* values are compiled into the JavaScript, so they are build arguments, not runtime settings.
FROM node:22-alpine AS assets
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY --from=vendor /app ./
ARG VITE_APP_NAME=JobPilot
ARG VITE_REVERB_APP_KEY
ARG VITE_REVERB_HOST
ARG VITE_REVERB_PORT=443
ARG VITE_REVERB_SCHEME=https
RUN npm run build

FROM dunglas/frankenphp:1-php8.4-alpine
# pcntl for Horizon, intl for number and date formatting.
RUN install-php-extensions pdo_pgsql pcntl intl opcache zip
RUN cp "$PHP_INI_DIR/php.ini-production" "$PHP_INI_DIR/php.ini"
COPY docker/production/php.ini "$PHP_INI_DIR/conf.d/zz-jobpilot.ini"

WORKDIR /app
COPY --from=vendor /app ./
COPY --from=assets /app/public/build ./public/build
COPY docker/production/Caddyfile /etc/frankenphp/Caddyfile
COPY docker/production/entrypoint.sh /usr/local/bin/jobpilot-entrypoint

RUN chmod +x /usr/local/bin/jobpilot-entrypoint \
    && php artisan package:discover \
    && chown -R www-data:www-data storage bootstrap/cache

ENTRYPOINT ["jobpilot-entrypoint"]
CMD ["frankenphp", "run", "--config", "/etc/frankenphp/Caddyfile"]
