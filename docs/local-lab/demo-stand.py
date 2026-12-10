#!/usr/bin/env python3
"""One-click overview (cheat sheet) of the LOCAL Simpl-Open lab (kind-simpl, *.simpl.test).

Why: the lab has about 30 endpoints, a dozen different logins, passwords and tokens that change with every
deployment, and components whose purpose is not obvious from their name. This page puts all of it on one
screen, read from the running cluster, and opens any component with one click, already logged in.

Writes two pages next to this script:
  DEMO-STAND.html               overview + endpoints + users, passwords left out (safe to show or share)
  DEMO-STAND-CREDENTIALS.html   the same with every password filled in (mode 600, never synced or committed)

Passwords are read live from the cluster (Kubernetes secrets, OpenBao) and from .demo-user-password;
they are never printed. Each URL is probed once, so the page shows what answered at generation time.
Test environment only. Re-run any time:  ./demo-stand.py
"""
import base64, datetime, html, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = os.environ.get("DOMAIN", "simpl.test")
CTX = os.environ.get("KCTX", "kind-simpl")


def k(*args):
    r = subprocess.run(["kubectl", "--context", CTX, *args], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def secret(ns, name, key):
    out = k("-n", ns, "get", "secret", name, "-o", f"jsonpath={{.data.{key}}}")
    try:
        return base64.b64decode(out).decode() if out else ""
    except Exception:
        return ""


def keycloak_admin(ns):
    return secret(ns, "keycloak", "admin-password")


def read(p):
    try:
        return (HERE / p).read_text().strip()
    except OSError:
        return ""


def probe(url):
    if not url.startswith("https://"):
        return ""
    r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "8", "-w", "%{http_code}", url],
                       capture_output=True, text=True)
    return r.stdout.strip() or "000"


# ---------------------------------------------------------------- secrets (never printed)
def s3_secret():
    """Secret key of the first S3 identity in secret s3/s3-config (SeaweedFS, 06-s3.yaml)."""
    try:
        cfg = json.loads(secret("s3", "s3-config", "s3\\.json") or "{}")
        return cfg["identities"][0]["credentials"][0]["secretKey"]
    except (ValueError, KeyError, IndexError):
        return ""


DEMO = read(".demo-user-password")
mail_user = secret("common", "mailpit-secrets", "ui\\.htpasswd").split(":")[0]
PW = {
    "demo": DEMO,
    "argocd": secret("argocd", "argocd-initial-admin-secret", "password"),
    "openbao": secret("common", "secrets-root-token", "token"),
    "mailpit": secret("common", "mailpit-secrets", "ui"),
    "redpanda": secret("common", "redpanda-secret", "password"),
    "kc-authority": keycloak_admin("authority"),
    "kc-provider": keycloak_admin("provider"),
    "kc-consumer": keycloak_admin("consumer"),
    "postgres": secret("common", "postgres.pg-cluster.credentials.postgresql.acid.zalan.do", "password"),
    "s3": os.environ.get("S3_SECRET_KEY", "") or s3_secret(),
}

# ---------------------------------------------------------------- endpoints
A, P, C = f"authority.fe.authority.{D}", f"participant.fe.provider.{D}", f"participant.fe.consumer.{D}"
# id, area, name, url, what, user, password key, show in overview
EP = [
    ("argocd", "platform", "Argo CD", f"https://argocd.{D}", "All Simpl apps: sync state, pods, logs", "admin", "argocd"),
    ("a-home", "authority", "Authority portal", f"https://{A}/", "Landing page of the Governance Authority", "public page", None),
    ("a-onb", "authority", "Onboarding", f"https://{A}/onboarding", "Applicants register and submit onboarding requests", "applicant.provider@simpl.test, applicant.consumer@simpl.test", "demo"),
    ("a-idp", "authority", "Approve requests", f"https://{A}/identity-provider/onboarding-requests", "Review and approve onboarding requests (NOTARY)", "m.t", "demo"),
    ("a-parts", "authority", "Participants", f"https://{A}/identity-provider", "Onboarded participants and their credentials", "m.m", "demo"),
    ("a-sap", "authority", "Security attributes", f"https://{A}/sap", "Identity attributes and their assignment", "m.m", "demo"),
    ("a-uar", "authority", "Users and roles", f"https://{A}/users-roles", "Users and roles of the Authority", "m.f", "demo"),
    ("a-pu", "authority", "Participant utility", f"https://{A}/participant-utility", "Keypairs, credentials, echo", "e.j", "demo"),
    ("a-schema", "authority", "Schema Manager", f"https://schema-manager-fe.authority.{D}/", "SHACL schemas for self-descriptions", "ga.manager", "demo"),
    ("a-kc", "authority", "Keycloak admin", f"https://authority.be.authority.{D}/auth/admin/", "Realms master, authority, onboarding", "admin", "kc-authority"),
    ("a-api", "authority", "Authority API (tier 1)", f"https://authority.be.authority.{D}/", "Back ends behind the tier-1 gateway; /ca/OnBoardingCA = EJBCA", "OIDC token", None),
    ("p-home", "provider", "Provider portal", f"https://{P}/", "Landing page of the Data Provider", "public page", None),
    ("p-pu", "provider", "Participant utility", f"https://{P}/participant-utility", "Keypair, CSR, credential, echo CONNECTED", "t.w", "demo"),
    ("p-uar", "provider", "Users and roles", f"https://{P}/users-roles", "Users and roles of the Provider", "t.w", "demo"),
    ("p-consent", "provider", "Consent management", f"https://{P}/consent-management", "Consents for shared data", "d.c", "demo"),
    ("p-sd", "provider", "SD wizard", f"https://sd-ui.provider.{D}/", "Create and publish a self-description (offer)", "provider.user", "demo"),
    ("p-cat", "provider", "Catalogue", f"https://catalogue-ui.provider.{D}/", "Search the federated catalogue", "provider.user", "demo"),
    ("p-kc", "provider", "Keycloak admin", f"https://participant.be.provider.{D}/auth/admin/", "Realm participant of the Provider", "admin", "kc-provider"),
    ("p-api", "provider", "Provider API (tier 1)", f"https://participant.be.provider.{D}/", "Back ends behind the tier-1 gateway", "OIDC token", None),
    ("c-home", "consumer", "Consumer portal", f"https://{C}/", "Landing page of the Consumer", "public page", None),
    ("c-pu", "consumer", "Participant utility", f"https://{C}/participant-utility", "Keypair, CSR, credential, echo CONNECTED", "t.w", "demo"),
    ("c-uar", "consumer", "Users and roles", f"https://{C}/users-roles", "Users and roles of the Consumer", "t.w", "demo"),
    ("c-cat", "consumer", "Catalogue", f"https://catalogue-ui.consumer.{D}/", "Find the offer, negotiate the contract, transfer", "m.b", "demo"),
    ("c-kc", "consumer", "Keycloak admin", f"https://participant.be.consumer.{D}/auth/admin/", "Realm participant of the Consumer", "admin", "kc-consumer"),
    ("c-api", "consumer", "Consumer API (tier 1)", f"https://participant.be.consumer.{D}/", "Back ends behind the tier-1 gateway", "OIDC token", None),
    ("x-bao", "common", "OpenBao", f"https://secrets.common.{D}/", "All component secrets (engine simpl/), method Token", "token", "openbao"),
    ("x-mail", "common", "Mailpit", f"https://mailpit.common.{D}/", "Every e-mail Simpl sends (onboarding notices)", mail_user or "see item", "mailpit"),
    ("x-kafka", "common", "Redpanda Console", f"https://redpanda.common.{D}/", "Kafka topics and consumer groups", "admin", "redpanda"),
    ("x-pg", "common", "PostgreSQL", "port-forward: kubectl --context kind-simpl -n common port-forward svc/pg-cluster 5432", "31 databases of all agents", "postgres", "postgres"),
    ("x-s3", "common", "S3 (SeaweedFS)", "in cluster: http://s3.s3.svc.cluster.local:8333", "Buckets simpl-provider-edc, simpl-consumer-edc", "simpladmin", "s3"),
]
with ThreadPoolExecutor(12) as ex:
    STATUS = dict(zip([e[0] for e in EP], ex.map(probe, [e[3] for e in EP])))


