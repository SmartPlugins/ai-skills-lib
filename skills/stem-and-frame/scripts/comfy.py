#!/usr/bin/env python3
"""Run this skill's ComfyUI workflows, or fill one in for another tool to run.

    python comfy.py list
    python comfy.py fill  NAME --set style="..." --set lyrics=@words.txt -o ready.json
    python comfy.py check NAME --url http://192.168.1.50:8188
    python comfy.py run   NAME --url http://192.168.1.50:8188 --settings song.json -o outdir

--set takes setting=value, or setting=@file for long text. --settings reads a JSON file of them;
--set wins. COMFYUI_URL can stand in for --url. fill needs no ComfyUI: hand its file to a connected
ComfyUI tool. Nothing is downloaded or installed on the ComfyUI machine. Standard library only.
This file is the same in every skill that has workflows.
"""
import argparse
import ipaddress
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "workflows"


class Problem(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)


def address(url):
    url = url or os.environ.get("COMFYUI_URL")
    if not url:
        raise Problem("Give the ComfyUI address with --url or COMFYUI_URL, such as http://127.0.0.1:8188")
    p = urllib.parse.urlsplit(url if "://" in url else "http://" + url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise Problem("That is not an address such as http://192.168.1.50:8188")
    if p.scheme == "http":                              # don't send words openly over the internet
        try:
            ips = {ipaddress.ip_address(i[4][0].split("%")[0]) for i in socket.getaddrinfo(p.hostname, None)}
        except OSError:
            raise Problem(f"Can't find {p.hostname} from this machine")
        tailnet = ipaddress.ip_network("100.64.0.0/10")
        if not all(i.is_private or i.is_loopback or i.is_link_local or (i.version == 4 and i in tailnet) for i in ips):
            raise Problem("That is a public address without https. Use the home or Tailscale address, or https")
    return f"{p.scheme}://{p.netloc}"


def call(base, path, body=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, headers={"Content-Type": "application/json"} if data else {})
    try:
        with OPENER.open(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", "replace")
        try:
            d = json.loads(text)
            lines = [d.get("error", {}).get("message", "")] if isinstance(d.get("error"), dict) else [str(d.get("error", ""))]
            for node, err in (d.get("node_errors") or {}).items():
                lines += [f"node {node}: {x.get('message')} {x.get('details')}" for x in err.get("errors", [])]
            text = "; ".join(x for x in lines if x)
        except (ValueError, AttributeError):
            text = text[:200]
        raise Problem(f"ComfyUI answered {e.code}: {text}")
    except (OSError, ValueError) as e:
        raise Problem(f"No answer from {base} ({getattr(e, 'reason', e)})")


def index():
    return json.loads((HERE / "index.json").read_text(encoding="utf-8"))


def entry(name):
    all_ = index()
    if name not in all_:
        raise Problem(f"No workflow called '{name}'. There are: {', '.join(all_)}")
    return all_[name]


def fill(name, given):
    e = entry(name)
    graph = json.loads((HERE / e["file"]).read_text(encoding="utf-8"))
    unknown = [k for k in given if k not in e["settings"]]
    if unknown:
        raise Problem(f"{name} has no setting called {', '.join(unknown)}. It has: {', '.join(e['settings'])}")
    for k, s in e["settings"].items():
        if s.get("required") and not str(given.get(k, "")).strip():
            raise Problem(f"{name} needs '{k}': {s['about']}")
        if k not in given:
            continue
        v = given[k]
        if s.get("options") and v not in s["options"]:
            raise Problem(f"{name} can't take {k} '{v}'. It takes: {' '.join(s['options'])}")
        for spot in s["to"]:
            node, field = spot.split(".", 1)
            old = graph[node]["inputs"][field]
            try:
                graph[node]["inputs"][field] = type(old)(float(v)) if type(old) in (int, float) else str(v)
            except ValueError:
                raise Problem(f"'{k}' should be a number, not '{v}'")
    return graph


def lacking(base, name, graph):
    """Node types and model files this ComfyUI does not have."""
    known = json.loads(call(base, "/api/object_info", timeout=120))
    nodes = sorted({n["class_type"] for n in graph.values()} - set(known))
    files = []
    for m in entry(name)["models"]:
        try:
            have = json.loads(call(base, "/api/models/" + m["folder"]))
        except Problem:
            have = []
        if not any(str(h).replace("\\", "/").split("/")[-1] == m["file"] for h in have):
            files.append(m)
    used = {v for n in graph.values() for v in n["inputs"].values() if isinstance(v, str)}
    return nodes, [m for m in files if m["file"] in used]


def report(nodes, files):
    if nodes:
        print("This ComfyUI is too old, or lacks the parts this workflow uses: " + ", ".join(nodes) + ". Update ComfyUI.")
    if files:
        print(f"Missing models, {sum(m['gb'] for m in files):.1f} GB in all. Put each in ComfyUI's models folder:")
        for m in files:
            print(f"  models/{m['folder']}/{m['file']}  ({m['gb']} GB)\n    {m['url']}")


def run(base, name, graph, out, wait):
    nodes, files = lacking(base, name, graph)
    if nodes or files:
        report(nodes, files)
        return 1
    sent = json.loads(call(base, "/api/prompt", {"prompt": graph, "client_id": uuid.uuid4().hex}))
    pid = sent["prompt_id"]
    print(f"Sent as {pid}. Waiting for it to finish.", flush=True)
    end = time.time() + wait * 60
    while time.time() < end:
        done = json.loads(call(base, "/api/history/" + pid)).get(pid)
        if done:
            break
        time.sleep(3)
    else:
        print(f"Still going after {wait} minutes. It carries on in ComfyUI; look for it in the output folder.")
        return 2
    status = done.get("status", {})
    if status.get("status_str") == "error":
        why = next((m[1].get("exception_message", "") for m in status.get("messages", []) if m[0] == "execution_error"), "")
        raise Problem(f"ComfyUI stopped with an error: {why.strip() or 'see its log'}")
    made = []
    Path(out).mkdir(parents=True, exist_ok=True)
    for node in done.get("outputs", {}).values():
        for items in node.values():
            for f in items if isinstance(items, list) else []:
                if not isinstance(f, dict) or not f.get("filename") or f.get("type") == "temp":
                    continue
                q = urllib.parse.urlencode({k: f.get(k, "") for k in ("filename", "subfolder", "type")})
                target = Path(out) / Path(f["filename"].replace("\\", "/")).name
                target.write_bytes(call(base, "/api/view?" + q, timeout=300))
                made.append(target.as_posix())
    if not made:
        raise Problem("ComfyUI finished but gave no file")
    print("Made " + ", ".join(made))
    return 0


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["list", "fill", "check", "run"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("--url")
    ap.add_argument("--set", action="append", default=[], metavar="SETTING=VALUE")
    ap.add_argument("--settings", metavar="FILE.json")
    ap.add_argument("-o", "--out")
    ap.add_argument("--wait", type=float, default=30, metavar="MINUTES")
    a = ap.parse_args()
    try:
        if a.action == "list":
            for name, e in index().items():
                print(f"{name}: {e['makes']}\n  models: {sum(m['gb'] for m in e['models']):.1f} GB")
                for k, s in e["settings"].items():
                    print(f"  {k}{' (needed)' if s.get('required') else ''}: {s['about']}")
            return 0
        if not a.name:
            ap.error("name a workflow; see list")
        if a.action == "check":
            base = address(a.url)
            e = entry(a.name)
            nodes, files = lacking(base, a.name, json.loads((HERE / e["file"]).read_text(encoding="utf-8")))
            report(nodes, files)
            if not nodes and not files:
                print(f"{base} has everything {a.name} needs.")
            return 1 if nodes or files else 0
        given = {}
        if a.settings:
            given = json.loads(Path(a.settings).read_text(encoding="utf-8-sig"))
            known = entry(a.name)["settings"]           # a song file may carry more than one workflow uses
            given = {k: v for k, v in given.items() if k in known}
        for item in a.set:
            k, eq, v = item.partition("=")
            if not eq:
                raise Problem(f"--set {item}: write it as setting=value")
            given[k.strip()] = Path(v[1:]).read_text(encoding="utf-8-sig").strip() if v.startswith("@") else v
        graph = fill(a.name, given)
        if a.action == "fill":
            text = json.dumps(graph, ensure_ascii=False, indent=2)
            if a.out:
                Path(a.out).write_text(text + "\n", encoding="utf-8")
                print(f"wrote {a.out}")
            else:
                print(text)
            return 0
        return run(address(a.url), a.name, graph, a.out or ".", a.wait)
    except (Problem, OSError, ValueError) as e:
        print("FIX:", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
