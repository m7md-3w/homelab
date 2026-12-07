# Details

Date : 2026-12-08 00:31:32

Directory /home/moham/Documents/Coding/homelab

Total : 45 files,  3633 codes, 333 comments, 319 blanks, all 4285 lines

[Summary](results.md) / Details / [Diff Summary](diff.md) / [Diff Details](diff-details.md)

## Files
| filename | language | code | comment | blank | total |
| :--- | :--- | ---: | ---: | ---: | ---: |
| [README.md](/README.md) | Markdown | 121 | 0 | 42 | 163 |
| [ansible.cfg](/ansible.cfg) | Properties | 16 | 2 | 3 | 21 |
| [inventory/group\_vars/all.yml](/inventory/group_vars/all.yml) | YAML | 5 | 9 | 6 | 20 |
| [inventory/host\_vars/optiplex.yml](/inventory/host_vars/optiplex.yml) | YAML | 239 | 70 | 21 | 330 |
| [inventory/hosts.yml](/inventory/hosts.yml) | YAML | 14 | 2 | 4 | 20 |
| [playbooks/bootstrap.yml](/playbooks/bootstrap.yml) | YAML | 23 | 6 | 3 | 32 |
| [playbooks/site.yml](/playbooks/site.yml) | YAML | 32 | 5 | 8 | 45 |
| [requirements.yml](/requirements.yml) | YAML | 5 | 0 | 1 | 6 |
| [roles/base/defaults/main.yml](/roles/base/defaults/main.yml) | YAML | 11 | 2 | 4 | 17 |
| [roles/base/handlers/main.yml](/roles/base/handlers/main.yml) | YAML | 8 | 0 | 2 | 10 |
| [roles/base/tasks/main.yml](/roles/base/tasks/main.yml) | YAML | 40 | 3 | 6 | 49 |
| [roles/base/templates/sshd-hardening.conf.j2](/roles/base/templates/sshd-hardening.conf.j2) | Jinja | 6 | 0 | 1 | 7 |
| [roles/cloudflared/tasks/main.yml](/roles/cloudflared/tasks/main.yml) | YAML | 10 | 3 | 3 | 16 |
| [roles/deploy\_user/defaults/main.yml](/roles/deploy_user/defaults/main.yml) | YAML | 1 | 6 | 1 | 8 |
| [roles/deploy\_user/tasks/main.yml](/roles/deploy_user/tasks/main.yml) | YAML | 28 | 4 | 4 | 36 |
| [roles/docker/defaults/main.yml](/roles/docker/defaults/main.yml) | YAML | 8 | 6 | 2 | 16 |
| [roles/docker/tasks/main.yml](/roles/docker/tasks/main.yml) | YAML | 62 | 2 | 10 | 74 |
| [roles/firewall/defaults/main.yml](/roles/firewall/defaults/main.yml) | YAML | 9 | 7 | 5 | 21 |
| [roles/firewall/handlers/main.yml](/roles/firewall/handlers/main.yml) | YAML | 3 | 0 | 1 | 4 |
| [roles/firewall/tasks/main.yml](/roles/firewall/tasks/main.yml) | YAML | 74 | 7 | 13 | 94 |
| [roles/firewall/templates/docker-user.rules.j2](/roles/firewall/templates/docker-user.rules.j2) | Jinja | 11 | 0 | 1 | 12 |
| [roles/monitoring/defaults/main.yml](/roles/monitoring/defaults/main.yml) | YAML | 3 | 9 | 4 | 16 |
| [roles/monitoring/tasks/main.yml](/roles/monitoring/tasks/main.yml) | YAML | 38 | 8 | 6 | 52 |
| [roles/snapshot/defaults/main.yml](/roles/snapshot/defaults/main.yml) | YAML | 4 | 6 | 3 | 13 |
| [roles/snapshot/files/homelab-snapshot.py](/roles/snapshot/files/homelab-snapshot.py) | Python | 326 | 27 | 67 | 420 |
| [roles/snapshot/handlers/main.yml](/roles/snapshot/handlers/main.yml) | YAML | 8 | 2 | 2 | 12 |
| [roles/snapshot/tasks/main.yml](/roles/snapshot/tasks/main.yml) | YAML | 51 | 3 | 8 | 62 |
| [roles/snapshot/templates/homelab-snapshot.service.j2](/roles/snapshot/templates/homelab-snapshot.service.j2) | Jinja | 17 | 0 | 2 | 19 |
| [roles/snapshot/templates/homelab-snapshot.timer.j2](/roles/snapshot/templates/homelab-snapshot.timer.j2) | Jinja | 10 | 0 | 3 | 13 |
| [roles/snapshot/templates/nginx-snapshot.conf.j2](/roles/snapshot/templates/nginx-snapshot.conf.j2) | Jinja | 17 | 0 | 2 | 19 |
| [roles/tailscale/defaults/main.yml](/roles/tailscale/defaults/main.yml) | YAML | 2 | 2 | 1 | 5 |
| [roles/tailscale/tasks/main.yml](/roles/tailscale/tasks/main.yml) | YAML | 39 | 0 | 6 | 45 |
| [stacks/coroot/compose.yml](/stacks/coroot/compose.yml) | YAML | 148 | 9 | 9 | 166 |
| [stacks/homeassistant/compose.yml](/stacks/homeassistant/compose.yml) | YAML | 18 | 5 | 2 | 25 |
| [stacks/immich/compose.yml](/stacks/immich/compose.yml) | YAML | 50 | 9 | 6 | 65 |
| [stacks/jellyfin/compose.yml](/stacks/jellyfin/compose.yml) | YAML | 28 | 4 | 2 | 34 |
| [stacks/monitoring/compose.yml](/stacks/monitoring/compose.yml) | YAML | 331 | 61 | 30 | 422 |
| [stacks/monitoring/dashboards/containers.json](/stacks/monitoring/dashboards/containers.json) | JSON | 619 | 0 | 1 | 620 |
| [stacks/monitoring/dashboards/machine.json](/stacks/monitoring/dashboards/machine.json) | JSON | 916 | 0 | 1 | 917 |
| [stacks/navidrome/compose.yml](/stacks/navidrome/compose.yml) | YAML | 16 | 4 | 2 | 22 |
| [stacks/paperless/compose.yml](/stacks/paperless/compose.yml) | YAML | 86 | 10 | 7 | 103 |
| [stacks/pihole/compose.yml](/stacks/pihole/compose.yml) | YAML | 17 | 5 | 2 | 24 |
| [stacks/portainer/compose.yml](/stacks/portainer/compose.yml) | YAML | 13 | 15 | 3 | 31 |
| [stacks/seafile/compose.yml](/stacks/seafile/compose.yml) | YAML | 119 | 13 | 6 | 138 |
| [stacks/semaphore/compose.yml](/stacks/semaphore/compose.yml) | YAML | 31 | 7 | 3 | 41 |

[Summary](results.md) / Details / [Diff Summary](diff.md) / [Diff Details](diff-details.md)