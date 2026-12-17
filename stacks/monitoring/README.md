# Monitoring

Prometheus (metrics), Loki (logs) and Grafana (dashboards and alerts) for the server, every container on it, and my own
app, Dashbot. Grafana is at `http://<server>:3030`, on the LAN. Prometheus and Loki aren't published: query them in
Grafana → Explore.

## Deploy

1. Apply Ansible first, from the PC: `ansible-playbook playbooks/site.yml --tags monitoring`. It makes the Docker
   networks and the dashboards folder.
2. Deploy it [like any other stack](../../docs/stacks.md#deploying-one), with its `.env` (see `.env.example`).

## Metrics

- Kept 90 days or 8 GB, whichever comes first.
- **node-exporter** reads the machine, **cAdvisor** reads every container from the outside, **blackbox** loads the
  websites every minute.
- Other people's apps are watched from the outside only, with three exceptions: Semaphore's tasks, Immich's jobs and
  Home Assistant's power sensors ([why](../../docs/keypoints/16-dec-2026.keypoints.md)).
- An app's own exporters (database, Redis) come with that app's stack, not here.

### Adding a stack for Prometheus to read

Join it to the external network `monitoring`. A stack that runs twice (Dashbot's production and staging) gets a network
of its own each, `<project>-metrics`: on a shared one, a service name like `backend` could answer for either.

A new network goes in `monitoring_networks` (`host_vars`) and in the compose file. **Apply `--tags monitoring` before
pushing:** a push redeploys the stack, which fails if a network it joins is missing.

## Dashboards

| Dashboard | Shows |
|---|---|
| **Homelab: services** (open this first) | each app in daily use: health, uptime, response time, CPU, memory; the media disks; Semaphore tasks, Immich jobs, power |
| **Homelab: machine** | CPU, memory, disks, network, temperatures |
| **Homelab: containers** | every container, from the outside |

They're files in `/srv/monitoring/dashboards/<project>/`, read-only in Grafana. After changing one in `dashboards/`,
apply `--tags monitoring`: Portainer doesn't copy them.

## Logs

Alloy ships the logs of my own stacks only (`LOGS_PROJECTS`, by default `dashbot|dashbot-staging|monitoring`). Loki
keeps them 42 days. Before sending a line, Alloy blanks anything shaped like a Discord ID or an IP address.

## Alerts

Grafana sends them to two Discord channels: `DISCORD_WEBHOOK_DASHBOT` for Dashbot, `DISCORD_WEBHOOK_HOMELAB` for the
rest. They cover:

- Dashbot's errors and parts
- the public sites and their certificates
- a nearly full disk, and a media disk that's missing or read-only
- containers restarting or unhealthy
- failed Semaphore tasks
- monitoring itself

The `dash`, `cv` and `ha` sites are checked through Cloudflare. `jf`, `img` and `pl-ngx` are checked through nginx on
the server, since they're served over IPv6 only.

The rules are in the compose file (`grafana_alerting`). To test a channel: Grafana → Alerting → Contact points → Test.
The sender's name and picture are set on each webhook, in Discord. Links in alerts use `GRAFANA_ROOT_URL`, the address
you open Grafana at.

## Changing a config

The configs are written inside the compose file. **Raise that service's `config.version` label in the same commit:** a
change to the text alone doesn't recreate its container, a changed label does. Forgot? Remove the container in
Portainer, then pull and redeploy. Its data is in its volume.
