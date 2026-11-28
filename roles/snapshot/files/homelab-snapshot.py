#!/usr/bin/env python3
"""homelab-snapshot: record what runs on this server, hourly.

Writes two files to --out:
  full.json    everything collected: containers, ports, interfaces, host stats.
               Private (0600, root only).
  public.json  ONLY the entries listed in the catalog, with their label, description
               and live status. No IPs, ports, domains, container names or check
               details, so it is safe to publish (the CV map reads it).

A service appears publicly only after you add it to the catalog (opt-in).
The catalog lives in Git: inventory/host_vars/<host>.yml -> snapshot_catalog.

Standard library only. Installed and scheduled by roles/snapshot.
"""

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

SCHEMA = 1
KINDS = {"external", "device", "host", "service"}
PUBLIC_FIELDS = ("id", "kind", "label", "tech", "category", "description", "host")
NODE_FIELDS = set(PUBLIC_FIELDS) | {"check", "links"}
CHECK_TYPES = {"self", "container", "project", "unit", "ping"}


# --------------------------------------------------------------------------- helpers

def log(msg):
    print(msg, file=sys.stderr)


def run(cmd, timeout=20):
    """Return stdout, or None if the command is missing or fails."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        log(f"warn: {cmd[0]}: {e}")
        return None
    if p.returncode != 0:
        log(f"warn: {' '.join(cmd[:3])}: exit {p.returncode}: {p.stderr.strip()[:200]}")
        return None
    return p.stdout


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def docker_time(s):
    """'2026-11-27T01:02:03.123456789Z' -> '2026-11-27T01:02:03Z' (None for zero times)."""
    if not s or s.startswith("0001-"):
        return None
    return s[:19] + "Z"


def write_json(path, data, mode):
    """Atomic write: readers (a web server, rsync) never see half a file."""
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


# --------------------------------------------------------------------------- catalog

class CatalogError(Exception):
    pass


def load_catalog(path):
    with open(path) as f:
        cat = json.load(f)
    nodes = cat.get("nodes")
    if not isinstance(nodes, list):
        raise CatalogError("catalog needs a 'nodes' list")

    ids = set()
    for n in nodes:
        nid = n.get("id")
        if not nid or not isinstance(nid, str):
            raise CatalogError(f"node without a string id: {n}")
        if nid in ids:
            raise CatalogError(f"duplicate id: {nid}")
        ids.add(nid)
        for req in ("label", "kind"):
            if not n.get(req):
                raise CatalogError(f"{nid}: missing '{req}'")
        if n["kind"] not in KINDS:
            raise CatalogError(f"{nid}: kind must be one of {sorted(KINDS)}")
        extra = set(n) - NODE_FIELDS
        if extra:
            raise CatalogError(f"{nid}: unknown fields {sorted(extra)}")
        check = n.get("check")
        if check is not None:
            if not isinstance(check, dict) or len(check) != 1 or not set(check) <= CHECK_TYPES:
                raise CatalogError(f"{nid}: check must be one of {sorted(CHECK_TYPES)}, e.g. {{container: jellyfin}}")

    for n in nodes:
        for target in n.get("links", []):
            if target not in ids:
                raise CatalogError(f"{n['id']}: links to unknown id '{target}'")
        host = n.get("host")
        if host and host not in ids:
            raise CatalogError(f"{n['id']}: host '{host}' is not a node id")

    # The map hangs each machine/device under the network node that links to it. Without one
    # it would float loose at the bottom of the map, so require it ('external' nodes are the roots).
    kinds = {n["id"]: n["kind"] for n in nodes}
    network = {"external", "device", "host"}
    linked = {t for n in nodes if n["kind"] in network for t in n.get("links", []) if kinds.get(t) in network}
    for n in nodes:
        if n["kind"] in ("device", "host") and n["id"] not in linked:
            raise CatalogError(
                f"{n['id']}: nothing links to it, so the map can't place it. "
                f"Add '{n['id']}' to its parent's links (e.g. the router or switch)."
            )
    return cat


# --------------------------------------------------------------------------- collectors

def collect_host():
    with open("/proc/uptime") as f:
        uptime = float(f.read().split()[0])
    mem = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":", 1)
            mem[k] = int(v.split()[0]) * 1024
    os_name = None
    try:
        with open("/etc/os-release") as f:
            for line in f:
                if line.startswith("PRETTY_NAME="):
                    os_name = line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass

    disks, seen = [], set()
    for mount in ("/", "/var/lib/docker", "/home"):
        if not os.path.exists(mount):
            continue
        dev = os.stat(mount).st_dev
        if dev in seen:
            continue
        seen.add(dev)
        u = shutil.disk_usage(mount)
        disks.append({"mount": mount, "total": u.total, "used": u.used, "free": u.free})

    return {
        "hostname": socket.gethostname(),
        "os": os_name,
        "kernel": os.uname().release,
        "boot_time": iso(time.time() - uptime),
        "uptime_s": int(uptime),
        "load": [round(x, 2) for x in os.getloadavg()],
        "cpus": os.cpu_count(),
        "memory": {"total": mem.get("MemTotal"), "available": mem.get("MemAvailable")},
        "disks": disks,
    }


def collect_containers():
    """List of containers, or None if Docker can't be reached."""
    out = run(["docker", "ps", "-aq", "--no-trunc"])
    if out is None:
        return None
    ids = out.split()
    if not ids:
        return []
    raw = run(["docker", "inspect", *ids], timeout=60)
    if raw is None:
        return None

    containers = []
    for c in json.loads(raw):
        labels = c["Config"].get("Labels") or {}
        st = c["State"]
        ports = set()
        for cport, binds in (c["NetworkSettings"].get("Ports") or {}).items():
            for b in binds or []:
                ports.add(f"{b.get('HostIp') or '*'}:{b.get('HostPort')}->{cport}")
        containers.append({
            "name": c["Name"].lstrip("/"),
            "project": labels.get("com.docker.compose.project"),
            "service": labels.get("com.docker.compose.service"),
            "image": c["Config"]["Image"],
            "state": st["Status"],
            "health": (st.get("Health") or {}).get("Status"),
            "started_at": docker_time(st.get("StartedAt")) if st["Status"] == "running" else None,
            "restart_count": c.get("RestartCount", 0),
            "network_mode": c["HostConfig"].get("NetworkMode"),
            "networks": sorted((c["NetworkSettings"].get("Networks") or {}).keys()),
            "ports": sorted(ports),
        })
    return sorted(containers, key=lambda x: x["name"])


