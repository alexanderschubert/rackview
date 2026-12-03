# RackView on Unraid

[Deutsche Fassung](README.md) · [Project documentation](../README-en.md)

Everything RackView needs is in **one** container: the interface, the API and the
PostgreSQL database. You install and update it through Unraid's Docker page.

| File | Purpose |
| --- | --- |
| `../templates/rackview-en.xml` | Template for Unraid with English field names and descriptions – the one this guide assumes |
| `../templates/rackview.xml` | The same template with German field names – the app catalog uses this file |
| `rackview-icon.png` | Icon for the Docker overview |
| `../docker/app/Dockerfile` | Build instructions for the image |

The finished image is at `ghcr.io/alexanderschubert/rackview` – there is nothing to
build yourself.

> **Note:** a few log lines of the container are still in German, such as
> `RackView ist bereit`. This guide quotes them exactly as the container prints them
> and adds the English meaning in brackets. If you use the German template instead,
> its field names are *Weboberfläche* (web interface port), *Datenpfad* (data path),
> *Zeitzone* (time zone) and *Selbstregistrierung* (self-registration).

---

## Why one container instead of four

Containers on Unraid's default "bridge" network **cannot** reach each other by
name. A stack of interface, API and database in separate containers would therefore
need its own network or fixed IP addresses – both error-prone, and both have to be
redone by hand with every reinstall.

Hence this image: one port, one data path, done.

If you still want to run the database separately, enter `DB_HOST` (plus name, user,
password) – the built-in database then stays off. So the same image can do both.

### What lives where

Everything persistent is in the data path, which is `/config` inside the container:

```
/config/db              PostgreSQL data directory
/config/uploads         uploaded device images
/config/backups         nightly database backups
/config/app.key         Laravel application key
/config/db-passwort     password of the built-in database
```

> **The application key matters.** It encrypts the 2FA secrets. If `app.key` is
> lost, nobody can sign in with two-factor any more, and all sessions become invalid.

---

## 1. Installing

**Through the app catalog** – the easy way: **Apps** → search for **RackView** →
**Install**. The edit window from section 2 opens.

**Without the app catalog** – for example if the *Community Applications* plugin is
missing: fetch the template onto the USB stick in Unraid's console (`>_` at the top
right),

```bash
wget -O /boot/config/plugins/dockerMan/templates-user/my-RackView.xml \
  https://raw.githubusercontent.com/alexanderschubert/rackview/main/templates/rackview-en.xml
```

then choose **Docker** → **Add Container**, and at the top under *Select a template*
pick the entry **RackView** under **User templates**.

---

## 2. Checking the fields and starting

In the edit window:

| Field | Value |
| --- | --- |
| Web interface port | `8080` – or another free port |
| Data path | `/mnt/user/appdata/rackview-app` |
| Time zone | `Europe/Berlin` |
| Self-registration | `true` for the first account |

Then **Apply**.

Unraid downloads the image and starts the container. The **first start takes
longer**: PostgreSQL creates its data directory and Laravel runs the migrations.
The log shows what is happening:

```bash
docker logs -f RackView
```

Once it says `RackView ist bereit` ("RackView is ready"), the interface is available
at `http://<server>:8080`. On the first visit you create an account – the first
account automatically becomes administrator. Afterwards, set self-registration to
`false`, especially if RackView is reachable from the internet.

> If you keep the source code on the server yourself: the data path must **not** point
> to that folder. That is why it has its own folder, `rackview-app`.

---

## 3. Updates

In Unraid: **Docker** → **Check for Updates** at the bottom → *update ready* appears
next to RackView → click it. Alternatively, the container's context menu has
**Force update** (turn on *Advanced View* at the top right for that).

The container pulls the new image and restarts. Migrations run automatically, and the
data in the data path stays untouched.