def kind(i, pk):
    if i == "argocd": return "argocd"
    if i == "x-bao": return "openbao"
    if i == "a-onb": return "onboarding"
    if i in ("x-mail", "x-kafka"): return "basic"
    if not pk or i in ("x-pg", "x-s3"): return "none"
    return "keycloak-admin" if i.endswith("-kc") else "keycloak"


AGENT = {"platform": "Argo CD", "authority": "Authority", "provider": "Provider", "consumer": "Consumer", "common": "Common"}
ENDPOINTS = []
for i, area, name, url, what, user, pk in EP:
    kd = kind(i, pk)
    users = [] if kd == "none" else [{"user": u.strip(), "pw": pk} for u in user.split(",")]
    agent = area if kd in ("keycloak", "keycloak-admin") else i   # one browser window per agent and user
    ENDPOINTS.append({"id": i, "area": area, "agent": agent, "agentName": AGENT[area] if kd != "basic" else name,
                      "name": name, "url": url, "kind": kd, "users": users})
LOGINS = {e["id"]: e["users"] for e in ENDPOINTS}

USERS = [  # realm, user, roles, use it for
    ("Authority · realm authority", "e.j", "T2IAA_M", "Onboarding templates, participant utility"),
    ("Authority · realm authority", "m.t", "NOTARY", "Approve onboarding requests (identity-provider/onboarding-requests)"),
    ("Authority · realm authority", "m.m", "IATTR_M", "Identity attributes (SAP), participants"),
    ("Authority · realm authority", "m.f", "T1UAR_M", "Users and roles of the Authority"),
    ("Authority · realm authority", "f.a", "FED_M", "Federation management"),
    ("Authority · realm authority", "ga.manager, s.m", "GA_SCHEMA_ADMIN", "Schema Manager"),
    ("Authority · realm authority", "s.v", "GA_SCHEMA_VIEWER", "Schema Manager (read only)"),
    ("Authority · realm authority", "v.a / v.v", "GA_VOCABULARY_ADMIN / VIEWER", "Vocabulary Manager"),
    ("Authority · realm onboarding", "applicant.provider@simpl.test", "APPLICANT", "Provider's onboarding request (approved)"),
    ("Authority · realm onboarding", "applicant.consumer@simpl.test", "APPLICANT", "Consumer's onboarding request (approved)"),
    ("Provider · realm participant", "t.w", "T1UAR_M", "Portal, users and roles, participant utility"),
    ("Provider · realm participant", "a.w", "ONBOARDER_M", "Keypair, CSR, install credential"),
    ("Provider · realm participant", "provider.user, j.r", "SD_PUBLISHER (j.r also CATALOG_R)", "SD wizard: publish an offer"),
    ("Provider · realm participant", "d.c", "CONSENT_M", "Consent management"),
    ("Provider · realm participant", "o.b", "CONTRACT_M", "Contracts"),
    ("Provider · realm participant", "m.b, participant.user", "SD_CONSUMER, CATALOG_R", "Catalogue search"),
    ("Consumer · realm participant", "t.w", "T1UAR_M", "Portal, users and roles, participant utility"),
    ("Consumer · realm participant", "a.w", "ONBOARDER_M", "Keypair, CSR, install credential"),
    ("Consumer · realm participant", "m.b, participant.user", "SD_CONSUMER, CATALOG_R", "Catalogue: find, contract, transfer"),
    ("Consumer · realm participant", "j.r, provider.user", "SD_PUBLISHER", "Publishing (not used at the Consumer)"),
]

# ---------------------------------------------------------------- overview (clickable SVG)
PURPOSE = {  # 3-5 words: what the component is for (half-width boxes: at most ~26 characters)
    "argocd": "Deploys and syncs all agents (GitOps)",
    "a-home": "Public start page, no login", "a-onb": "Applicants request to join",
    "a-idp": "Notary approves requests", "a-parts": "Members and credentials",
    "a-sap": "Define identity attributes", "a-uar": "Authority users and roles",
    "a-pu": "Keypair, credential, echo", "a-schema": "SHACL schemas for offers",
    "a-kc": "Logins, realms and users",
    "p-home": "Public start page, no login", "p-sd": "Describe and publish offers",
    "p-cat": "Search the data catalogue", "p-pu": "Credential and echo test",
    "p-uar": "Sync roles and attributes", "p-consent": "Consents for shared data",
    "p-kc": "Logins, realms and users",
    "c-home": "Public start page, no login", "c-cat": "Find, contract, transfer data",
    "c-pu": "Credential and echo test", "c-uar": "Sync roles and attributes",
    "c-kc": "Logins, realms and users",
    "x-bao": "Secrets of all agents", "x-mail": "Catches every outgoing e-mail",
    "x-kafka": "Kafka topics and messages", "x-pg": "Databases of all agents",
    "x-s3": "Buckets for data transfer",
    "a-api": "Back ends for tier-1 calls", "p-api": "Back ends for tier-1 calls", "c-api": "Back ends for tier-1 calls",
}
BH, DY = 58, 78   # box height; how much lower everything below the agent boxes sits than before
def _lay():
    b = {"argocd": (40, 66, 310, 58)}
    full, half = 310, 150
    def put(X, rows):
        for y, ids in rows:
            if len(ids) == 1:
                b[ids[0]] = (X + 15, y, full, BH)
            else:
                b[ids[0]] = (X + 15, y, half, BH); b[ids[1]] = (X + 175, y, half, BH)
    R = [185 + k * 66 for k in range(6)]
    put(25, [(R[0], ["a-home"]), (R[1], ["a-onb"]), (R[2], ["a-idp", "a-parts"]), (R[3], ["a-sap", "a-uar"]), (R[4], ["a-pu", "a-schema"]), (R[5], ["a-kc"])])
    put(415, [(R[0], ["p-home"]), (R[1], ["p-sd", "p-cat"]), (R[2], ["p-pu", "p-uar"]), (R[3], ["p-consent"]), (R[5], ["p-kc"])])
    put(805, [(R[0], ["c-home"]), (R[1], ["c-cat"]), (R[2], ["c-pu", "c-uar"]), (R[5], ["c-kc"])])
    for n, i in enumerate(["x-bao", "x-mail", "x-kafka", "x-pg", "x-s3"]):
        b[i] = (40 + n * 221, 645 + DY, 206, BH)
    return b