SS_PROC = re.compile(r'\("([^"]+)"')


def collect_listening():
    out = run(["ss", "-tulnpH"])
    if out is None:
        return []
    seen, result = set(), []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 5:
            continue
        proto, local = parts[0], parts[4]
        addr, _, port = local.rpartition(":")
        addr = addr.strip("[]").split("%")[0]
        procs = sorted(set(SS_PROC.findall(" ".join(parts[6:]))))
        key = (proto, addr, port)
        if key in seen:
            continue
        seen.add(key)
        result.append({"proto": proto, "addr": addr, "port": int(port) if port.isdigit() else port,
                       "process": procs})
    return sorted(result, key=lambda x: (x["port"] if isinstance(x["port"], int) else 0, x["proto"]))


def collect_interfaces():
    out = run(["ip", "-j", "addr"])
    if out is None:
        return []
    result = []
    for i in json.loads(out):
        name = i.get("ifname", "")
        if name == "lo" or name.startswith("veth"):
            continue
        result.append({
            "name": name,
            "state": i.get("operstate"),
            "mac": i.get("address"),
            "addresses": [f"{a['local']}/{a['prefixlen']}" for a in i.get("addr_info", [])
                          if a.get("scope") != "link"],
        })
    return result


def unit_info(unit):
    out = run(["systemctl", "show", unit, "--timestamp=unix",
               "-p", "LoadState", "-p", "ActiveState", "-p", "SubState", "-p", "ActiveEnterTimestamp"])
    if out is None:
        return None
    props = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
    ts = props.get("ActiveEnterTimestamp", "").lstrip("@")
    return {
        "unit": unit,
        "load": props.get("LoadState"),
        "active": props.get("ActiveState"),
        "sub": props.get("SubState"),
        "since": iso(int(ts)) if ts.isdigit() and int(ts) > 0 else None,
    }


def ping(ip):
    return run(["ping", "-c", "1", "-W", "1", ip], timeout=5) is not None


# --------------------------------------------------------------------------- status

def container_status(c):
    if c["state"] == "running" and c["health"] in (None, "healthy"):
        return "up"
    if c["state"] in ("running", "restarting"):   # unhealthy, starting, restarting
        return "degraded"
    return "down"


