# docs

Guides: [setup](setup.md), [operations](operations.md), [stacks](stacks.md).

## The record

How the homelab changed and why, kept for showing the work later. Written in the same change as the
work, so the record keeps up with it. Earlier work (before 07/12/2026) is in the Git history only.

| Folder | Holds | One file per |
|---|---|---|
| [`changelogs/`](changelogs/) | What changed on the server, in plain words: what runs, what it does, what was removed | day, `<dd>-<mon>-<yyyy>.changelog.md` |
| [`keypoints/`](keypoints/) | The decisions behind it and their proof: what was chosen, why, what backs it, where it lives | day, `<dd>-<mon>-<yyyy>.keypoints.md` |

Never a secret here: no password, token, webhook or key. Those live in each stack's `.env` and the Ansible vault.
Work done for an app (Dashbot's own numbers, logs and dashboards) is recorded in that app's repo; these files record
the homelab's side and link to the app's plan where they meet.