BOX = _lay()
ICON = {"argocd": "sync", "a-home": "home", "a-onb": "how_to_reg", "a-idp": "approval", "a-parts": "groups",
        "a-sap": "badge", "a-uar": "manage_accounts", "a-pu": "lan", "a-schema": "schema", "a-kc": "admin_panel_settings",
        "a-api": "api", "p-home": "home", "p-pu": "lan", "p-uar": "manage_accounts", "p-consent": "handshake",
        "p-sd": "edit_document", "p-cat": "travel_explore", "p-kc": "admin_panel_settings", "p-api": "api",
        "c-home": "home", "c-pu": "lan", "c-uar": "manage_accounts", "c-cat": "travel_explore",
        "c-kc": "admin_panel_settings", "c-api": "api", "x-bao": "encrypted", "x-mail": "mail", "x-kafka": "stream",
        "x-pg": "database", "x-s3": "inventory_2"}


def icon_font_css(names):
    """Material Symbols Rounded, subset to the icons used, embedded as a data URI (works offline).
    Falls back to the Google Fonts stylesheet if the subset can't be fetched."""
    import base64, re, urllib.request
    names = ",".join(sorted(set(names)))
    url = ("https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..48,500,0..1,0"
           f"&icon_names={names}&display=block")
    cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".icon-font-cache")
    try:
        ua = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"}
        css = urllib.request.urlopen(urllib.request.Request(url, headers=ua), timeout=10).read().decode()
        src = re.search(r"url\((https://[^)]+)\)", css).group(1)
        font = urllib.request.urlopen(urllib.request.Request(src, headers=ua), timeout=10).read()
        with open(cache, "wb") as f:
            f.write(names.encode() + b"\n" + font)
    except Exception:
        try:
            raw = open(cache, "rb").read()
            head, font = raw.split(b"\n", 1)
            if head.decode() != names:
                raise ValueError
        except Exception:
            return f'<link rel="stylesheet" href="{url}">'
    b64 = base64.b64encode(font).decode()
    return ('<style>@font-face{font-family:"Material Symbols Rounded";font-style:normal;font-weight:500;font-display:block;'
            f'src:url(data:font/woff2;base64,{b64}) format("woff2")}}</style>')


USED_ICONS = set(ICON.values()) | {"account_balance", "cloud_upload", "cloud_download", "widgets", "verified_user", "open_in_new", "check", "visibility_off"}


def ic(name, cls=""):
    USED_ICONS.add(name)
    return f'<span class="ms{(" " + cls) if cls else ""}" aria-hidden="true">{name}</span>'


COL = {"authority": "#1f4e9c", "provider": "#0f7b5a", "consumer": "#8a4b0f", "common": "#5b5b6b", "platform": "#5b5b6b"}


def svg():
    e = {x[0]: x for x in EP}
    out = [f'<svg viewBox="0 54 1170 {664 + DY}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Clickable overview of the local Simpl-Open lab">',
           '<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#c0392b"/></marker>'
           '<marker id="ag" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#333"/></marker></defs>']
    # participant frames
    for x, title, sub, key, icon in [(25, "Governance Authority", "namespace authority", "authority", "account_balance"),
                               (415, "Data Provider", "namespace provider · Local Data Provider", "provider", "cloud_upload"),
                               (805, "Consumer", "namespace consumer · Local Consumer", "consumer", "cloud_download")]:
        out.append(f'<rect x="{x}" y="140" width="340" height="{430 + DY}" rx="14" fill="{COL[key]}0d" stroke="{COL[key]}" stroke-width="2"/>')
        out.append(f'<text x="{x+14}" y="166" class="ic" style="font-size:22px" fill="{COL[key]}">{icon}</text>')
        out.append(f'<text x="{x+42}" y="162" class="h" fill="{COL[key]}">{title}</text>')
        out.append(f'<text x="{x+14}" y="176" class="s">{sub}</text>')
    out.append(f'<rect x="25" y="{615 + DY}" width="1120" height="{95 + BH - 50}" rx="14" fill="#5b5b6b0d" stroke="#5b5b6b" stroke-width="2"/>')
    out.append(f'<text x="39" y="{640 + DY}" class="ic" style="font-size:22px" fill="#5b5b6b">widgets</text><text x="67" y="{636 + DY}" class="h" fill="#5b5b6b">Common components</text><text x="258" y="{636 + DY}" class="s">namespace common · shared by all three agents</text>')
    out.append('<text x="370" y="92" class="s">Click a box: with the launcher it opens logged in as the user shown, otherwise in a new tab.</text>')
    out.append('<text x="370" y="108" class="s">*.simpl.test → simpl-dns (resolver) → 127.0.0.1:443 → ingress-nginx · local CA in your keychain</text>')
    # tier-2 gateways (in cluster only)
    for x, key, host in [(40, "authority", "tls.authority.authority"), (430, "provider", "tls.participant.provider"), (820, "consumer", "tls.participant.consumer")]:
        out.append(f'<rect x="{x}" y="{505 + DY}" width="310" height="50" rx="8" fill="#fff" stroke="#c0392b" stroke-width="2" stroke-dasharray="5 3"/>')
        out.append(f'<text x="{x+12}" y="{526 + DY}" class="b">Tier-2 gateway (mTLS)</text>'
                   f'<text x="{x+11}" y="{547 + DY}" class="ic" style="font-size:15px" fill="#c0392b">verified_user</text><text x="{x+30}" y="{544 + DY}" class="s">{host}.{D} · in cluster</text>')
    # tier-2 arrows
    out.append(f'<path d="M740 {530 + DY} H820" stroke="#c0392b" stroke-width="2.5" fill="none" marker-start="url(#ar)" marker-end="url(#ar)"/>')
    out.append(f'<path d="M430 {530 + DY} H350" stroke="#c0392b" stroke-width="2.5" fill="none" marker-end="url(#ar)"/>')
    out.append(f'<path d="M975 {555 + DY} V{588 + DY} H195 V{555 + DY}" stroke="#c0392b" stroke-width="2" fill="none" stroke-dasharray="6 4" marker-end="url(#ar)"/>')
    out.append(f'<text x="585" y="{604 + DY}" text-anchor="middle" class="r">Tier-2 mTLS: Provider ↔ Consumer (contract, transfer) · both → Authority (publish, search, ping) · certificates from the Authority CA (EJBCA)</text>')
    # boxes
    for i, (x, y, w, h) in BOX.items():
        _, area, name, url, what, user, _pk = e[i]
        st = STATUS.get(i, "")
        ok = st and st[0] in "23" or st in ("401", "403")
        dot = "#2e9d5b" if ok else ("#999" if not st else "#c0392b")
        inner = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" class="bx" stroke="{COL[area]}"/>'
                 f'<text x="{x+10}" y="{y+18}" class="b">{html.escape(name)}</text>'
                 f'<text x="{x+10}" y="{y+33}" class="pp">{html.escape(PURPOSE.get(i, ""))}</text>'
                 f'<text x="{x+9}" y="{y+52}" class="ic" style="font-size:15px" fill="{COL[area]}">{ICON.get(i, "open_in_new")}</text>'
                 f'<text x="{x+28}" y="{y+49}" class="s">{html.escape(user.split(",")[0])}</text>')
        if st:
            inner += f'<circle cx="{x+w-12}" cy="{y+12}" r="5" fill="{dot}"><title>HTTP {st}</title></circle>'
        if url.startswith("https://"):
            u0 = LOGINS[i][0]["user"] if LOGINS[i] else ""
            out.append(f'<a href="{html.escape(url)}" target="_blank" rel="noopener" data-id="{i}" data-user="{html.escape(u0)}"><title>{html.escape(what)}\n{html.escape(url)}</title><g class="lk">{inner}</g></a>')
        else:
            out.append(f'<g><title>{html.escape(what)}\n{html.escape(url)}</title>{inner}</g>')
    out.append('</svg>')
    return "\n".join(out)


