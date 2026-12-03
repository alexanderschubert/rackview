# Developing RackView

[Deutsche Fassung](ENTWICKLUNG.md)

To run RackView, the finished image is enough, see the [README](README.md). This page
is for anyone who works on the source code or wants to build the image themselves.

## Layout

```
backend/                  Laravel API (PHP 8.4)
  docker/                 Production image of the Compose stack (Nginx + PHP-FPM)
frontend/                 Vue 3 interface (Vite)
docker/
  app/                    Single-container image: Nginx, PHP-FPM, PostgreSQL, cron
  backup/                 Backup container of the Compose stack (cron + pg_dump)
  entrypoint.sh           Entrypoint of the development container
  php.Dockerfile          Development image (php -S)
templates/rackview.xml    Unraid template, also used by the app catalog
ca_profile.xml            Profile in the Unraid app catalog
unraid/                   Guide and icon for Unraid
docs/                     Project page (GitHub Pages) and images
.github/workflows/        builds, checks and publishes the image
docker-compose.yml        Development setup (project: rackview)
docker-compose.prod.yml   Production setup from source (project: rackview-prod)
```

There are two ways to run RackView, and each has its own files:

- **Single container** (`docker/app/`) – the published image. One port, one data
  path, and the database runs inside the container.
- **Compose stack** (`docker-compose*.yml`, `backend/docker/`,
  `frontend/Dockerfile.prod`) – four separate containers. Meant for development
  with hot reload.

So always check changes to the setup in both worlds.

## Building the image yourself

Build from the project root:

```bash
docker build -f docker/app/Dockerfile -t rackview:latest .
```

or with the helper script, which also adds a tag with the Git revision:

```bash
NUR_BAUEN=1 bash docker/app/bauen.sh
```

The first build takes a few minutes (PHP extensions, Composer, npm). Later builds
are much faster as long as `composer.lock` and `package-lock.json` do not change.

GitHub Actions ([`.github/workflows/image.yml`](.github/workflows/image.yml))
builds the published image on every push to `main`. Before publishing, the workflow
starts a fresh container and queries the API – a build that does not start never
reaches the registry.

## Publishing a release

```bash
git tag v1.2.0
git push origin v1.2.0
```

The workflow builds `ghcr.io/alexanderschubert/rackview:1.2.0` and `:1.2` from it.
Afterwards, on GitHub choose *Releases → Draft a new release*, select the tag and
write down what changed.

## Development setup

All credentials and ports come from a `.env` in the project root. This file is
deliberately not in Git:

```sh
cp .env.example .env
```

Then set at least `DB_PASSWORD` in the `.env`. `APP_KEY` may stay empty on the
first start – the development entrypoint generates a key and stores it in
`backend/.env`. To keep it stable across restarts, copy the generated value into
the root `.env` afterwards.

> **Note:** PostgreSQL only picks up `DB_DATABASE`, `DB_USERNAME` and `DB_PASSWORD`
> on the very first start. Later changes only take effect after resetting the data
> directory, or with `ALTER USER … WITH PASSWORD …` in the running container.

```sh
docker compose up -d --build
```

| Service    | Address                 | Description                        |
|------------|-------------------------|------------------------------------|
| Frontend   | http://localhost:5173   | Vite dev server with hot reload    |
| Backend    | http://localhost:8022   | Laravel via `php -S`               |
| PostgreSQL | `localhost:55432`       | for external tools only            |

The Vite dev server forwards `/api` internally to the `app` container (see
`frontend/vite.config.js`), so the frontend works with relative API paths – just
like in production.

Migrations run automatically on every start of the `app` container. Set
`AUTO_MIGRATE=false` in the `.env` to turn this off.

## Production setup from source

```sh
docker compose -f docker-compose.prod.yml up -d --build
```

Both stacks are separate Compose projects (`rackview` and `rackview-prod`) with
their own container names, networks, volumes and ports. They can therefore run
side by side without problems.

Differences from the development setup:

- **Backend** runs as Nginx + PHP-FPM with OPcache enabled instead of `php -S`,
  with precompiled config, route and view caches.
- **Frontend** is built into static files (`npm run build`) and served by Nginx;
  the same Nginx forwards `/api` to the backend.
- **Only one port** is open to the outside (`PROD_PORT`, default 8080). The backend
  and the database are reachable only inside the internal Docker network.
- `APP_ENV=production` and `APP_DEBUG=false` are fixed.
- The database lives in the named volume `rackview-db-data`, **not** in the
  `./docker/postgres` bind mount of the development setup.

`APP_KEY` must be set in the `.env` for production; the entrypoint deliberately
does not generate one, because that would invalidate all encrypted values. To
generate a key:

```sh
docker compose -f docker-compose.prod.yml run --rm backend php artisan key:generate --show
```

## Database backups in the Compose stack

Each stack has its own `backup` container that stores `pg_dump` dumps via cron: the
development stack in `backups/postgres/`, the production stack in
`backups/postgres-prod/` (`BACKUP_DIR` and `PROD_BACKUP_DIR`). By default they run
daily at 03:00 and are kept for 14 days (`BACKUP_SCHEDULE`, `RETENTION_DAYS`). When
the container starts, a first backup is taken immediately.

```sh
# back up by hand
docker compose exec backup /usr/local/bin/backup.sh

# restore (development stack)
gunzip -c backups/postgres/rackview_JJJJMMTT_HHMMSS.sql.gz | docker compose exec -T db psql -U rackview -d rackview
```

The `JJJJMMTT_HHMMSS` part of the file name is the date and time of the backup
(year, month, day, then hour, minute, second).

## Moving data between the stacks

```sh
docker compose up -d --wait db
docker compose exec -T db pg_dump -U rackview -d rackview --data-only --disable-triggers > /tmp/rackview-daten.sql
docker compose -f docker-compose.prod.yml exec -T db psql -U rackview -d rackview < /tmp/rackview-daten.sql
```

`--wait` is important: without it, `up -d` returns before PostgreSQL accepts
connections. `--data-only` is right because the schema in the production stack has
already been created by the migrations.

The move from the Compose stack to the single-container image is described in
[unraid/README.md](unraid/README.md#4-umzug-vom-compose-stapel) (German).
