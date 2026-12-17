# Setup

From a fresh Ubuntu Server to a running homelab. Commands run on the PC (the control node) unless they say otherwise.

## Make it yours

This repo describes one real server. Before running it on yours, change:

| What | Where |
|---|---|
| Server address and name | `inventory/hosts.yml`. Rename `host_vars/optiplex.yml` to match the name. |
| LAN subnet | `lan_cidr` in `inventory/group_vars/all.yml` |
| Firewall rules, and old rules to delete | `firewall_rules` and `firewall_rules_removed` in `host_vars/<host>.yml` |
| **Deploy users: the public key there is mine** | `deploy_users` in `host_vars/<host>.yml`. Use your own key, or set it to `[]`. |
| Status map | `snapshot_catalog` in `host_vars/<host>.yml` |
| Monitoring networks and dashboard folders | `monitoring_*` in `host_vars/<host>.yml`. The `dashbot` ones are for an app of mine; the monitoring compose file lists the same networks. |
| Data paths and domains in the stacks | `grep -rnE '/home/m7md\|/media/\|3node.net' stacks/` |

## First run

1. Install the tools:

   ```bash
   sudo pacman -S ansible sshpass      # or your distro's equivalent
   ansible-galaxy collection install -r requirements.yml
   ```

2. Create the key Ansible connects with:

   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/homelab_ansible
   ```

3. If the server already has firewall rules, list them **on the server** and copy each one into
   `host_vars/<host>.yml`:

   ```bash
   sudo ufw status verbose
   ```

4. Set `base_ssh_harden: false` in `group_vars/all.yml` until key login is proven to work.

5. Create the `ansible` user (once per machine), connecting as your current login user. Then check that it gets in
   without a password:

   ```bash
   ansible-playbook playbooks/bootstrap.yml -u <your-current-user> -K
   ssh -i ~/.ssh/homelab_ansible ansible@<server-ip>
   ```

6. Preview, then apply:

   ```bash
   ansible-playbook playbooks/site.yml --check --diff
   ansible-playbook playbooks/site.yml
   ```

7. Set `base_ssh_harden: true` and apply again. That turns off password and root login.

Next: start Portainer and add the [stacks](stacks.md).

## Secrets

Each stack's secrets live in its own gitignored `.env` (see [Stacks](stacks.md#rules-for-compose-files)). Ansible's
secrets go in an encrypted vault file. Only Tailscale needs one today.

```bash
mkdir -p ~/.config/ansible
openssl rand -base64 32 > ~/.config/ansible/vault_pass
chmod 600 ~/.config/ansible/vault_pass
```

Then uncomment `vault_password_file` in `ansible.cfg`. Back up `vault_pass` in a password manager: without it the vault
can't be decrypted.

## Tailscale

1. Create an auth key at login.tailscale.com → Settings → Keys.
2. Run `ansible-vault create inventory/group_vars/tailnet.yml` and add `tailscale_authkey: tskey-auth-...`. The file is
   named after the group: Ansible ignores a `group_vars` file that matches no group.
3. Add the host under `tailnet:` in `inventory/hosts.yml`, then apply with `--tags tailscale`.

## Semaphore

Once, in its UI:

1. **Key Store:** add `github-deploy` (SSH key, paste `~/.ssh/semaphore_github`) and `homelab-ansible` (SSH key, paste
   `~/.ssh/homelab_ansible`, user `ansible`).
2. **Repository:** `git@github.com:<you>/homelab.git`, branch `main`, key `github-deploy`.
3. **Inventory:** type *File*, path `inventory/hosts.yml`, SSH key `homelab-ansible`.
4. **Variable Group:** named `empty`, with the environment `{"ANSIBLE_HOST_KEY_CHECKING": "False"}`.
5. **Task Templates**, both running `playbooks/site.yml`:
   - `Drift check`: CLI args `--check` and `--diff`, as two separate items (not a JSON list), scheduled nightly.
   - `Apply`: no arguments.

## Moving to a new machine

1. Install Ubuntu Server, then add it to `inventory/hosts.yml` (or change `ansible_host`) and rename or copy its
   `host_vars` file.
2. Run `bootstrap.yml`, then `site.yml`: users, SSH, firewall, Docker, the cloudflared service.
3. Copy the data: `~/docker_apps/` (every app's folder), the `/media/...` drives, and the named volumes `paperless_*`
   and `semaphore_semaphore_*`. For a volume:

   ```bash
   docker run --rm -v <vol>:/v alpine tar -C /v -c . > <vol>.tar
   ```

4. [Start Portainer](stacks.md#portainer). With the old `portainer_data` copied over, every stack, environment and env
   var comes back as it was. Starting fresh instead, add each stack from `stacks/` with its `.env`, under the name of
   its folder, so the volume names match.
