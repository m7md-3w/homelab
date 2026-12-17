# homelab

My home server as code: one Ubuntu machine, running the apps my household uses every day. Ansible sets up the machine,
Portainer deploys the apps from this repo, and a nightly check reports anything that no longer matches Git.

```mermaid
flowchart LR
    pc[PC] -- ansible-playbook --> server
    git[This repo] -- Git stacks --> portainer
    git -- nightly drift check --> semaphore
    subgraph server[optiplex: Ubuntu Server]
        semaphore[Semaphore] -- Ansible --> machine[Packages, SSH, firewall, Docker]
        portainer[Portainer] --> stacks[App stacks]
    end
```

## Highlights

- **The firewall lives in Git.** Live rules that aren't in the repo are reported, never silently deleted. A guard closes
  the gap where Docker's published ports skip `ufw`. [How it works](docs/operations.md#firewall)
- **Disks are never formatted over data.** The role refuses any disk that isn't completely empty, and a missing disk
  can't quietly fill the system disk. [Why](docs/keypoints/10-dec-2026.keypoints.md)
- **Monitoring that names the problem.** Prometheus, Grafana and Loki, with a few readable alerts sent to Discord. IDs
  and IP addresses are blanked from logs before they're stored. [Details](stacks/monitoring/README.md)
- **A public status map.** An hourly snapshot publishes only the services I list, for the map on my CV site.
  [Details](docs/operations.md#homelab-snapshot)
- **Decisions are written down,** with the reason and the proof: [keypoints](docs/keypoints/).

## What it runs

| Stack | For |
|---|---|
| [`immich`](stacks/immich/compose.yml) | Photo and video backup |
| [`jellyfin`](stacks/jellyfin/compose.yml) | Movies and TV |
| [`paperless`](stacks/paperless/compose.yml) | Document archive |
| [`homeassistant`](stacks/homeassistant/compose.yml) | Smart home ([setup note](docs/stacks.md#homeassistant)) |
| [`monitoring`](stacks/monitoring/README.md) | Metrics, logs, dashboards, alerts |
| [`semaphore`](stacks/semaphore/compose.yml) | Runs these playbooks, with a web UI |
| [`portainer`](stacks/portainer/compose.yml) | Deploys all the others |

`stacks/` also has compose files for Navidrome, Pi-hole and Seafile, which I no longer run.

## Layout

```
inventory/    machines, the jobs they do, and their settings (firewall rules, disks…)
roles/        how each job is done; no hostnames or ports inside
playbooks/    bootstrap.yml (once per machine) and site.yml (everything, safe to run any time)
stacks/       one folder per app: compose.yml and .env.example
docs/         guides, changelogs and decisions
```

Changing the infrastructure means editing `inventory/`. Roles change only when the way something is done changes.

## Using it

The inventory, paths and domains here are mine, so fork it and change them first:
[what to change](docs/setup.md#make-it-yours). Then preview, and apply:

```bash
ansible-playbook playbooks/site.yml --check --diff
ansible-playbook playbooks/site.yml
```

## Docs

- [Setup](docs/setup.md): first run, secrets, Tailscale, Semaphore, moving to a new machine
- [Operations](docs/operations.md): daily use, firewall, roles, status snapshot
- [Stacks](docs/stacks.md): deploying apps, and notes on each one
- [Changelogs](docs/changelogs/) and [keypoints](docs/keypoints/): what changed, and why

## License

[MIT](LICENSE). The apps themselves, and the parts of compose files adapted from their official ones, keep their own
licenses.
