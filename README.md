# homelab

Infrastructure as code for my home server. Ansible configures the machines; Portainer runs the stacks.

| Layer | Tool | Where |
|---|---|---|
| Machine config (packages, users, SSH, firewall, Docker, tunnels) | Ansible | this repo |
| App stacks (Jellyfin, Paperless, Portainer…) | Portainer | Portainer |
| Personal projects | Git repos → Portainer Git stacks | their own repos |

## Layout

```
inventory/hosts.yml           machines + the groups (jobs) they belong to
inventory/group_vars/all.yml  shared settings (LAN subnet, admin user, SSH key)
inventory/host_vars/<host>    per-machine facts, mainly its firewall rules
roles/                        the logic (generic, no hostnames or ports inside)
playbooks/bootstrap.yml       run once per new machine
playbooks/site.yml            everything, safe to run any time
docs/                         changelogs and keypoints: what changed, and why (docs/README.md)
```

Rule of thumb: **changing the infrastructure = editing `inventory/`**. Roles only change when the *way* something is done changes.

## First run

```bash
# 1. On the PC (control node)
sudo pacman -S ansible sshpass
ansible-galaxy collection install -r requirements.yml

# 2. Fill the TODOs in inventory/ (server IP, LAN subnet, current firewall rules)
sudo ufw status verbose        # on the server, copy every rule into host_vars/server.yml

# 3. Create the `ansible` user (once), as your current login user
ansible-playbook playbooks/bootstrap.yml -u <your-current-user> -K
ssh -i ~/.ssh/homelab_ansible ansible@<server-ip>   # must work without a password

# 4. Preview, then apply
ansible-playbook playbooks/site.yml --check --diff
ansible-playbook playbooks/site.yml
```

Then set `base_ssh_harden: true` in `group_vars/all.yml` and apply again. That turns off password and root login.

## Daily use

```bash
ansible-playbook playbooks/site.yml --check --diff     # what would change?
ansible-playbook playbooks/site.yml --tags firewall    # apply one part
```

Open a port = add a line to `host_vars/<host>.yml`, apply, commit.

## Firewall

- **Additive mode:** rules in Git are added; live rules not in Git are **reported** at the end of the run, never deleted.
- **Retiring a rule:** move it to `firewall_rules_removed`, written exactly as the live rule. It's deleted on the next run.
- Each rule needs a unique `comment`. That comment is how drift is detected.
- The role refuses to run if no rule keeps the SSH port open.

### Docker and the firewall

| | How container ports are filtered |
|---|---|
| **IPv4** | Docker skips ufw. The **Docker guard** (`firewall_docker_guard`) adds rules to the `DOCKER-USER` chain (in `/etc/ufw/after.rules`) that drop traffic arriving on the uplink from outside `lan_cidr`. Containers meant for the internet go in `firewall_docker_public_ports` (the host-side published port). |
| **IPv6** | `daemon.json` has `ip6tables: false`, so IPv6 reaches containers through `docker-proxy` and **ufw applies normally**. Docker rules are written `from: lan` (IPv4-only), so IPv6 to containers is denied. |

Blocked attempts are logged: `journalctl -k | grep DOCKER-USER`.

## Secrets

```bash
mkdir -p ~/.config/ansible && openssl rand -base64 32 > ~/.config/ansible/vault_pass && chmod 600 ~/.config/ansible/vault_pass
ansible-vault create inventory/group_vars/vault.yml       # then uncomment vault_password_file in ansible.cfg
```

Back up `vault_pass` somewhere safe (a password manager). Without it the vault can't be decrypted.

## Tailscale

1. Create an auth key at login.tailscale.com → Settings → Keys.
2. `ansible-vault edit inventory/group_vars/vault.yml` → `tailscale_authkey: tskey-auth-...`
3. Add the host under `tailnet:` in `inventory/hosts.yml`, then `--tags tailscale`.

## Roles

| Role | Does | Leaves alone |
|---|---|---|
| base | packages, auto security updates, optional SSH hardening, timezone, `qemu-guest-agent` on VMs | — |
| data_disks | formats (ext4, only if completely empty) and mounts the extra disks in `data_disks`, by their `/dev/disk/by-id` name; an unmounted mount point is locked (immutable) so nothing lands on the system disk | a disk holding anything it didn't make (refuses) |
| firewall | ufw rules from Git, default deny inbound, drift report | extra live rules (reported only) |
| docker | installs Docker Engine **only if missing**; restarts it for `daemon.json` only right after a fresh install | an existing install, daemon config |
| deploy_user | users that apps are deployed as: docker group, own folders, a key usable only from this machine, no sudo | the apps themselves |
| monitoring | what `stacks/monitoring` needs first: its Docker networks (`monitoring_networks`), the dashboards folder (`/srv/monitoring/dashboards`, one subfolder per project and its owner), and the homelab's own dashboards (`stacks/monitoring/dashboards`, copied into `homelab/`) | the stack itself (Portainer) |
| cloudflared | keeps the service enabled and running | its config and token |
| tailscale | installs and joins the tailnet | — |
| snapshot | hourly snapshot of what runs here → `full.json` (private) + `public.json` (CV map) | everything not in the catalog |