def combine(statuses):
    if not statuses:
        return "down"
    if all(s == "up" for s in statuses):
        return "up"
    if all(s == "down" for s in statuses):
        return "down"
    return "degraded"


def evaluate(check, ctx):
    """-> (status, since, detail). status: up | degraded | down | unknown | None (no check)."""
    if not check:
        return None, None, None
    kind, value = next(iter(check.items()))
    containers = ctx["containers"]

    if kind == "self":
        return "up", ctx["host"]["boot_time"], "this machine"

    if kind in ("container", "project"):
        if containers is None:
            return "unknown", None, "docker unreachable"
        key = "name" if kind == "container" else "project"
        found = [c for c in containers if c[key] == value]
        if not found:
            return "down", None, f"no {kind} '{value}'"
        statuses = [container_status(c) for c in found]
        starts = [c["started_at"] for c in found if c["started_at"]]
        detail = {c["name"]: f"{c['state']}{'/' + c['health'] if c['health'] else ''}" for c in found}
        return combine(statuses), max(starts) if starts else None, detail

    if kind == "unit":
        info = unit_info(value)
        if info is None or info["load"] != "loaded":
            return "unknown", None, info
        status = {"active": "up", "activating": "degraded", "reloading": "degraded"}.get(info["active"], "down")
        return status, info["since"] if status == "up" else None, info

    if kind == "ping":
        return ("up" if ping(value) else "down"), None, "ping"

    return "unknown", None, f"unknown check {kind}"


# --------------------------------------------------------------------------- main

def snapshot(catalog):
    now = iso(time.time())
    ctx = {"host": collect_host(), "containers": collect_containers()}

    results, public_nodes, links = [], [], []
    referenced = {"container": set(), "project": set()}
    for n in catalog["nodes"]:
        check = n.get("check")
        if check:
            k, v = next(iter(check.items()))
            if k in referenced:
                referenced[k].add(v)
        status, since, detail = evaluate(check, ctx)
        results.append({"id": n["id"], "check": check, "status": status, "since": since, "detail": detail})

        pub = {f: n[f] for f in PUBLIC_FIELDS if n.get(f)}
        if status is not None:
            pub["status"] = status
        if since:
            pub["since"] = since
        public_nodes.append(pub)
        links += [{"from": n["id"], "to": t} for t in n.get("links", [])]

    containers = ctx["containers"] or []
    unlisted = sorted(c["name"] for c in containers
                      if c["name"] not in referenced["container"] and c["project"] not in referenced["project"])

    counts = {}
    for r in results:
        if r["status"]:
            counts[r["status"]] = counts.get(r["status"], 0) + 1

    full = {
        "schema": SCHEMA,
        "generated_at": now,
        "host": ctx["host"],
        "catalog": results,
        "unlisted_containers": unlisted,   # running here but not on the public map
        "containers": ctx["containers"],
        "listening": collect_listening(),
        "interfaces": collect_interfaces(),
    }
    public = {
        "schema": SCHEMA,
        "generated_at": now,
        "summary": counts,
        "nodes": public_nodes,
        "links": links,
    }
    return full, public


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--catalog", default="/etc/homelab-snapshot/catalog.json")
    ap.add_argument("--out", default="/var/lib/homelab-snapshot")
    ap.add_argument("--validate", metavar="FILE", help="only check a catalog file, then exit")
    args = ap.parse_args()

    try:
        if args.validate:
            load_catalog(args.validate)
            print("catalog ok")
            return 0
        catalog = load_catalog(args.catalog)
    except (OSError, ValueError, CatalogError) as e:
        log(f"error: catalog: {e}")
        return 2

    full, public = snapshot(catalog)
    os.makedirs(args.out, exist_ok=True)
    write_json(os.path.join(args.out, "full.json"), full, 0o600)
    write_json(os.path.join(args.out, "public.json"), public, 0o644)

    s = public["summary"]
    print(f"snapshot: {len(public['nodes'])} public nodes "
          f"(up {s.get('up', 0)}, degraded {s.get('degraded', 0)}, down {s.get('down', 0)}, "
          f"unknown {s.get('unknown', 0)}); {len(full['unlisted_containers'])} containers not on the map")
    return 0


if __name__ == "__main__":
    sys.exit(main())
