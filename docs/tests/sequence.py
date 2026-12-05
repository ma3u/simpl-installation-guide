#!/usr/bin/env python3
"""Write tests/SEQUENCE.md: one Mermaid sequence diagram per folder of the Bruno collection SIMPL,
one arrow per request, generated from the request files so it never drifts from the collection.

usage: python3 tests/sequence.py [collection-dir]   (default ~/Documents/bruno/SIMPL)
"""
import re
import sys
from pathlib import Path

COL = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "Documents/bruno/SIMPL").expanduser()
OUT = Path(__file__).resolve().parent / "SEQUENCE.md"
NAMES = {"A": "Governance Authority", "P": "Data Provider", "C": "Consumer", "S": "S3 buckets"}


def field(text, key):
    m = re.search(rf"^\s+{key}:\s*\"?(.*?)\"?\s*$", text, re.M)
    return m.group(1) if m else ""


def target(url):
    if url.startswith(("{{ga}}", "{{quality_scoring}}", "{{authority_")):
        return "A"
    if url.startswith(("{{provider_", "{{provider}}")):
        return "P"
    if url.startswith(("{{consumer_", "{{consumer}}")):
        return "C"
    raise SystemExit(f"unknown target for {url}")


def expected(text):
    """The status the request expects, from its first status test."""
    for name in re.findall(r'test\("([^"]+)"', text):
        m = re.search(r"(?:^status |^|\()(\d{3}(?:\s*/\s*\d{3})*|2xx)\b", name)
        if m:
            return m.group(1).replace(" ", "")
        if "not 200" in name:
            return "an error"
    m = re.search(r"getStatus\(\)\)\.to\.equal\((\d{3})\)", text)
    return m.group(1) if m else "ok"


def label(name, url):
    what = "token" if "/openid-connect/token" in url else ""
    s = re.sub(r"[;#]", ",", name)          # Mermaid ends a message at ; and # starts an entity
    return f"{s} ({what})" if what and "logs in" not in s else s


def hops(t, method, url, status):
    """The tier-2 calls a request makes the participants do (only for the positive ones)."""
    if not status.startswith("2"):
        return []
    peer = {"{{consumer_tier2}}": "C", "{{provider_tier2}}": "P", "{{authority_tier2}}": "A"}
    if "/ping?fqdn=" in url:
        q = url.split("fqdn=", 1)[1]
        return [(t, peer[q], "mTLS ping (tier 2)"), (peer[q], t, "-pong with identity attributes")] if q in peer else []
    if url.endswith("/identityAttributes/synchronize"):
        return [(t, "A", "fetch own identity attributes (tier 2)")]
    if url.endswith("/selfDescriptions/publications"):
        return [(t, "A", "self-description to the federated catalogue")]
    if "/xfsc-advsearch-be/" in url:
        return [(t, "A", "federated catalogue query")]
    if "/contract-consumption/v1/connectorCatalog/" in url:
        return [(t, "P", "EDC catalog request (DSP, tier 2)")]
    if method == "POST" and url.endswith("/contract-consumption/v1/contracts"):
        return [(t, "P", "EDC contract negotiation (DSP, tier 2)")]
    if method == "POST" and url.endswith("/contract-consumption/v1/transfers"):
        return [(t, "P", "EDC transfer request (DSP, tier 2)"), ("P", "S", "copy the object into the Consumer's bucket")]
    return []


def requests(folder):
    out = []
    for f in sorted(folder.glob("*.yml")):
        if f.name == "folder.yml":
            continue
        text = f.read_text()
        url = field(text, "url")
        method = field(text, "method")
        out.append((field(text, "name") or f.stem, method, url, expected(text)))
    return out


def diagram(reqs):
    used = {"A", "P", "C"} & {target(u) for _, _, u, _ in reqs}
    lines = ["```mermaid", "sequenceDiagram", "  participant B as Bruno"]
    flows = []
    for name, method, url, status in reqs:
        t = target(url)
        flows.append(f"  B->>{t}: {method} {label(name, url)}")
        for a, b, msg in hops(t, method, url, status):
            used |= {a, b}
            arrow = "-->>" if msg.startswith("-") else "->>"
            flows.append(f"  {a}{arrow}{b}: {msg.lstrip('-')}")
        flows.append(f"  {t}-->>B: {status}")
    lines += [f"  participant {k} as {NAMES[k]}" for k in "APCS" if k in used]
    return "\n".join(lines + flows + ["```"])


SETUP = """## Before the run: onboarding and seeding

Bruno onboards nobody: the scripts below do it once per install (local lab and STACKIT alike), and the collection then
checks the result (02/05 both requests APPROVED, 02/06 active credentials, 04 echo and ping, 05/05 a second request
is refused). All steps are idempotent.

```mermaid
sequenceDiagram
  participant X as Setup scripts
  participant A as Governance Authority
  participant P as Data Provider
  participant C as Consumer
  participant O as OpenBao
  participant S as S3 buckets
  Note over X,C: local-lab/50-onboard.sh templates
  X->>A: e.j (T2IAA_M) reads participant types and the PDF document type
  X->>A: one onboarding template per participant type, with its identity attributes
  loop 50-onboard.sh request, approve, credential: Provider, then Consumer (C instead of P)
    X->>A: applicant account in realm onboarding (Keycloak admin)
    X->>A: applicant submits an onboarding request (Local Data Provider) with a PDF document
    X->>A: m.t (NOTARY) approves it: APPROVED, participant id
    X->>P: a.w (ONBOARDER_M) creates a keypair and a CSR
    X->>A: applicant sends the CSR, the Authority CA (EJBCA) issues the credential
    X->>P: a.w installs the credential: the agent can now use tier 2
  end
  Note over X,C: 50-onboard.sh demousers
  X->>A: demo password for the users of realm authority
  X->>P: demo password for the users of realm participant
  X->>C: demo password for the users of realm participant
  Note over X,S: local-lab/33-data-exchange-prereqs.sh (again at the start of phase B)
  X->>O: VC issuer test identity for actor_1 of Provider and Consumer (certificate, password, did:key)
  X->>A: federated catalogue ontology: rdfs:domain removed from the properties declared twice
  X->>S: simpl-sample.csv into the Provider bucket
```

Inside the collection, folder 06 seeds the role mappings (SD_PUBLISHER, SD_CONSUMER) and publishes the offering;
07 and 08 create test roles and attributes and delete them again.
"""


def main():
    folders = sorted(d for d in COL.iterdir() if d.is_dir() and re.match(r"\d\d-", d.name))
    total = 0
    body = []
    for d in folders:
        reqs = requests(d)
        total += len(reqs)
        body += [f"## {d.name.replace('-', ' ', 1)} ({len(reqs)} requests)", "", diagram(reqs), ""]
    head = [
        "# Bruno collection SIMPL: every request as a sequence diagram",
        "",
        f"One diagram per folder, one arrow per request ({total} requests, before poll rounds), in run order. "
        "The label is the request's name; the answer is the status it expects. Bruno only calls the public "
        "gateways; arrows between participants are their own tier-2 mTLS calls (shown for the positive requests). "
        "The test guide has the participants and a one-page overview.",
        "",
        "Generated by `python3 tests/sequence.py` from the request files of the collection: rerun it after "
        "changing the collection.",
        "",
    ]
    OUT.write_text("\n".join(head + [SETUP] + body))
    print(f"wrote {OUT} ({len(folders)} folders, {total} requests)")


if __name__ == "__main__":
    main()