**Pinning a specific version:** in the *Repository* field, enter a version number
instead of `:latest`, for example `ghcr.io/alexanderschubert/rackview:1.0.0`. The
available versions are listed under
[Packages](https://github.com/alexanderschubert/rackview/pkgs/container/rackview).
Every single build also has a tag `sha-<commit>` – which lets you go back to a build
between two versions as well.

> **If you downloaded the template again, check the port and the data path.** The
> template contains the defaults `8080` and `/mnt/user/appdata/rackview-app`. When you
> replace `/boot/config/plugins/dockerMan/templates-user/my-RackView.xml`, they
> overwrite what you had set. With the port you notice immediately – if something is
> already there, the start fails with `Bind for 0.0.0.0:8080 failed: port is already
> allocated`. With the data path you notice too late: RackView creates an empty
> database in the new path, and your data seems to have vanished (it is untouched in
> the old path). So go through every field in the edit window before you press
> *Apply*.

---

## 4. Moving from the Compose stack

If you have been running RackView from the source code with
`docker-compose.prod.yml`, put the data in place **before the first start** of the
new container. The entrypoint then imports it on its own, as long as the database is
still empty.

```bash
ZIEL=/mnt/user/appdata/rackview-app
mkdir -p "$ZIEL/uploads"

# 1. Take over the application key – otherwise the 2FA setups are gone
grep '^APP_KEY=' /path/to/source/.env | cut -d= -f2- > "$ZIEL/app.key"
chmod 600 "$ZIEL/app.key"

# 2. Back up the database
docker exec rackview-prod-db pg_dump -U rackview rackview > "$ZIEL/restore.sql"

# 3. Take over the device images
docker cp rackview-prod-backend:/var/www/html/storage/app/public/. "$ZIEL/uploads/"
```

(`ZIEL` means "target" – it is just a variable name.)

Only then create the container. While the old stack is running, port 8080 is taken –
so first put the new container on another port, for example `8081`. The log must show
`Importiere … restore.sql` ("Importing … restore.sql") and `Import abgeschlossen`
("Import finished"). The imported file is then renamed (`restore.sql.importiert-…`,
that is "imported") and can be deleted.

If everything is right, the old stack can go:

```bash
docker compose -f docker-compose.prod.yml down
```

Afterwards, set the container's port back to 8080 (Docker → RackView → *Edit*), so
the old bookmarks work again.

---

## 5. Backups

Every night at 3 o'clock, the container writes a dump to `/config/backups` and removes
files older than 14 days (both adjustable). Device images are not part of it – they
are ordinary files in the data path and are therefore included in any backup of the
data path, for example through the *CA Appdata Backup* plugin.

Backing up by hand:

```bash
docker exec RackView rackview-sicherung
```

(`rackview-sicherung` means "RackView backup".)

Restoring: stop the container, delete `/config/db`, put the dump you want at
`/config/restore.sql.gz`, and start the container. The empty data set is created anew
and the dump is loaded.

---

## 6. Troubleshooting

```bash
docker logs -f RackView                  # log
docker exec -it RackView bash            # console in the container
docker exec -it RackView php artisan rackview:user mail@example.de --admin
```

The last command creates an account or resets a password – useful when
self-registration is turned off. `--disable-2fa` turns off two-factor sign-in for an
account.

**The container does not start.** The log gives the reason as a line with
`[rackview] FEHLER:` ("ERROR"). Common causes: the data path is not writable, or an
external database that was entered is not reachable.

**The container does not start: `port is already allocated`.** Someone else owns the
port – usually a second container, sometimes a `docker-proxy` left behind after a hard
stop. To find out who is sitting on it:

```bash
docker ps -a --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}' | grep 8080
netstat -tlnp | grep ':8080'
```

Then either stop the other container or move RackView to a free port in the edit
window. If `netstat` shows a process without a matching container, it is the orphaned
`docker-proxy` – end its PID.

**The interface loads but shows no data.** Then PHP is running but the database is
not – look for lines from PostgreSQL in the log.

**Database on the array.** If the data path does not go through the cache, PostgreSQL
becomes noticeably slow. The `appdata` share should be set to *Cache: prefer* or
*only*.

---

## 7. Signing in through Authentik (OIDC)

Optional. Once it is set up, the sign-in page shows a button below the fields. Its
label comes from `OIDC_LABEL`: the English template sets "Sign in with Authentik", the
German template "Mit Authentik anmelden". Password sign-in stays available next to it –
if the provider goes down, you can still get in.

**In Authentik:** *Applications → Providers → Create → OAuth2/OpenID Provider*, client
type **Confidential**. As the redirect URI, enter exactly the address under which
RackView is opened:

```
https://<address-of-rackview>/api/auth/oidc/callback
```

Then *Applications → Create* and assign the provider. Copy the client ID and secret;
the issuer is shown on the provider and ends in `/application/o/<slug>/`.

**In Unraid:** the five fields are in the template, but under **Advanced View** – the
switch is at the top right of the edit window. There, set `OIDC_ENABLED` to `true` and
enter the issuer, client ID and secret.

> **A container that already exists does not know new fields.** Unraid copies the
> template once when the container is created; later changes to it no longer reach
> the container. Two ways:
>
> * **By hand** (no risk): at the bottom of the edit window, *Add another Path, Port,
>   Variable, Label or Device* → Config Type **Variable**, Key for example
>   `OIDC_ENABLED`, Value `true`. Once for each of the variables.
> * **Replace the template** (faster): download the template again with the `wget`
>   command from [section 1](#1-installing). Careful – it contains the defaults for
>   port and data path, not your own values; afterwards **check every field** in the
>   edit window before you press *Apply*.

**About the address:** RackView derives the return address from the address under
which it is opened. If you sometimes reach it by IP and sometimes by a name, both
variants must be entered in Authentik – otherwise the provider rejects the way back.

**Accounts:** if you sign in through Authentik and do not have an account yet, you get
one with its own empty workspace. If an account with the same email already exists,
the two are linked – but only if Authentik reports the address as verified. RackView's
two-factor prompt is skipped on this route; the second step is then done by Authentik.

If something goes wrong, the reason is in the container's log as a line with
`OIDC-Anmeldung fehlgeschlagen` ("OIDC sign-in failed").

---

## 8. Building it yourself

Only needed if you want to change something in the source code. On the server:

```bash
git clone https://github.com/alexanderschubert/rackview.git
cd rackview
NUR_BAUEN=1 bash docker/app/bauen.sh
```

(`NUR_BAUEN` means "build only", `bauen.sh` is the build script.)

The image then has the same name as the published one, so Unraid uses it without any
further change. But: **Check for Updates** will then report an update and would
replace it with the published one. If you work with your own build for good, give the
image its own name and enter it in the *Repository* field:

```bash
REGISTRY=lokal PAKET=rackview NUR_BAUEN=1 bash docker/app/bauen.sh
# -> lokal/rackview:latest
```

More on this in [DEVELOPMENT.md](../DEVELOPMENT.md).

**Space in Docker storage.** The image is about one gigabyte, and the build cache comes
on top. Before the first build, take a look at `docker system df`; clean up with
`docker builder prune`.

---

## Appendix: all settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `TZ` | `Europe/Berlin` | Time zone for logs and backups |
| `RACKVIEW_REGISTRATION` | `true` | Self-registration on the sign-in page |
| `APP_URL` | – | only needed behind a reverse proxy |
| `APP_KEY` | – | leave empty; it is generated and stored in `/config/app.key` |
| `AUTO_MIGRATE` | `true` | Adjust the database automatically after an update |
| `BACKUP_SCHEDULE` | `0 3 * * *` | Cron expression; empty turns backups off |
| `RETENTION_DAYS` | `14` | How long backups are kept, in days |
| `DB_HOST` | – | empty = built-in database; set = external database |
| `DB_PORT` | `5432` | Database port |
| `DB_DATABASE` | `rackview` | Database name |
| `DB_USERNAME` | `rackview` | Database user |
| `DB_PASSWORD` | – | only needed with an external database |
| `OIDC_ENABLED` | `false` | Enable sign-in through Authentik |
| `OIDC_ISSUER` | – | Address of the provider, ends in `/application/o/<slug>/` |
| `OIDC_CLIENT_ID` | – | Client ID of the application at the provider |
| `OIDC_CLIENT_SECRET` | – | Client secret of the application |
| `OIDC_LABEL` | `Sign in with Authentik` (English template), `Mit Authentik anmelden` (German template) | Label of the button |
