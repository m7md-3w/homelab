# Stacks

`stacks/` holds the compose file of every app that runs 24/7 (and a few [retired ones](#not-in-use)), so a new machine needs only this repo, each stack's
`.env`, and the apps' data.

## Deploying one

In Portainer → Stacks → Add stack → **Repository**:

- this repo (or your fork), `refs/heads/main`
- compose path `stacks/<name>/compose.yml`
- env vars from the stack's `.env` (*Load variables from .env file*)
- GitOps polling on

From then on, a push to `main` that changes the compose file redeploys the stack.

### Portainer

Portainer can't deploy itself, so it's started by hand:

```bash
ssh <server> 'docker compose -p portainer -f - up -d' < stacks/portainer/compose.yml
```

All its state is in `~/docker_apps/portainer/portainer_data`. Never pin it to an older version than the one running: its
database only migrates forward.

## Rules for compose files

- **No passwords.** Write `${VAR:?}`. The values live in a gitignored `stacks/<name>/.env`; a committed `.env.example`
  lists the names.
- **Absolute host paths only.** Portainer resolves `./x` inside its own clone, not in the app's folder.
- **Pin image versions.** Updating means changing the tag in a commit.
- **Pin named volumes that already hold data** (`name: <old_project>_<volume>`), so a stack's name can't point it at a
  fresh, empty volume.

## Notes on each stack

| Stack | UI | `.env` | Data |
|---|---|---|---|
| `homeassistant` | `:8123` | — | `~/docker_apps/HomeAssistant/config` |
| `immich` | `:2283` | yes | photos in `/media/ToshibaOneTera/immich`, database in `~/docker_apps/immich-app/postgres` |
| `jellyfin` | `:8096` | — | `~/docker_apps/jellyfin` |
| `monitoring` | `:3030` | yes | named volumes |
| `paperless` | `:8010` | yes | named volumes `paperless_*` |
| `portainer` | `:9443` (HTTPS) | — | `~/docker_apps/portainer/portainer_data` |
| `semaphore` | `:3000` | yes | named volumes `semaphore_semaphore_*` |

### homeassistant

Uses the host's network, privileged. One setting isn't in this repo, so add it by hand on a rebuild: this block in its
`configuration.yaml` lets Grafana graph the metered plugs. Only those sensors leave it.

```yaml
prometheus:
  filter:
    include_entity_globs: [sensor.monitor_*_power, sensor.monitor_*_summation_delivered]
```

### immich

Bump both `v3.x.y` tags together, after reading the release notes.

### monitoring

Has [its own README](../stacks/monitoring/README.md). Run Ansible with `--tags monitoring` before the first deploy.

### semaphore

- `SEMAPHORE_ACCESS_KEY_ENCRYPTION` must never change: it decrypts the Key Store.
- `SEMAPHORE_METRICS_PASSWORD` is also in the monitoring stack's `.env`.
- **A change to its compose file restarts it, which kills a running task.**
- Its settings, made once in the UI: [Setup → Semaphore](setup.md#semaphore).

## Not in use

Their compose files are kept, but nothing here runs them. Their firewall rules and status map entries are gone: to run
one again, move its rules from `firewall_rules_removed` back to `firewall_rules` in `host_vars`, give
each a `comment`, and apply.

| Stack | UI | `.env` | Data | Notes |
|---|---|---|---|---|
| `navidrome` | `:4533` | — | `~/docker_apps/navidrome/data` | Music |
| `pihole` | `:8080/admin` | yes | `~/docker_apps/pi-hole/etc-pihole` | DNS and ad blocking. Its stack is named `pi-hole` in Portainer. |
| `seafile` | `:580` | yes | `~/docker_apps/seafile` | File sync. Merged from the official `seafile-server.yml` and `seadoc.yml`. |
