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
- Each rule needs a unique `comment`. That comment is how drift is detected.
- The role refuses to run if no rule keeps the SSH port open.
- **Docker bypasses ufw.** A container published as `-p 8080:80` is reachable even with no ufw rule. Bind web apps to `127.0.0.1:8080:80` (cloudflared reaches them locally), and only publish game ports on `0.0.0.0`.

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
| base | packages, auto security updates, optional SSH hardening, timezone | — |
| firewall | ufw rules from Git, default deny inbound, drift report | extra live rules (reported only) |
| docker | installs Docker Engine **only if missing** | an existing install, daemon config |
| cloudflared | keeps the service enabled and running | its config and token |
| tailscale | installs and joins the tailnet | — |
