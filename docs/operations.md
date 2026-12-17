# Operations

Running and changing the server once it's set up.

## Daily use

```bash
ansible-playbook playbooks/site.yml --check --diff     # what would change?
ansible-playbook playbooks/site.yml --tags firewall    # apply one part
```

To open a port, add a line to `host_vars/<host>.yml`, apply, commit.

## Firewall

- **Additive:** rules in Git are added. Live rules not in Git are **reported** at the end of the run, never deleted.
- **Retiring a rule:** move it to `firewall_rules_removed`, written exactly as the live rule. The next run deletes it.
- Each rule needs a unique `comment`. That comment is how drift is detected.
- The role refuses to run if no rule keeps the SSH port open.

### Docker and the firewall

| | How container ports are filtered |
|---|---|
| **IPv4** | Docker skips ufw. The **Docker guard** (`firewall_docker_guard`) adds rules to the `DOCKER-USER` chain (in `/etc/ufw/after.rules`) that drop traffic arriving on the uplink from outside `lan_cidr`. Containers meant for the internet go in `firewall_docker_public_ports` (the host-side published port). |
| **IPv6** | `daemon.json` has `ip6tables: false`, so IPv6 reaches containers through `docker-proxy` and **ufw applies normally**. Docker rules are written `from: lan` (IPv4 only), so IPv6 to containers is denied. |

Blocked attempts are logged: `journalctl -k | grep DOCKER-USER`.

## Roles

| Role | Does | Leaves alone |
|---|---|---|
| base | packages, automatic security updates, optional SSH hardening, timezone, journal size cap, `qemu-guest-agent` on VMs | — |
| data_disks | formats (ext4, only if completely empty) and mounts the disks in `data_disks`, by their `/dev/disk/by-id` name; an unmounted mount point is locked (immutable) so nothing lands on the system disk | a disk holding anything it didn't make (refuses) |
| firewall | ufw rules from Git, default deny inbound, drift report | extra live rules (reported only) |
| docker | installs Docker Engine **only if missing**; restarts it for `daemon.json` only right after a fresh install | an existing install |
| deploy_user | users that apps are deployed as: docker group, own folders, a key usable only from this machine, no sudo | the apps themselves |
| monitoring | what `stacks/monitoring` needs first: its Docker networks, the dashboards folder, and the homelab's own dashboards | the stack itself (Portainer) |
| cloudflared | keeps the service enabled and running | its config and token |
| tailscale | installs it and joins the tailnet | — |
| snapshot | hourly snapshot of what runs here: `full.json` (private) and `public.json` (the status map) | everything not in the catalog |

## Homelab snapshot

Every hour a systemd timer runs `homelab-snapshot` and writes to `/var/lib/homelab-snapshot/`:

| File | Who | Contains |
|---|---|---|
| `full.json` | root only | containers, listening ports, interfaces, disk and RAM, per-check detail, `unlisted_containers` |
| `public.json` | safe to publish | catalog nodes only: label, tech, category, description, links, status (`up`/`degraded`/`down`/`unknown`), `since` |

- **Opt-in:** edit `snapshot_catalog` in `host_vars/<host>.yml` (the field guide is there), then `--tags snapshot`. A
  typo fails the run before it reaches the server.
- **What's missing from the map?** `sudo jq .unlisted_containers /var/lib/homelab-snapshot/full.json`
- **Run now:** `sudo systemctl start homelab-snapshot`. **Logs:** `journalctl -u homelab-snapshot`.
- **Published:** nginx serves only `public.json`, on `127.0.0.1:8099` (`snapshot_http_port`). A Cloudflare tunnel
  exposes it as `https://status.3node.net/public.json`.

## Disk hygiene

- The journal is capped at 200 MB or 2 weeks (`base` role).
- Docker logs are capped at 10 MB × 3 per container (`docker_daemon_config`). This takes effect after Docker restarts,
  and only for containers created afterwards: recreate a stack to apply it.
