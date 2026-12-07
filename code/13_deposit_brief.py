#!/usr/bin/env python3
"""
13_deposit_brief.py - deposit the technical report on Zenodo

PLAIN LANGUAGE HEADER
Uploads brief/brief.pdf to Zenodo with the metadata in
deposit/brief_zenodo_metadata.json and, only if you pass --publish, publishes
it and mints a DOI. Without --publish it stops at a saved draft for you to
review in the browser, which is the default and the safer order.

The token is read from the environment and never written to a file:
    export ZENODO_TOKEN=...            # real Zenodo
    export ZENODO_SANDBOX_TOKEN=...    # sandbox, for a rehearsal

    python3 code/13_deposit_brief.py                 # draft on Zenodo
    python3 code/13_deposit_brief.py --sandbox       # draft on the sandbox
    python3 code/13_deposit_brief.py --publish       # draft, then publish
"""
import argparse, json, os, sys
from pathlib import Path
import urllib.error, urllib.request

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "brief" / "brief.pdf"
META = ROOT / "deposit" / "brief_zenodo_metadata.json"

ap = argparse.ArgumentParser()
ap.add_argument("--sandbox", action="store_true", help="use sandbox.zenodo.org")
ap.add_argument("--publish", action="store_true", help="publish and mint the DOI")
a = ap.parse_args()

BASE = "https://sandbox.zenodo.org" if a.sandbox else "https://zenodo.org"
TOKEN = os.environ.get("ZENODO_SANDBOX_TOKEN" if a.sandbox else "ZENODO_TOKEN", "").strip()
if not TOKEN:
    sys.exit(f"No token. export {'ZENODO_SANDBOX_TOKEN' if a.sandbox else 'ZENODO_TOKEN'}=...")
if not PDF.exists():
    sys.exit(f"missing {PDF}. Run: python3 code/11_brief_figures.py && python3 code/12_brief.py")


def call(method, url, data=None, ctype="application/json", raw=False):
    req = urllib.request.Request(url, method=method)
    req.add_header("Authorization", f"Bearer {TOKEN}")
    body = None
    if data is not None:
        body = data if raw else json.dumps(data).encode()
        req.add_header("Content-Type", ctype)
    try:
        with urllib.request.urlopen(req, body, timeout=180) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="ignore")[:900]
        sys.exit(f"Zenodo returned {e.code} for {method} {url}\n{detail}")


meta = json.loads(META.read_text())
print(f"site   : {BASE}")
print(f"title  : {meta['metadata']['title'][:70]}")
print(f"file   : {PDF.name} ({PDF.stat().st_size:,} bytes)")

dep = call("POST", f"{BASE}/api/deposit/depositions", {})
dep_id = dep["id"]
print(f"draft  : {dep_id}")

call("PUT", f"{BASE}/api/deposit/depositions/{dep_id}", meta)
print("metadata set")

bucket = dep["links"]["bucket"]
call("PUT", f"{bucket}/{PDF.name}", PDF.read_bytes(),
     ctype="application/octet-stream", raw=True)
print(f"uploaded {PDF.name}")

if not a.publish:
    print(f"\nDRAFT SAVED, NOT PUBLISHED. No DOI minted yet.")
    print(f"Review it at {BASE}/uploads/{dep_id}")
    print("When it looks right, re-run with --publish, or press Publish there.")
    sys.exit(0)

out = call("POST", f"{BASE}/api/deposit/depositions/{dep_id}/actions/publish")
doi = out.get("doi") or out.get("metadata", {}).get("prereserve_doi", {}).get("doi")
print("\nPUBLISHED")
print(f"  DOI    : {doi}")
print(f"  record : {out.get('links',{}).get('record_html')}")