## Stacks

`stacks/` holds the compose file of every stack that runs 24/7, so moving to a new machine needs nothing but this repo (plus each stack's `.env`).

| Stack | UI | Notes |
|---|---|---|
| `semaphore` | `http://<server>:3000` | Runs these playbooks from Git. Needs `.env`; `SEMAPHORE_ACCESS_KEY_ENCRYPTION` must never change (it decrypts the Key Store). `SEMAPHORE_METRICS_PASSWORD` is also in monitoring's `.env`. **A change to its compose file restarts it, which kills a running task.** |
| `monitoring` | `http://<server>:3030` (Grafana) | Prometheus + Grafana, for Dashbot and the rest of the homelab. Needs `.env`. **A new network: apply `--tags monitoring` from the PC before pushing** (a push redeploys the stack, which fails if a network it joins is missing). Prometheus keeps 90 days or 8 GB, not published (query it in Grafana → Explore). A stack Prometheus should read joins the external network `monitoring`; a stack that runs twice (Dashbot's production and staging) gets a network of its own each (`<project>-metrics`), since a shared one would let a service name like `backend` answer for either. Add a network in `host_vars` (`monitoring_networks`) and in the compose file. Dashboards are files in `/srv/monitoring/dashboards/<project>/`, read-only in Grafana. **Homelab: machine** (node-exporter: CPU, memory, disks, network, temperatures) and **Homelab: containers** (cAdvisor: every container from the outside, Home Assistant and the rest included; nothing reads their data). **Homelab: services** is the one to open first: a row per app in daily use (Immich, Jellyfin, Paperless, Home Assistant, Semaphore) with health, uptime, response time, CPU, memory, and the media disks; below it Semaphore's tasks, Immich's jobs and Home Assistant's power sensors (the only numbers read from inside other people's apps). An app's own exporters (database, Redis) come with the app's stack, not here. Changed a file in `stacks/monitoring/dashboards`? Apply `--tags monitoring`: Portainer doesn't copy them. **Logs:** Alloy ships the logs of our own stacks only (`LOGS_PROJECTS`, default `dashbot|dashbot-staging|monitoring`) to Loki, kept 42 days, searched in Grafana → Explore → Loki; others' stacks are never read. Alloy blanks anything shaped like a Discord id or an IP address before sending. **Alerts:** Grafana sends them to two Discord channels (`DISCORD_WEBHOOK_HOMELAB`, `DISCORD_WEBHOOK_DASHBOT` in `.env`): the live Dashbot site's errors and parts, the public sites (blackbox, every minute: `dash`, `cv`, `ha` through Cloudflare; `jf`, `img`, `pl-ngx` through nginx on the server, since they're served over IPv6 only), certificates, a nearly full disk, a media disk missing or read-only, a failed Semaphore task, containers restarting or unhealthy, and monitoring itself. Rules live in the compose file (`grafana_alerting`); test a channel in Grafana → Alerting → Contact points → Test. The alerts' name and picture are each webhook's own, set in Discord; their links use `GRAFANA_ROOT_URL` (the address you open Grafana at). **Changed a config's text? Raise that service's `config.version` label** in the same commit: a change to the text alone doesn't recreate its container (seen 08/12/2026: Grafana kept its old data sources), a changed label does, at Portainer's next redeploy. Forgot it? Remove that container in Portainer, then Pull and redeploy; its data is in its volume. Dashbot's bots' supervisor is read too (`dashbot-python`, its plan's Phase 10). |
| `jellyfin` | `http://<server>:8096` | Movies & TV. Config in `~/docker_apps/jellyfin`. |
| `navidrome` | `http://<server>:4533` | Music. Data in `~/docker_apps/navidrome/data`. |
| `homeassistant` | `http://<server>:8123` | Host network, privileged. Config in `~/docker_apps/HomeAssistant/config`. Not in this repo, so add it by hand on a rebuild: the `prometheus:` block in its `configuration.yaml` that lets Grafana graph the metered plugs (only those sensors leave it): `prometheus: { filter: { include_entity_globs: [sensor.monitor_*_power, sensor.monitor_*_summation_delivered] } }`. |
| `pihole` | `http://<server>:8080/admin` | LAN DNS. Needs `.env`. Data in `~/docker_apps/pi-hole/etc-pihole`. Portainer stack name: `pi-hole`. |
| `immich` | `http://<server>:2283` | Photos. Needs `.env`. Photos in `/media/ToshibaOneTera/immich`, DB in `~/docker_apps/immich-app/postgres`. Bump both `v3.x.y` tags together, after reading the release notes. |
| `paperless` | `http://<server>:8010` | Documents. Needs `.env`. **Data in named volumes `paperless_*`** (pinned names). |
| `seafile` | `http://<server>:580` | Files. Needs `.env`. Data in `~/docker_apps/seafile`. Merged from the official `seafile-server.yml` + `seadoc.yml`. |

Deploy: Portainer → Stacks → Add stack → **Repository** → this repo, `refs/heads/main`, compose path `stacks/<name>/compose.yml`, GitOps polling on. A push to `main` redeploys the stack (and kills anything it's running, e.g. a Semaphore task).

**Exception: `portainer`** can't deploy itself, so it's started by hand (see the header of [`stacks/portainer/compose.yml`](stacks/portainer/compose.yml)):

```bash
ssh <server> 'docker compose -p portainer -f - up -d' < stacks/portainer/compose.yml
```

All of Portainer's state is in `~/docker_apps/portainer/portainer_data`. Never pin it to an older version than the one running: its database only migrates forward.

Rules for files in `stacks/`:
- **No passwords in compose files.** Write `${VAR:?}`; the values live in a gitignored `stacks/<name>/.env`, loaded in Portainer (*Load variables from .env file*). A committed `.env.example` lists the names.
- **Absolute host paths only.** Portainer resolves `./x` inside its own clone, not `~/docker_apps/<app>`.
- **Pin image versions.** Updating = changing the tag in a commit.
- **Pin named volumes that already hold data** (`name: <old_project>_<volume>`), so the Portainer stack name can't point a stack at a fresh, empty volume.

### Semaphore setup (once, in the UI)
1. **Key Store:** add `github-deploy` (SSH key, paste `~/.ssh/semaphore_github`) and `homelab-ansible` (SSH key, paste `~/.ssh/homelab_ansible`, user `ansible`).
2. **Repository:** `git@github.com:m7md-3w/homelab.git`, branch `main`, key `github-deploy`.
3. **Inventory:** type *File*, path `inventory/hosts.yml`, SSH key `homelab-ansible`.
4. **Variable Group:** `empty`, with `{}`.
5. **Task Templates:** `Drift check` → `playbooks/site.yml` with CLI args `--check` and `--diff` as two separate items (not a JSON list), schedule nightly. Variable group environment: `{"ANSIBLE_HOST_KEY_CHECKING": "False"}`. `Apply` → `playbooks/site.yml`.

## Homelab snapshot (CV map data)

Every hour a systemd timer runs `homelab-snapshot` and writes to `/var/lib/homelab-snapshot/`:

| File | Who | Contains |
|---|---|---|
| `full.json` | root only | containers, listening ports, interfaces, disk/RAM, per-check detail, `unlisted_containers` |
| `public.json` | safe to publish | only catalog nodes: label, tech, category, description, links, status (`up`/`degraded`/`down`/`unknown`), `since` |

- **Opt-in:** edit `snapshot_catalog` in `host_vars/<host>.yml` (field guide is there), then `--tags snapshot`. A typo fails the run before it reaches the server.
- **What's missing from the map?** `sudo jq .unlisted_containers /var/lib/homelab-snapshot/full.json`
- **Run now:** `sudo systemctl start homelab-snapshot` · **Logs:** `journalctl -u homelab-snapshot`
- **Published:** nginx serves only `public.json` on `127.0.0.1:8099` (`snapshot_http_port`); the `home` Cloudflare tunnel exposes it as `https://status.3node.net/public.json` for the CV map.

## Disk hygiene
- Journal capped at 200 MB / 2 weeks (`base` role).
- Docker logs capped at 10 MB × 3 per container (`docker_daemon_config`). Takes effect after Docker restarts and only for containers created afterwards. Recreate a stack to apply it.

## Moving to a new machine
1. Install Ubuntu Server, then add it to `inventory/hosts.yml` (or change `ansible_host`) and rename/copy `host_vars`.
2. `bootstrap.yml`, then `site.yml`: users, SSH, firewall, Docker, cloudflared service.
3. Copy the data: `~/docker_apps/` (every app folder), the `/media/...` drives, and the named volumes `paperless_*` and `semaphore_semaphore_*` (e.g. `docker run --rm -v <vol>:/v alpine tar -C /v -c . > <vol>.tar`).
4. Start Portainer by hand: `ssh <server> 'docker compose -p portainer -f - up -d' < stacks/portainer/compose.yml`.
   - With the old `portainer_data` copied over, every stack, environment and env var comes back as it was.
   - Starting fresh instead: add each stack from `stacks/` (Repository, its `.env`), using the names in the Stacks table so volume names match.