# ---------------------------------------------------------------- page
def pw_cell(key, with_pw):
    if not key:
        return '<td class="m">–</td>'
    if not with_pw:
        return '<td class="m muted">in DEMO-STAND-CREDENTIALS.html</td>'
    v = PW.get(key) or ""
    if not v:
        return '<td class="m muted">not found</td>'
    return f'<td class="m"><span class="pw">{html.escape(v)}</span> <button class="cp" data-v="{html.escape(v)}" title="copy">{ic("content_copy")}</button></td>'


N_LOGINS = len({u.strip() for e in EP if e[6] for u in e[5].split(",") if u.strip()})


def page(with_pw):
    doc = _page(with_pw)
    return doc.replace("@@ICONFONT@@", icon_font_css(USED_ICONS), 1)


def _page(with_pw):
    now = datetime.datetime.now().strftime("%d %b %Y, %H:%M")
    answered = sum(1 for s in STATUS.values() if s and s != "000")
    probed = sum(1 for s in STATUS.values() if s)
    rows = []
    for area_key, title in [("platform", "Platform"), ("authority", "Governance Authority"), ("provider", "Data Provider"),
                            ("consumer", "Consumer"), ("common", "Common components")]:
        rows.append(f'<tr class="grp"><td colspan="6" style="border-left:6px solid {COL[area_key]}">{title}</td></tr>')
        for i, area, name, url, what, user, pk in EP:
            if area != area_key:
                continue
            st = STATUS.get(i, "")
            link = f'<a href="{html.escape(url)}" target="_blank" rel="noopener">{html.escape(url.replace("https://", ""))}</a>' if url.startswith("https://") else f'<code>{html.escape(url)}</code>'
            badge = f'<span class="st s{st[:1]}">{st}</span>' if st else ""
            btns = "".join(f'<button class="go" data-id="{i}" data-user="{html.escape(u["user"])}">{ic("login")} {html.escape(u["user"] if kind(i, pk) != "openbao" else "root token")}</button> '
                           for u in LOGINS[i]) if with_pw else ""
            rows.append(f'<tr><td><b>{html.escape(name)}</b>{"<div class=pu>" + html.escape(PURPOSE[i]) + "</div>" if i in PURPOSE else ""}<div class="muted">{html.escape(what)}</div></td><td>{link} {badge}</td>'
                        f'<td class="m">{html.escape(user).replace(", ", "<br>")}</td>{pw_cell(pk, with_pw)}'
                        + (f'<td class="noprint">{btns}</td>' if with_pw else '') + '</tr>')
    urows = "".join(f'<tr><td>{html.escape(r)}</td><td class="m">{html.escape(u)}</td><td>{html.escape(ro)}</td><td>{html.escape(f)}</td></tr>' for r, u, ro, f in USERS)
    demo_pw = (f'<span class="pw">{html.escape(PW["demo"])}</span> <button class="cp" data-v="{html.escape(PW["demo"])}" title="copy">{ic("content_copy")}</button>'
               if with_pw and PW["demo"] else '<i>see DEMO-STAND-CREDENTIALS.html or <code>pbcopy &lt; local-lab/.demo-user-password</code></i>')
    gitea = ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
@@ICONFONT@@
<title>Simpl-Open local lab · one-click overview{' · credentials' if with_pw else ''}</title>
<style>
:root{{--ink:#1d1d24;--mute:#6b6b78;--line:#e3e3ea}}
*{{box-sizing:border-box}} body{{font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;color:var(--ink);margin:0;background:#f7f7fa}}
main{{max-width:1500px;margin:0 auto;padding:8px 28px 60px}} main::after{{content:"";display:block;height:62vh}}
.screen{{height:100vh;display:flex;flex-direction:column}}
html{{scroll-behavior:smooth}} body{{padding-right:62px}} [data-toc]{{scroll-margin-top:14px}}
#toc{{position:fixed;right:10px;top:50%;transform:translateY(-50%);z-index:20;display:flex;flex-direction:column;gap:3px;padding:7px;background:#fffffff2;border:1px solid var(--line);border-radius:16px;box-shadow:0 6px 24px #1d1d2414;backdrop-filter:blur(6px)}}
#toc a{{display:flex;align-items:center;gap:9px;padding:7px 8px;border-radius:10px;color:#6b6b78;text-decoration:none;font:600 13px -apple-system,BlinkMacSystemFont,sans-serif;white-space:nowrap;position:relative;z-index:1;transition:background .2s,color .2s}}
#toc a .ms{{font-size:21px}} #toc a span:not(.ms){{display:none}} #toc:hover a span:not(.ms),#toc:focus-within a span:not(.ms){{display:inline}}
@media (min-width:2200px){{body{{padding-right:var(--tocw,232px)}} #toc a span:not(.ms){{display:inline}} #toc{{min-width:200px}}}} #toc a:hover{{background:#eef3ff;color:#1f4e9c}} #toc a.on{{background:#1f4e9c;color:#fff}} #toc a.on .ms{{font-variation-settings:"FILL" 1,"wght" 500,"opsz" 20}}
#toc .bar2{{position:absolute;left:3px;top:12px;bottom:12px;width:3px;border-radius:2px;background:#e8e8ef}} #toc .bar2 b{{position:absolute;left:0;top:0;width:100%;border-radius:2px;background:#2e9d5b;height:0;transition:height .15s}}
.bar{{display:flex;align-items:center;justify-content:space-between;gap:10px 18px;padding:10px 22px;background:#fff;border-bottom:1px solid var(--line);flex-wrap:wrap}}
@media (max-width:1760px){{.bl{{display:none}} .acts button{{padding:4px 7px}}}} .bar h1{{font-size:21px;margin:0}} .bar .muted{{font-size:12px}} .acts{{display:flex;align-items:center;gap:6px;flex-wrap:wrap}} .acts .hl{{padding:4px 10px}}
.hero{{flex:1;min-height:0;display:grid;grid-template-columns:minmax(0,1fr) clamp(250px,19vw,340px);gap:16px;padding:14px 22px 16px}}
.dia{{min-height:0;min-width:0;container-type:size;display:flex;align-items:center;justify-content:center}} .dia svg{{width:min(100cqw,calc(100cqh * 1170 / 742));height:auto}}
.side{{display:flex;flex-direction:column;gap:12px;justify-content:center;min-height:0;overflow:auto}}
.sg h3,.why h3{{margin:0 0 10px;font-size:15px;color:#1f4e9c;line-height:1.25}} .sg h3 .ms{{margin-right:6px}}
.kp{{display:grid;grid-template-columns:1fr 1fr;gap:8px}} .kp div{{background:#f4f6fb;border-radius:10px;padding:8px 10px}} .kp b{{display:block;font-size:clamp(17px,1.35vw,24px);color:#1f4e9c}} .kp span{{font-size:12px;color:var(--mute);line-height:1.2;display:block}}
.lg{{font-size:12.5px;display:grid;gap:5px}} .dt{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:7px;vertical-align:-1px}} .dt.g{{background:#2e9d5b}} .dt.r{{background:#c0392b}} .dt.d{{border:2px dashed #c0392b;border-radius:3px}}
@media (max-aspect-ratio:17/10){{.hero{{grid-template-columns:1fr;grid-template-rows:minmax(0,1fr) auto}} .side{{flex-direction:row;overflow:visible}} .side .card{{flex:1}} .sg h3{{margin-bottom:6px}} .kp{{grid-template-columns:repeat(4,1fr);gap:6px}} .kp div{{padding:5px 8px}} .kp b{{font-size:18px}} .lg{{flex:.7!important;align-content:center}}}}
@media (max-width:1100px),(max-height:620px){{.screen{{height:auto}} .hero{{grid-template-columns:1fr;grid-template-rows:auto}} .dia{{container-type:normal}} .dia svg{{width:100%}} .side{{flex-direction:column}}}}
h1{{font-size:26px;margin:0 0 4px}} h2{{font-size:19px;margin:30px 0 10px}} .muted{{color:var(--mute);font-size:13px}}
.top{{display:flex;justify-content:space-between;align-items:flex-start;gap:16px;flex-wrap:wrap}}
.card{{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 16px}}
svg{{width:100%;height:auto;background:#fff;border:1px solid var(--line);border-radius:14px}}
svg .h{{font:700 17px sans-serif}} svg .b{{font:600 13.5px sans-serif;fill:#1d1d24}} svg .s{{font:11.5px sans-serif;fill:#6b6b78}} svg .r{{font:600 11.5px sans-serif;fill:#c0392b}} svg .pp{{font:11px sans-serif;fill:#3d3d48}} .pu{{font-size:13.5px;color:#1f4e9c;margin:1px 0 2px}} .why{{border-left:4px solid #c8102e}} .why p{{margin:2px 0 8px;font-size:13px;line-height:1.35}} #pw + table td:first-child{{min-width:230px}}
svg .bx{{fill:#fff;stroke-width:1.6}} svg a .lk:hover .bx{{fill:#eef3ff;stroke-width:2.6}} svg a{{cursor:pointer}}
table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:14px;overflow:hidden}}
td,th{{padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top;text-align:left}} th{{background:#f0f0f5;font-size:13px}}
tr.grp td{{background:#f4f4f8;font-weight:700}} .m,code{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px}}
.pw{{background:#fff6d6;padding:1px 5px;border-radius:5px;word-break:break-all}} .cp{{font-size:11px;border:1px solid #ccc;background:#fff;border-radius:6px;cursor:pointer}}
.st{{font:600 11px sans-serif;padding:1px 6px;border-radius:9px;background:#e6f4ea;color:#1e7b45}} .st.s4{{background:#fff1d6;color:#8a5a00}} .st.s5,.st.s0{{background:#fde2e1;color:#a32020}}
.go{{font:600 12px sans-serif;border:1px solid #1f4e9c;color:#1f4e9c;background:#fff;border-radius:7px;padding:3px 8px;margin:1px 0;cursor:pointer;white-space:nowrap}} .go:hover{{background:#eef3ff}} .go.busy{{opacity:.5}} .go.done{{border-color:#2e9d5b;color:#1e7b45}} .go.err{{border-color:#c0392b;color:#a32020}}
#lb{{padding:4px 10px;border-radius:999px;font-size:12.5px;margin-right:4px}} #lb.on{{background:#e6f4ea;border:1px solid #b7dfc3}} #lb.off{{background:#fff1d6;border:1px solid #f0d49a}}
.hidepw .pw{{filter:blur(5px)}} .hidepw .pw:hover{{filter:none}}
.hl{{display:inline-block;font:600 13px sans-serif;background:#1f4e9c;color:#fff;text-decoration:none;padding:5px 11px;border-radius:8px}} .hl+.hl{{background:#fff;color:#1f4e9c;border:1px solid #1f4e9c}}
.ms{{font-family:"Material Symbols Rounded";font-weight:500;font-style:normal;font-size:1.25em;line-height:1;vertical-align:-.22em;display:inline-block;font-feature-settings:"liga";-webkit-font-smoothing:antialiased;font-variation-settings:"FILL" 0,"wght" 500,"opsz" 20}}
.ms.f{{font-variation-settings:"FILL" 1,"wght" 500,"opsz" 20}} h2 .ms{{color:#1f4e9c;margin-right:6px;font-size:1.15em}} td b .ms{{color:#1f4e9c;margin-right:4px}}
svg .ic{{font-family:"Material Symbols Rounded";font-size:20px;font-feature-settings:"liga";font-variation-settings:"FILL" 0,"wght" 500,"opsz" 20}}
button{{font:600 12px sans-serif;border:1px solid #ccc;background:#fff;border-radius:7px;padding:4px 9px;cursor:pointer}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:12px}} @media(max-width:860px){{.two{{grid-template-columns:1fr}}}}
.goal h3{{margin:0 0 6px;font-size:16.5px;color:#1f4e9c}} .goal h3 .ms{{margin-right:6px}} .goal ul{{margin:8px 0;padding-left:20px}} .goal li{{margin:3px 0}} .goal p{{margin:0}}
ol li{{margin:4px 0}} a{{color:#1f4e9c}}
@media print{{body{{background:#fff}} .noprint{{display:none}} main{{padding:0}} h2{{break-after:avoid}} table,svg{{break-inside:avoid}}}}
</style></head><body class="hidepw">
<nav id="toc" class="noprint" aria-label="Contents"><i class="bar2"><b></b></i><a href="#overview" data-for="overview" title="Overview">{ic("hub")}<span>Overview</span></a><a href="#pw" data-for="pw" title="Endpoints and passwords">{ic("key")}<span>Endpoints and passwords</span></a><a href="#done" data-for="done" title="What we did">{ic("task_alt")}<span>What we did</span></a><a href="#users" data-for="users" title="Demo users">{ic("group")}<span>Demo users</span></a><a href="#flow" data-for="flow" title="Demo flow">{ic("play_circle")}<span>Demo flow</span></a><a href="#fix" data-for="fix" title="If something is off">{ic("build")}<span>If something is off</span></a></nav>
<div class="screen" id="overview" data-toc>
<header class="bar"><div class="ttl"><h1>Simpl-Open 4.1 · local lab · one-click overview</h1>
<div class="muted">kind cluster <code>kind-simpl</code> on this Mac · <code>*.{D}</code> · generated {now} · {answered}/{probed} endpoints answered{' · <b>test passwords: do not share</b>' if with_pw else ' · passwords left out'}</div></div>
<div class="acts noprint">{'<span id="lb"></span>' if with_pw else ''}<a class="hl" href="https://ma3u.github.io/simpl-installation-guide/" target="_blank">{ic("slideshow")} Presentation</a><a class="hl" href="#done">{ic("task_alt")} What we did</a>{'<button id="rf" title="Read the passwords of the current deployment again">' + ic("refresh") + '<span class="bl"> refresh passwords</span></button><button id="pwt" title="Passwords are blurred; hover over one to see it">' + ic("visibility") + '<span class="bl"> show passwords</span></button>' if with_pw else ''}<button id="fs" title="Full screen (key F)">{ic("fullscreen")}<span class="bl"> full screen</span></button></div></header>
<section class="hero"><div class="dia">{svg()}</div>
<aside class="side">
<div class="card why"><h3>{ic("lightbulb")}Why this page</h3><p>Too many endpoints, logins and passwords to keep in your head, new with every deployment. Here: what each component is for, and one click opens it, logged in.</p>
<div class="kp"><div><b>{len(EP)}</b><span>endpoints</span></div><div><b>{N_LOGINS}</b><span>different logins</span></div><div><b>{sum(1 for v in PW.values() if v)}</b><span>passwords, new per deployment</span></div><div><b>1</b><span>click to a logged-in page</span></div></div></div>
<div class="card sg"><h3>{ic("laptop_mac")}A better developer experience on the Mac</h3>
<div class="kp"><div><b>−24 %</b><span>memory vs upstream</span></div><div><b>6.5 min</b><span>restart, all pods ready</span></div><div><b>≈1 min</b><span>all 335 tests</span></div><div><b>22 GiB</b><span>four agents + data exchange</span></div></div></div>
<div class="card sg"><h3>{ic("cloud")}STACKIT: a second, German cloud</h3>
<div class="kp"><div><b>53 min</b><span>empty project → onboarded</span></div><div><b>111</b><span>pods on 3 nodes</span></div><div><b>32</b><span>public endpoints</span></div><div><b>€1.55/h</b><span>while running</span></div></div></div>
<div class="card lg"><div><i class="dt g"></i>answered (200, login redirect, 401/403)</div><div><i class="dt r"></i>no answer at generation time</div><div><i class="dt d"></i>dashed: only reachable inside the cluster</div><div class="muted">Passwords, demo users and the demo flow: scroll down {ic("south")}</div></div>
</aside></section>
</div>
<main>
<h2 id="pw" data-toc>{ic("key")}Endpoints, users and passwords</h2>
<table><tr><th>Component</th><th>URL</th><th>User</th><th>Password / token</th>{'<th class="noprint">Log in automatically</th>' if with_pw else ''}</tr>{''.join(rows)}</table>
<p class="muted">Kafka (TLS passthrough): kafka-bootstrap.common.{D}:443, SCRAM users in OpenBao <code>simpl/common-kafka-credentials</code>{gitea}.</p>


<h2 id="done" data-toc>{ic("task_alt")}What we did with Simpl-Open 4.1</h2>
<div class="two">
<div class="card goal"><h3>{ic("laptop_mac")}A better developer experience on the Mac</h3>
<p class="muted">The whole data space (Governance Authority, Data Provider, Consumer, Common components) on one MacBook, with Apple Silicon. Upstream it doesn't fit on a laptop: pods are refused and EJBCA sizes itself to 15.7 GiB heap.</p>
<ul>
<li><b>−24 % memory</b> for the same components (18.6 → 14.2 GiB); all four agents with data exchange in <b>22 GiB</b></li>
<li>native <b>arm64</b> images instead of emulation: JVMs −27 % memory, start 2× faster</li>
<li><b>restart in 6.5 min</b> to 90 ready pods (Keycloak 45.8 → 4.6 s, OpenBao unseal 163 → 25 s, EJBCA init 7 min → 11 s)</li>
<li><b>full test in about 1 min</b>: Bruno 167 requests, 335 tests; one-click logins for every user</li>
</ul>
<a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/performance-tuning.md" target="_blank">All measurements</a> · <a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/single-path-guide.md" target="_blank">Single-path guide</a></div>
<div class="card goal"><h3>{ic("cloud")}STACKIT: a second, German cloud provider</h3>
<p class="muted">Besides OVHcloud (the official target), the same agent manifests run on STACKIT Kubernetes Engine, the sovereign cloud of the Schwarz Group. Only the domain, the certificate issuer and five platform details change.</p>
<ul>
<li><b>53 min</b> from an empty STACKIT project to onboarded participants (about 40 min when repeated)</li>
<li>3 × 8 vCPU / 32 GB (amd64), 111 pods, 32 public endpoints with Let's Encrypt</li>
<li>data exchange end to end: publish → find → contract → S3 transfer; all Bruno tests green</li>
<li>about <b>€1.55 per hour</b> while running; torn down after each test</li>
</ul>
<a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/multi-cloud-stackit.md" target="_blank">STACKIT plan and result</a> · <a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/stackit/README.md" target="_blank">Install log</a></div>
</div>
<div class="card goal why" style="margin-bottom:12px"><h3>{ic("lightbulb")}Why we built this one-click overview</h3>
<p class="muted">Not for a demo stand: we needed it ourselves. After each deployment we kept looking up the same things, and that took longer than the task itself.</p>
<ul>
<li><b>{len(EP)} endpoints</b> on four agents, each with its own address</li>
<li><b>{N_LOGINS} different logins</b>: a Keycloak realm per agent, admins, tokens, basic auth</li>
<li><b>{sum(1 for v in PW.values() if v)} passwords and tokens</b>, new with every deployment</li>
<li><b>{sum(1 for k in PURPOSE if not k.endswith("-api"))} components</b> whose purpose is not clear from their names</li>
</ul>
<p>So this page reads the passwords from the cluster after each deployment, says in 3–5 words what each component is for and who logs in, and <b>one click opens any component, already logged in</b>.</p></div>
<div class="card" style="margin-bottom:12px"><b>Presentation:</b> <a href="https://ma3u.github.io/simpl-installation-guide/" target="_blank">ma3u.github.io/simpl-installation-guide</a> (narrated, about 7 min) ·
<b>Repository:</b> <a href="https://github.com/ma3u/simpl-installation-guide" target="_blank">github.com/ma3u/simpl-installation-guide</a> ·
<b>Contribution plan:</b> <a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/contribution-plan.md" target="_blank">status of every contribution</a></div>
<table><tr><th>Topic</th><th>What we did</th><th>Read more</th><th>Upstream (code.europa.eu)</th></tr>
<tr><td><b>{ic("rocket_launch")}Install end to end</b></td><td>Simpl-Open 4.1 with all three agents (Governance Authority, Data Provider, Consumer) on a MacBook (kind) and on STACKIT, the German sovereign cloud: 53 min from an empty project to onboarded participants.</td>
<td><a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/single-path-guide.md" target="_blank">Single-path guide</a><br><a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/multi-cloud-stackit.md" target="_blank">STACKIT</a><br><a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/performance-tuning.md" target="_blank">Laptop tuning</a></td>
<td>Merge request 1 (guide fixes, local evaluation profile) prepared; waits for access to the community fork.</td></tr>
<tr><td><b>{ic("bug_report")}Findings</b></td><td>58 findings from the installation (L1–L58): amd64-only images, Bitnami charts, missing CA/truststore options, guide errors, and more.</td>
<td><a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/installation-findings.md" target="_blank">Installation findings</a></td>
<td><a href="https://github.com/ma3u/simpl-installation-guide/issues?q=label%3Asimpl-4.1" target="_blank">28 issues on our GitHub repo</a> (#94–#121, 3 of them security); not on code.europa.eu yet: how to report them is being agreed with the Simpl team.</td></tr>
<tr><td><b>{ic("swap_horiz")}Data exchange</b></td><td>Publish an offer → find it in the catalogue → agree a contract → transfer the file between the S3 buckets, end to end. Needed two fixes: a VC issuer signing identity (L51) and the catalogue ontology (L52).</td>
<td><a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/testing.md" target="_blank">Testing</a></td>
<td>To agree with the Simpl team (strategic cooperation).</td></tr>
<tr><td><b>{ic("fact_check")}Tests</b></td><td>Bruno collection with 335 tests over 12 folders: onboarding, trust (tier-2 mTLS), refusals, data exchange, users and roles, attributes, credentials, consent and quality. Today: 166/166 in the Bruno app, 167/167 on the command line.</td>
<td><a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/testing.md" target="_blank">Test levels and reports</a></td>
<td>Whether it fits <code>simpl-test-automation</code> is open.</td></tr>
<tr><td><b>{ic("security")}Image vulnerabilities</b></td><td>Trivy scan of all release images: 700 critical findings in 81 images, 69 % of them with a fix available.</td>
<td><a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/security-scanning.md" target="_blank">Security scanning</a></td>
<td>Merge request 2 (scan job and report) prepared; waits for community-fork access.</td></tr>
<tr><td><b>{ic("encrypted")}Cryptography and post-quantum</b></td><td>Cryptography bill of materials (CBOM) measured from the live lab. Java 25 in the tier-2 gateway turns on hybrid ML-KEM key exchange between participants (0 of 34 → 48 of 53 hybrid handshakes, all tests green), plus a migration roadmap to 2035.</td>
<td><a href="https://ma3u.github.io/simpl-installation-guide/cbom-dashboard.html" target="_blank">CBOM dashboard</a><br><a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/local-lab/security/PQC-ROADMAP.md" target="_blank">Post-quantum roadmap</a><br><a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/local-lab/security/PQC-TIER2-JDK25.md" target="_blank">JDK 25 test</a></td>
<td>Issue <a href="https://code.europa.eu/simpl/simpl-open/security/access-control-and-trust/supporting-security-services/gateway/tier-2-gateway/-/issues/2" target="_blank">tier-2-gateway#2</a> filed 9 Dec; mirror issue <a href="https://github.com/ma3u/simpl-installation-guide/issues/85" target="_blank">#85</a>.</td></tr>
<tr><td><b>{ic("groups")}Hackathon Brussels (4.0)</b></td><td>On 9 Dec, Team 1 installed Simpl-Open 4.0 on OVHcloud with the Ansible runbook and ran the same tests, plus load tests and Kibana dashboards.</td>
<td><a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/ovh-r4.0-findings.md" target="_blank">OVH findings</a><br><a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/fixes/README.md" target="_blank">Four fixes</a></td>
<td><a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/ovh-r4.0-findings.md#7-gitlab-issues-and-fixes" target="_blank">18 issues filed</a> (4 confidential), 8 comments with fixes as diffs.</td></tr>
</table>

<h2 id="users" data-toc>{ic("group")}Demo users</h2>
<div class="card">All demo users of all three agents share <b>one test password</b>: {demo_pw}<br>
<span class="muted">Each agent has its own Keycloak: log in at the agent whose page you open (Provider pages → Provider realm). With the launcher every user gets its own Chrome window (badge bottom left), so several users of one agent can be logged in side by side.</span></div>
<p></p><table><tr><th>Agent · realm</th><th>User</th><th>Roles</th><th>Use it for</th></tr>{urows}</table>

<h2 id="flow" data-toc>{ic("play_circle")}Demo flow (about 10 minutes)</h2>
<ol>
<li><b>Trust:</b> Authority → <a href="https://{A}/identity-provider/onboarding-requests" target="_blank">Onboarding requests</a> as <code>m.t</code> (NOTARY): both requests APPROVED; <a href="https://{A}/identity-provider" target="_blank">Participants</a> as <code>m.m</code>: both participants with active credentials.</li>
<li><b>Identity:</b> Provider → <a href="https://{P}/participant-utility" target="_blank">Participant utility</a> as <code>t.w</code>: echo says CONNECTED as DATA_PROVIDER (tier-2 mTLS with a certificate of the Authority CA).</li>
<li><b>Publish:</b> Provider → <a href="https://sd-ui.provider.{D}/" target="_blank">SD wizard</a> as <code>provider.user</code>: create a data offer and publish it to the federated catalogue.</li>
<li><b>Find:</b> Consumer → <a href="https://catalogue-ui.consumer.{D}/" target="_blank">Catalogue</a> as <code>m.b</code>: search the offer.</li>
<li><b>Contract and transfer:</b> from the offer, negotiate the contract; the EDC connectors move the file from the Provider's to the Consumer's S3 bucket.</li>
<li><b>Proof:</b> run the Bruno collection <b>SIMPL</b> with environment <b>simpl-local</b> (Runner, all folders), or <code>tests/run-all.sh</code>.</li>
</ol>

<h2 id="fix" data-toc>{ic("build")}If something is off</h2>
<ul>
<li>Tier-2 calls fail or the echo is not CONNECTED: wait for the CA, <code>curl https://authority.be.authority.{D}/ca/OnBoardingCA</code> must answer 200 (3–5 min after a restart).</li>
<li>Login stays on the SIMPL spinner: <code>kubectl --context kind-simpl -n authority rollout restart deploy/authentication-provider-be</code> (once OpenBao answers).</li>
<li>All endpoints at once: <code>local-lab/check-endpoints.sh</code>. Memory: <code>kubectl --context kind-simpl top node</code> (keep under ~22 GiB).</li>
<li>Data services back to the memory-saving default after the demo: <code>local-lab/22-pause-data-services.sh pause</code>.</li>
</ul>
<p class="muted">Regenerate this page: <code>local-lab/demo-stand.py</code>. Test environment only.</p>
</main>
<script>
const viaLauncher = location.protocol.startsWith('http');
const lb = document.getElementById('lb');
if (lb) {{ lb.className = viaLauncher ? 'on' : 'off';
  lb.title = viaLauncher ? 'Click a box or a login button: Chrome opens the page logged in as that user, one window per user.' : 'Opened as a file. Start local-lab/demo-launcher.mjs and open http://127.0.0.1:18899'; lb.innerHTML = viaLauncher ? '<b>Auto-login on</b>'
    : '<b>Auto-login off</b>: start <code>demo-launcher.mjs</code>'; }}
async function go(id, user, el) {{
  el && el.classList.add('busy');
  try {{ const r = await (await fetch(`/open?id=${{encodeURIComponent(id)}}&user=${{encodeURIComponent(user)}}`)).json();
    el && el.classList.add(r.ok ? 'done' : 'err'); if (!r.ok) alert(r.error); }}
  catch (e) {{ el && el.classList.add('err'); alert('launcher not reachable: ' + e); }}
  finally {{ el && el.classList.remove('busy'); }}
}}
if (viaLauncher) {{
  document.querySelectorAll('button.go').forEach(b => b.onclick = () => go(b.dataset.id, b.dataset.user, b));
  document.querySelectorAll('svg a[data-id]').forEach(a => a.addEventListener('click', ev => {{ if (!a.dataset.user) return; ev.preventDefault(); go(a.dataset.id, a.dataset.user, null); }}));
}} else document.querySelectorAll('button.go').forEach(b => b.onclick = () => alert('Start the launcher (local-lab/demo-launcher.mjs) and open http://127.0.0.1:18899'));
const pwt=document.getElementById('pwt'); if (pwt) pwt.onclick=()=>{{ const hid=document.body.classList.toggle('hidepw'); pwt.firstChild.textContent=hid?'visibility':'visibility_off'; pwt.lastChild.textContent=hid?' show passwords':' blur passwords'; }};
const fs=document.getElementById('fs'); const fsT=()=>{{ document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(); }}; if (fs) fs.onclick=fsT; addEventListener('keydown', ev=>{{ if ((ev.key==='f'||ev.key==='F') && !ev.metaKey && !ev.ctrlKey && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) fsT(); }});
const tocA=[...document.querySelectorAll('#toc a')], tocS=[...document.querySelectorAll('[data-toc]')], tocBar=document.querySelector('#toc .bar2 b');
let tocLock=null; tocA.forEach(l=>l.addEventListener('click',()=>{{ tocLock=l.dataset.for; setTimeout(spy,0); }})); ['wheel','touchmove','keydown'].forEach(e=>addEventListener(e,()=>{{ tocLock=null; }},{{passive:true}}));
function spy(){{ let cur=tocS[0]; for (const el of tocS) if (el.getBoundingClientRect().top < innerHeight*.2) cur=el;
  const max=document.documentElement.scrollHeight-innerHeight; if (tocLock) cur=document.getElementById(tocLock) || cur;
  tocA.forEach(l=>l.classList.toggle('on', l.dataset.for===cur.id)); if (tocBar) tocBar.style.height=(max>0? Math.min(100,scrollY/max*100):0)+'%'; }}
addEventListener('scroll', spy, {{passive:true}}); addEventListener('resize', spy); spy();
const rf=document.getElementById('rf'); if (rf) rf.onclick=async()=>{{ if (location.protocol!=='http:') return alert('Start the launcher (local-lab/demo-launcher.mjs) and open http://127.0.0.1:18899'); rf.disabled=true; rf.lastChild.textContent=' reading the cluster…'; try {{ const r=await (await fetch('/refresh')).json(); if (!r.ok) throw new Error(r.error); location.reload(); }} catch(e) {{ alert(e.message); rf.disabled=false; rf.lastChild.textContent=' refresh passwords'; }} }};
document.querySelectorAll('.cp').forEach(b=>b.onclick=()=>{{navigator.clipboard.writeText(b.dataset.v);b.firstChild.textContent='check';setTimeout(()=>b.firstChild.textContent='content_copy',1200)}})</script>
</body></html>"""


(HERE / "DEMO-STAND.html").write_text(page(False))
cred = HERE / "DEMO-STAND-CREDENTIALS.html"
old = os.umask(0o077)
cred.write_text(page(True))
(HERE / "DEMO-STAND-CREDENTIALS.json").write_text(json.dumps({"endpoints": ENDPOINTS, "passwords": PW}, indent=1))
os.umask(old)
(HERE / "DEMO-STAND-CREDENTIALS.json").chmod(0o600)
cred.chmod(0o600)
missing = [k_ for k_, v in PW.items() if not v]
print(f"wrote {HERE/'DEMO-STAND.html'}")
print(f"wrote {cred} (mode 600)")
print(f"endpoints answering: {sum(1 for s in STATUS.values() if s and s != '000')}/{sum(1 for s in STATUS.values() if s)}"
      + (f"; passwords not found: {', '.join(missing)}" if missing else "; all passwords found"))
for i, s in STATUS.items():
    if s and s[0] not in "23" and s not in ("401", "403"):
        print(f"  no good answer: {i} {s}")
