#!/usr/bin/env python3
"""Generates the SIMPL 4.0 Bruno collection (OpenCollection YAML): python3 tools/generate.py .

Derived from the SIMPL 4.1 collection (../SIMPL/tools/generate.py) for Simpl-Open R4.0 as installed at the
Brussels hackathon (OVH cluster dev01: authority01, dataprovider01, consumer01). Adds the load folders
12-Load-data-exchange and 13-Load-catalogue-search, which load/run-load.sh runs in parallel inside the cluster.

Simpl-Open 4.0: Governance Authority, Data Provider and Consumer agents, IAA components
(Keycloak, tier-1 gateway, onboarding, identity provider, authentication provider, security attributes
provider) and tier-2 mTLS. Not to be mixed up with the Tractus-X collections: different components,
different APIs, different versions.
"""
import glob
import inspect
import re
import os
import sys
import textwrap

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
WRITTEN = set()


class out:
    def __init__(self, path):
        self.path, self.parts = path, []

    def __enter__(self):
        return self

    def write(self, text):
        self.parts.append(text)

    def __exit__(self, *exc):
        text = "".join(self.parts)
        WRITTEN.add(os.path.abspath(self.path))
        try:
            with open(self.path) as f:
                if f.read() == text:
                    return
        except FileNotFoundError:
            pass
        with open(self.path, "w") as f:
            f.write(text)


def sweep():
    for path in glob.glob(os.path.join(OUT, "[0-9][0-9]-*", "*.yml")):
        if os.path.abspath(path) not in WRITTEN:
            os.remove(path)
    for d in glob.glob(os.path.join(OUT, "[0-9][0-9]-*")):
        if os.path.isdir(d) and not os.listdir(d):
            os.rmdir(d)


def block(text, indent):
    text = textwrap.dedent(text).strip("\n")
    return "\n".join((" " * indent + line) if line else "" for line in text.split("\n"))


FOLDER_TAGS = {"00-Preflight": ["smoke"], "01-Tokens": ["login"], "02-Governance-Authority": ["authority"],
               "03-Applicant": ["applicant"], "04-Trust": ["tier2"], "05-Refusals": [],
               "06-Data-exchange": ["dataexchange"], "07-Users-and-roles": ["management"],
               "08-Identity-attributes": ["management"], "09-Credentials": ["credentials"],
               "10-Catalogue-and-contract-negative": ["dataexchange"], "11-Consent-and-quality": [],
               "12-Load-data-exchange": ["load", "dataexchange"], "13-Load-catalogue-search": ["load", "dataexchange"]}
COMPONENTS = [("/auth/realms", ["keycloak"]), ("/onboardingManagementApi", ["onboarding"]),
              ("/onboardingApplicantApi", ["onboarding"]), ("/sapApi", ["security-attributes"]),
              ("/identityManagementApi", ["identity-provider"]), ("/identityApplicantApi", ["identity-provider"]),
              ("/authApi", ["authentication-provider"]), ("/userApi", ["users-roles"]),
              ("/fc/", ["federated-catalogue"]), ("/sdtooling-api", ["sd-tooling"]), ("/xfsc-advsearch-be", ["catalogue-search"]),
              ("/contract-consumption", ["contract", "edc"]), ("/consentManagementApi", ["consent-management"]),
              ("{{quality_scoring}}", ["quality-scoring"]), ("cert_url}}", ["authentication-provider"])]


def tags_for(folder, url, negative=False, smoke=False):
    tags = list(FOLDER_TAGS.get(folder, []))
    if smoke:
        tags.append("smoke")
    tags.append("negative" if folder == "05-Refusals" or negative else "positive")
    for part, comps in COMPONENTS:
        if part in url:
            tags += comps
    return list(dict.fromkeys(tags))


def request(folder, seq, name, method, url, *, bearer=None, headers=(), body=None, text=None, form=None, before=None,
            after=None, tests=None, docs="", multipart=None, negative=False, smoke=False):
    lines = ["info:", f"  name: {seq:02d}-{name}", "  type: http", f"  seq: {seq}", "  tags:"]
    lines += [f"    - {tag}" for tag in tags_for(folder, url, negative, smoke)]
    lines += ["", "http:", f"  method: {method}", f'  url: "{url}"']
    if headers:
        lines.append("  headers:")
        for k, v in headers:
            lines += [f"    - name: {k}", f'      value: "{v}"']
    if bearer:
        lines += ["  auth:", "    type: bearer", f'    token: "{bearer}"']
    else:
        lines += ["  auth:", "    type: none"]
    if body is not None:
        lines += ["  body:", "    type: json", "    data: |-", block(body, 6)]
    if text is not None:
        lines += ["  body:", "    type: text", "    data: |-", block(text, 6)]
    if multipart is not None:  # [(name, "text"|"file", value)]; a file value is a path relative to the collection
        lines += ["  body:", "    type: multipart-form", "    data:"]
        for k, kind, v in multipart:
            lines += [f"      - name: {k}", f"        type: {kind}"]
            lines += ["        value:", f'          - "{v}"'] if kind == "file" else [f'        value: "{v}"']
    if form is not None:
        lines += ["  body:", "    type: form-urlencoded", "    data:"]
        for k, v in form:
            lines += [f"      - name: {k}", f'        value: "{v}"']
    scripts = [("before-request", before), ("after-response", after), ("tests", tests)]
    if any(code for _, code in scripts):
        lines += ["", "runtime:", "  scripts:"]
        for kind, code in scripts:
            if code:
                lines += [f"    - type: {kind}", "      code: |-", block(code, 8)]
    lines += ["", "settings:", "  encodeUrl: false", "  timeout: 0", "  followRedirects: true", "  maxRedirects: 5", ""]
    src = " ".join(str(x) for x in (url, bearer, body, text, form, headers, multipart, before, after, tests))
    REQUESTS.append(dict(folder=folder, seq=seq, name=name, method=method, lines=lines, docs=docs, negative=negative,
                         bearer=bearer, tests=tests or "", token=("openid-connect/token" in url),
                         uses=sorted(set(re.findall(r"\{\{(\w+)\}\}", src)) | set(re.findall(r'bru\.getVar\("(\w+)"', src))),
                         sets=sorted(set(re.findall(r'bru\.setVar\("(\w+)"', src)))))


REQUESTS = []


def _step(r):
    return f"`{r['folder']}` › **{r['seq']:02d}-{r['name']}**"


def write_requests():
    """Completes every request's Docs tab (Before / Why / Expected result / If it fails / Next) and writes it."""
    setter = {}
    for r in REQUESTS:
        for v in r["sets"]:
            setter.setdefault(v, r)
    by_folder = {}
    for r in REQUESTS:
        by_folder.setdefault(r["folder"], []).append(r)
    for f, rs in by_folder.items():
        rs.sort(key=lambda r: r["seq"])
        for i, r in enumerate(rs):
            prev = rs[i - 1] if i else None
            nxt = rs[i + 1] if i + 1 < len(rs) else None
            runtime = [v for v in r["uses"] if v in setter and setter[v] is not r]
            env = [v for v in r["uses"] if v not in setter]
            before = []
            before.append(f"- Previous step: {_step(prev)}." if prev else "- First step of this folder.")
            for v in runtime:
                before.append(f"- `{{{{{v}}}}}` comes from {_step(setter[v])}"
                              + (" (another folder: run it first, or run both folders together in the Runner)."
                                 if setter[v]["folder"] != f else "."))
            if env:
                before.append("- From the environment (`dev01` / `dev01-incluster`, values from `.env`): "
                              + ", ".join(f"`{v}`" for v in env) + ".")
            names = re.findall(r'test\("((?:[^"\\]|\\.)*)"', r["tests"])
            expected = "\n".join(f"- {n}" for n in names) or "- (no assertions; informational call)"
            if r["negative"]:
                why_extra = ("\n\n> **Negative test.** This call is *meant* to be refused. The error status "
                             "(401/403/404/409 …) is the expected, passing result: check the **Tests** tab, not the colour of the status.")
                fails = ("- It returns **2xx**: the platform accepted something it must refuse, which is a real finding.\n"
                         "- Another error code: compare the status with the test; a gateway in front may answer first.")
            elif r["token"]:
                why_extra = ""
                fails = ("- `401 invalid_grant / Invalid user credentials`: the user does not exist in this realm or has "
                         "another password. Run `tools/sync-secrets.sh`, reopen the collection, and check the user in Keycloak.\n"
                         "- `400 unauthorized_client` / `invalid_client`: the client id or its direct-access grant is off in this realm.")
            else:
                why_extra = ""
                fails = ("- **401**: the token in the Auth tab is empty or expired. Tokens live 5 minutes: run `01-Tokens` again"
                         + (f" (this one uses `{r['bearer']}`)" if r["bearer"] else "") + ".\n"
                         "- **403**: the user lacks the role this step needs (see *Why*).\n"
                         "- **404 / empty values in the URL**: a variable from *Before* is not set yet: run the folder from the top in the Runner, not this request alone.")
            sets = (" It stores " + ", ".join(f"`{v}`" for v in r["sets"]) + " for later steps.") if r["sets"] else ""
            nxt_txt = (f"{_step(nxt)}." if nxt else "Last step of this folder: continue with the next folder.")
            docs = (f"### Why\n{inspect.cleandoc(r['docs'] or '')}{sets}{why_extra}\n\n"
                    f"### Before\n" + "\n".join(before) + "\n\n"
                    f"### Expected result\n{expected}\n\n"
                    f"### If it fails\n{fails}\n\n"
                    f"### Next\n{nxt_txt}")
            with out(os.path.join(OUT, r["folder"], f"{r['seq']:02d}-{r['name']}.yml")) as fh:
                fh.write("\n".join(r["lines"] + ["docs: |-", block(docs, 2), ""]))


def folder(name, seq, docs):
    os.makedirs(os.path.join(OUT, name), exist_ok=True)
    with out(os.path.join(OUT, name, "folder.yml")) as f:
        f.write("\n".join(["info:", f"  name: {name}", "  type: folder", f"  seq: {seq}", "", "request:",
                           "  auth: inherit", "", "docs:", "  content: |-", block(docs, 4),
                           "  type: text/markdown", ""]))


# ---------------------------------------------------------------------------------------------------------------
STATUS = 'test("status {0}", function () {{ expect(res.getStatus()).to.equal({0}); }});'
JWT = r'''const B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
function b64urlDecode(s) {
  let bits = 0, val = 0, out = "";
  for (const ch of String(s).replace(/=+$/, "")) {
    const i = B64.indexOf(ch === "+" ? "-" : ch === "/" ? "_" : ch);
    if (i < 0) continue;
    val = ((val << 6) | i) & 0xffffff; bits += 6;
    if (bits >= 8) { bits -= 8; out += String.fromCharCode((val >> bits) & 255); }
  }
  return decodeURIComponent(escape(out));
}
function claims(jwt) { return JSON.parse(b64urlDecode(String(jwt).split(".")[1])); }'''
ITEMS = "function items(b) { return Array.isArray(b) ? b : (b && (b.items || b.content)) || []; }"
NEED_PW = '''if (!bru.getEnvVar("demo_password")) {
  throw new Error("No demo password: run tools/sync-secrets.sh, then reopen the collection.");
}'''


def token_request(folder_name, seq, name, base, realm, user, var, role, docs, password="{{demo_password}}"):
    request(folder_name, seq, name, "POST", f"{{{{{base}}}}}/auth/realms/{realm}/protocol/openid-connect/token",
            form=[("grant_type", "password"), ("client_id", "{{client_id}}"), ("username", user),
                  ("password", password)],
            before=NEED_PW,
            after=f'if (res.getStatus() === 200) {{ bru.setVar("{var}", res.getBody().access_token); }}',
            tests=JWT + "\n" + STATUS.format(200) + f'''
test("an access token from realm {realm}", function () {{
  expect(claims(res.getBody().access_token).iss).to.match(/\\/realms\\/{realm}$/);
}});
test("role {role}", function () {{
  expect(claims(res.getBody().access_token).realm_access.roles).to.include("{role}");
}});''', docs=docs)


def build():
    # ---- collection + environments ---------------------------------------------------------------------------
    with out(os.path.join(OUT, "opencollection.yml")) as f:
        f.write("opencollection: 1.0.0\n\ninfo:\n  name: SIMPL 4.0\nbundled: false\nextensions:\n  bruno:\n"
                "    ignore:\n      - node_modules\n      - .git\n\nrequest:\n  auth:\n    type: none\n\ndocs:\n"
                "  content: |-\n" + block(open(os.path.join(OUT, "tools", "OVERVIEW.md")).read(), 4) +
                "\n  type: text/markdown\n")
    os.makedirs(os.path.join(OUT, "environments"), exist_ok=True)
    domain = "dev01.simpl-hackathon.eu"
    gateways = {  # (public tier-1 front door, the same gateway inside the cluster)
        "ga": ("https://authority.be.authority01.{{domain}}", "http://tier1-gateway.authority01.svc.cluster.local:9000"),
        "provider_be": ("https://participant.be.dataprovider01.{{domain}}",
                        "http://tier1-gateway.dataprovider01.svc.cluster.local:9000"),
        "consumer_be": ("https://participant.be.consumer01.{{domain}}",
                        "http://tier1-gateway.consumer01.svc.cluster.local:9000"),
    }
    envs = {"dev01": ("OVH cluster dev01 through the public Ingress (Bruno app on a laptop)", 0),
            "dev01-incluster": ("OVH cluster dev01 from a pod inside the cluster (load/run-load.sh): "
                                "service DNS, no Ingress, no internet", 1)}
    for env, (what, i) in envs.items():
        v = [("domain", domain)] + [(k, pair[i]) for k, pair in gateways.items()] + [
             (k + "_public", pair[0]) for k, pair in gateways.items()] + [
             ("provider_fe", "https://participant.fe.dataprovider01.{{domain}}"),
             ("client_id", "frontend-cli"), ("t2iaa_user", "e.j"), ("notary_user", "m.t"), ("onboarder_user", "a.w"),
             ("applicant_provider", "{{process.env.SIMPL_DEV01_APPLICANT_PROVIDER}}"),
             ("applicant_consumer", "{{process.env.SIMPL_DEV01_APPLICANT_CONSUMER}}"),
             ("provider_tier2", "tls.participant.dataprovider01.{{domain}}"),
             ("consumer_tier2", "tls.participant.consumer01.{{domain}}"),
             ("authority_tier2", "tls.authority.authority01.{{domain}}"),
             ("provider_edc", "https://tls.participant.dataprovider01.{{domain}}/edc"),
             ("schema_admin_user", "ga.manager"), ("publisher_user", "provider.user"), ("t1uar_user", "t.w"),
             ("sd_consumer_user", "m.b"), ("attribute_manager_user", "m.m"), ("federation_user", "f.a"),
             ("consent_user", "d.c"), ("quality_scoring", "{{ga}}/qss"),
             # the S3 endpoint the EDCs are configured with in OpenBao (Stage 8); Garage signs with region us-east-1
             ("s3_endpoint", "https://s3.{{domain}}"),
             ("provider_bucket", "{{process.env.SIMPL_DEV01_PROVIDER_BUCKET}}"),
             ("consumer_bucket", "{{process.env.SIMPL_DEV01_CONSUMER_BUCKET}}"),
             ("sample_object", "simpl-sample.csv"), ("load_query", "SIMPL"),
             ("provider_org", "{{process.env.SIMPL_DEV01_PROVIDER_ORG}}"),
             ("consumer_org", "{{process.env.SIMPL_DEV01_CONSUMER_ORG}}"),
             ("demo_password", "{{process.env.SIMPL_DEV01_PASSWORD}}"),
             ("applicant_password", "{{process.env.SIMPL_DEV01_APPLICANT_PASSWORD}}")]
        with out(os.path.join(OUT, "environments", f"{env}.yml")) as f:
            f.write(f"# {what}\nvariables:\n" + "".join(f"  - name: {k}\n    value: \"{val}\"\n" for k, val in v))

    # ---- 00 Preflight ------------------------------------------------------------------------------------------
    folder("00-Preflight", 1, """
        # 00 · Preflight: are the three agents up?

        Each agent's Keycloak answers through its **tier-1 gateway** (`/auth/realms/...`), and the gateway refuses
        an API call without a token. No password needed: run with the tag `smoke` to check an installation in seconds.""")
    realms = [("ga", "authority", "Governance Authority, staff realm"), ("ga", "onboarding", "Governance Authority, applicant realm"),
              ("provider_be", "participant", "Data Provider"), ("consumer_be", "participant", "Consumer")]
    for i, (base, realm, who) in enumerate(realms, 1):
        request("00-Preflight", i, f"{who.split(',')[0]} Keycloak realm {realm} answers" if base == "ga" else f"{who} Keycloak answers",
                "GET", f"{{{{{base}}}}}/auth/realms/{realm}/.well-known/openid-configuration",
                tests=STATUS.format(200) + f'''
test("issuer is this agent's realm {realm}", function () {{
  // Keycloak has a fixed public hostname: the issuer is the public URL even when called inside the cluster
  expect(res.getBody().issuer).to.equal(bru.interpolate("{{{{{base}_public}}}}/auth/realms/{realm}"));
}});''', docs=f"""
            **Who:** anyone → {who} (`{{{{{base}}}}}`).

            **What:** the OpenID discovery document of Keycloak realm `{realm}`, served through the agent's tier-1 gateway.

            **Look at:** `issuer` must be the public URL; a wrong `domainSuffix` or a missing ingress shows here first.""")
    request("00-Preflight", 5, "The gateway refuses a call without a token", "GET",
            "{{ga}}/onboardingManagementApi/v1/onboardingProcedureTemplates",
            negative=True, tests=STATUS.format(401), docs="""
            **Who:** anyone, without a token → Governance Authority tier-1 gateway.

            **What:** every API behind the tier-1 gateway needs a Keycloak token; the gateway checks it before routing.""")

    # ---- 01 Tokens ---------------------------------------------------------------------------------------------
    folder("01-Tokens", 2, """
        # 01 · Tokens: log in as each role

        The demo users of the IAA charts have **no documented password**: the onboarding script sets one
        (`local-install/50-onboard.sh`), and `tools/sync-secrets.sh` copies it into `.env` for this collection.
        Each request keeps its token in a runtime variable for the later folders.""")
    token_request("01-Tokens", 1, "Tier-2 manager e.j logs in (Authority)", "ga", "authority", "{{t2iaa_user}}",
                  "t2iaa_token", "T2IAA_M", "**Who:** `e.j`, tier-2 IAA manager of the Governance Authority: creates onboarding templates.")
    token_request("01-Tokens", 2, "Notary m.t logs in (Authority)", "ga", "authority", "{{notary_user}}",
                  "notary_token", "NOTARY", "**Who:** `m.t`, notary of the Governance Authority: reviews and approves onboarding requests.")
    token_request("01-Tokens", 3, "Provider applicant logs in", "ga", "onboarding", "{{applicant_provider}}",
                  "applicant_provider_token", "APPLICANT", "**Who:** the Data Provider's applicant, realm `onboarding` (self-registered; role APPLICANT by default). "
                  "It signs in with the password chosen at self-registration (`applicant_password`), not the demo password.",
                  password="{{applicant_password}}")
    token_request("01-Tokens", 4, "Provider onboarder a.w logs in", "provider_be", "participant", "{{onboarder_user}}",
                  "provider_token", "ONBOARDER_M", "**Who:** `a.w`, onboarder of the **Data Provider** (realm `participant` in the Provider's own Keycloak).")
    token_request("01-Tokens", 5, "Consumer onboarder a.w logs in", "consumer_be", "participant", "{{onboarder_user}}",
                  "consumer_token", "ONBOARDER_M", "**Who:** `a.w`, onboarder of the **Consumer** (its own Keycloak: same user name, different realm and issuer).")

    # ---- 02 Governance Authority -------------------------------------------------------------------------------
    folder("02-Governance-Authority", 3, """
        # 02 · Governance Authority: what onboarding is built on

        Participant types, onboarding templates, identity attributes and the onboarding requests of Provider and
        Consumer, through the Authority's tier-1 gateway (`/onboardingManagementApi`, `/sapApi`, `/identityManagementApi`).""")
    request("02-Governance-Authority", 1, "Four participant types", "GET", "{{ga}}/onboardingManagementApi/v1/participantTypes",
            bearer="{{t2iaa_token}}", after='''
if (res.getStatus() === 200) {
  res.getBody().forEach(function (t) { if (t.value === "DATA_PROVIDER") { bru.setVar("data_provider_type_id", t.id); } });
}''', tests=STATUS.format(200) + '''
test("CONSUMER, DATA_PROVIDER, APPLICATION_PROVIDER, INFRASTRUCTURE_PROVIDER", function () {
  const v = res.getBody().map(function (t) { return t.value; });
  ["CONSUMER", "DATA_PROVIDER", "APPLICATION_PROVIDER", "INFRASTRUCTURE_PROVIDER"].forEach(function (x) { expect(v).to.include(x); });
});''', docs="**Who:** `e.j` → onboarding service. **What:** the participant types a dataspace offers (fixed reference data).")
    request("02-Governance-Authority", 2, "One onboarding template per participant type", "GET",
            "{{ga}}/onboardingManagementApi/v1/onboardingProcedureTemplates", bearer="{{t2iaa_token}}",
            tests=STATUS.format(200) + '''
const t = {}; res.getBody().forEach(function (x) { t[x.participantType.value] = x; });
test("a template for DATA_PROVIDER and for CONSUMER", function () {
  expect(t).to.have.property("DATA_PROVIDER"); expect(t).to.have.property("CONSUMER");
});
test("the Data Provider template grants DATA_PROVIDER", function () {
  expect(t.DATA_PROVIDER.identityAttributes.map(function (a) { return a.code; })).to.include("DATA_PROVIDER");
});
test("the Consumer template grants CONSUMER", function () {
  expect(t.CONSUMER.identityAttributes.map(function (a) { return a.code; })).to.include("CONSUMER");
});''', docs="""
            **Who:** `e.j` → onboarding service.

            **What:** a fresh Authority has **no templates**, so nobody can apply until a T2IAA_M user creates one per
            participant type (finding L35). The onboarding script creates them with identity attributes and a PDF document.""")
    request("02-Governance-Authority", 3, "PDF is an accepted document type", "GET", "{{ga}}/onboardingManagementApi/v1/mimeTypes",
            bearer="{{t2iaa_token}}", tests=ITEMS + "\n" + STATUS.format(200) + '''
test("application/pdf", function () {
  expect(items(res.getBody()).map(function (m) { return m.value; })).to.include("application/pdf");
});''', docs="**Who:** `e.j` → onboarding service. **What:** the MIME types applicants may upload.")
    request("02-Governance-Authority", 4, "Identity attributes of the dataspace", "GET",
            "{{ga}}/sapApi/tier1/v2/identityAttributes?page=0&size=100", bearer="{{t2iaa_token}}",
            tests=ITEMS + "\n" + STATUS.format(200) + '''
test("the built-in attributes CONSUMER, DATA_PROVIDER, DATA_SEARCHER, CATALOGUE_SEARCHER", function () {
  const c = items(res.getBody()).map(function (a) { return a.code; });
  ["CONSUMER", "DATA_PROVIDER", "DATA_SEARCHER", "CATALOGUE_SEARCHER"].forEach(function (x) { expect(c).to.include(x); });
});''', docs="""
            **Who:** `e.j` → security attributes provider (SAP).

            **What:** identity attributes are what a participant's credential carries; roles in each agent's
            users-and-roles service are mapped to them.""")
    request("02-Governance-Authority", 5, "Both onboarding requests are approved", "GET",
            "{{ga}}/onboardingManagementApi/v1/onboardingRequests?page=0&size=50", bearer="{{notary_token}}",
            tests=ITEMS + "\n" + STATUS.format(200) + '''
const r = items(res.getBody());
function org(o) { return r.filter(function (x) { return x.organization === o; })[0]; }
test("Data Provider: APPROVED", function () { expect(org(bru.interpolate("{{provider_org}}")).status.value).to.equal("APPROVED"); });
test("Consumer: APPROVED", function () { expect(org(bru.interpolate("{{consumer_org}}")).status.value).to.equal("APPROVED"); });
test("each has a participant id", function () {
  expect(org(bru.interpolate("{{provider_org}}")).participantId).to.be.a("string");
  expect(org(bru.interpolate("{{consumer_org}}")).participantId).to.be.a("string");
  bru.setVar("provider_participant_id", org(bru.interpolate("{{provider_org}}")).participantId);
  bru.setVar("consumer_participant_id", org(bru.interpolate("{{consumer_org}}")).participantId);
});''', docs="""
            **Who:** `m.t` (NOTARY) → onboarding service.

            **What:** the requests the applicants submitted and the notary approved. Approval creates the participant
            in the identity provider; its id is kept for 04.""")
    request("02-Governance-Authority", 6, "The participants and their active credentials", "GET",
            "{{ga}}/identityManagementApi/tier1/v2/participants?page=0&size=50", bearer="{{notary_token}}",
            tests=ITEMS + "\n" + STATUS.format(200) + '''
const orgs = items(res.getBody()).map(function (p) { return p.organization; });
test("Authority, Data Provider and Consumer", function () {
  [bru.interpolate("{{provider_org}}"), bru.interpolate("{{consumer_org}}")].forEach(function (x) { expect(orgs).to.include(x); });
});''', docs="""
            **Who:** `m.t` → identity provider.

            **What:** every onboarded participant, with the credential (certificate) the Authority issued for its
            tier-2 identity.""")

    # ---- 03 Applicant -------------------------------------------------------------------------------------------
    folder("03-Applicant", 4, """
        # 03 · Applicant: what an applicant sees

        The applicant API (`/onboardingApplicantApi`) is what the onboarding portal calls: before login (participant
        types for the registration form) and after (the applicant's own data).""")
    request("03-Applicant", 1, "Participant types are public (registration form)", "GET",
            "{{ga}}/onboardingApplicantApi/v1/participantTypes", tests=STATUS.format(200) + '''
test("four types", function () { expect(res.getBody().length).to.equal(4); });''',
            docs="**Who:** anyone, no token. **What:** the registration form needs the participant types before login.")
    request("03-Applicant", 2, "The applicant's own data", "GET", "{{ga}}/onboardingApplicantApi/v1/user/onboardingData",
            bearer="{{applicant_provider_token}}", tests=STATUS.format(200) + '''
test("it is the provider's applicant", function () {
  expect(res.getBody().email).to.equal(bru.interpolate("{{applicant_provider}}"));
});''', docs="**Who:** the Provider's applicant → onboarding service. **What:** who the portal shows as logged in.")

    # ---- 04 Trust ----------------------------------------------------------------------------------------------
    folder("04-Trust", 5, """
        # 04 · Trust: tier-2 mTLS between the participants

        After onboarding each participant holds a credential issued by the Authority. **Echo** asks the Authority
        over tier-2 who the agent is; **ping** reaches another participant's tier-2 gateway with mutual TLS and
        returns its identity attributes. These are the end-to-end checks of an installation.""")
    echo = '''
test("CONNECTED", function () { expect(res.getBody().connectionStatus).to.equal("CONNECTED"); });
test("identity attribute {attr}", function () {{
  expect(res.getBody().identityAttributes.map(function (a) {{ return a.code; }})).to.include("{attr}");
}});'''
    request("04-Trust", 1, "Provider echo says connected as DATA_PROVIDER", "GET", "{{provider_be}}/authApi/tier1/v2/echo",
            bearer="{{provider_token}}", tests=STATUS.format(200) + echo.replace("{attr}", "DATA_PROVIDER").replace("{{", "{").replace("}}", "}"),
            docs="**Who:** Provider `a.w` → own authentication provider → Authority (tier-2). **What:** the echo page of the participant utility.")
    request("04-Trust", 2, "Consumer echo says connected as CONSUMER", "GET", "{{consumer_be}}/authApi/tier1/v2/echo",
            bearer="{{consumer_token}}", tests=STATUS.format(200) + echo.replace("{attr}", "CONSUMER").replace("{{", "{").replace("}}", "}"),
            docs="**Who:** Consumer `a.w` → own authentication provider → Authority (tier-2).")
    ping = '''
test("the other side has identity attribute {attr}", function () {{
  expect(res.getBody().identityAttributes.map(function (a) {{ return a.code; }})).to.include("{attr}");
}});'''
    for seq, (who, tok, base, target, attr) in enumerate([
            ("Provider pings the Consumer", "provider_token", "provider_be", "consumer_tier2", "CONSUMER"),
            ("Consumer pings the Provider", "consumer_token", "consumer_be", "provider_tier2", "DATA_PROVIDER")], 3):
        request("04-Trust", seq, who, "GET", f"{{{{{base}}}}}/authApi/tier1/v2/ping?fqdn={{{{{target}}}}}", bearer=f"{{{{{tok}}}}}",
                tests=STATUS.format(200) + ping.replace("{attr}", attr).replace("{{", "{").replace("}}", "}"),
                docs=f"**Who:** {who.split()[0]} `a.w` → own tier-2 gateway → `{{{{{target}}}}}` (mutual TLS with the Authority-issued credentials).")
    request("04-Trust", 5, "Provider pings the Authority", "GET", "{{provider_be}}/authApi/tier1/v2/ping?fqdn={{authority_tier2}}",
            bearer="{{provider_token}}", tests=STATUS.format(200) + '''
test("the Authority answers with its organisation name", function () {
  // 4.1 names it "Authority"; on dev01 the name comes from the Authority's own onboarding
  expect(res.getBody().organization).to.be.a("string").and.not.empty;
});''',
            docs="**Who:** Provider `a.w` → Authority's tier-2 gateway.")
    request("04-Trust", 6, "Provider has a keypair", "GET", "{{provider_be}}/authApi/tier1/v2/keypairs?page=0&size=10",
            bearer="{{provider_token}}", tests=ITEMS + "\n" + STATUS.format(200) + '''
test("at least one keypair", function () { expect(items(res.getBody()).length).to.be.at.least(1); });''',
            docs="**Who:** Provider `a.w` → authentication provider. **What:** the keypair whose CSR the Authority signed during onboarding.")

    # ---- 05 Refusals -------------------------------------------------------------------------------------------
    folder("05-Refusals", 6, """
        # 05 · Refusals: what must not work

        Tokens from the wrong realm, roles that don't allow an action, a forged token and a second onboarding request.""")
    request("05-Refusals", 1, "A forged token is refused", "GET", "{{ga}}/onboardingManagementApi/v1/onboardingProcedureTemplates",
            bearer="eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiJtYWxsb3J5In0.Zm9yZ2Vk", tests=STATUS.format(401),
            docs="**What:** the gateway validates the signature against the realm's keys.")
    request("05-Refusals", 2, "A participant token is refused at the Authority", "GET",
            "{{ga}}/onboardingManagementApi/v1/onboardingProcedureTemplates", bearer="{{provider_token}}",
            tests=STATUS.format(401), docs="**Who:** Provider `a.w` (issued by the Provider's Keycloak) → Authority gateway. **What:** tokens are only valid at their own agent.")
    request("05-Refusals", 3, "An applicant may not approve", "POST",
            "{{ga}}/onboardingManagementApi/v1/onboardingRequests/00000000-0000-0000-0000-000000000000/approve",
            bearer="{{applicant_provider_token}}", tests='''
test("refused (401/403)", function () { expect([401, 403]).to.include(res.getStatus()); });''',
            docs="**Who:** the Provider's applicant → management API. **What:** approval needs the NOTARY role and a staff-realm token.")
    request("05-Refusals", 4, "An onboarder may not read identity attributes", "GET",
            "{{provider_be}}/authApi/tier1/v2/participant/identityAttributes", bearer="{{provider_token}}",
            tests=STATUS.format(403), docs="**Who:** Provider `a.w` (ONBOARDER_M). **What:** reading the participant's attributes needs another role.")
    request("05-Refusals", 5, "A second onboarding request is refused", "POST",
            "{{ga}}/onboardingApplicantApi/tier1/v2/onboardingRequests", bearer="{{applicant_provider_token}}",
            body='''{
  "organization": "{{provider_org}}",
  "participantType": { "id": "{{data_provider_type_id}}" },
  "applicant": { "firstName": "Lab", "lastName": "Applicant", "email": "{{applicant_provider}}" }
}''', tests=STATUS.format(409), docs="**Who:** the Provider's applicant, already onboarded. **What:** one request per applicant.")
    request("05-Refusals", 6, "Ping to an unknown participant fails", "GET",
            "{{provider_be}}/authApi/tier1/v2/ping?fqdn=tls.unknown.{{domain}}", bearer="{{provider_token}}",
            tests='''
test("an error, not 200", function () { expect(res.getStatus()).to.not.equal(200); });''',
            docs="**What:** tier-2 only reaches gateways that resolve and present an Authority-issued certificate.")
    data_exchange()
    users_and_roles()
    identity_attributes()
    credentials()
    catalogue_negative()
    consent_and_quality()
    load_data_exchange()
    load_catalogue_search()
    write_requests()
    sweep()


# ---- 06 Data exchange (ported from the Simpl test team's PSO flows, see tools/pso/) -----------------------------
PSO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pso")


def pso(name, rename=()):
    text = open(os.path.join(PSO, name)).read()
    for a, b in rename:
        text = text.replace(a, b)
    return text


FIND = """function find(o, key) {
  if (!o || typeof o !== "object") return undefined;
  if (Object.prototype.hasOwnProperty.call(o, key)) return o[key];
  for (const k of Object.keys(o)) { const v = find(o[k], key); if (v !== undefined) return v; }
  return undefined;
}"""


def poll(maximum, counter, done, me):
    return (f'const MAX = {maximum};\n'
            f'const n = (bru.getVar("{counter}") || 0) + 1;\n'
            'const state = (res.getBody() || {}).state || "";\n'
            f'bru.setVar("{counter}", n);\n'
            f'const last = {done} || n >= MAX || res.getStatus() >= 400;\n'
            f'bru.setVar("{counter}_pending", !last);  // tests only count on the last round\n'
            f'if (last) {{ bru.setVar("{counter}", 0); }}\n'
            f'else {{ try {{ bru.runner.setNextRequest("{me}"); }} catch (e) {{ bru.setNextRequest("{me}"); }} }}')


def last_round(counter, tests):
    return f'if (!bru.getVar("{counter}_pending")) {{\n' + tests + '\n}'


def policy_after(idvar, contentvar):
    return ('if ([200, 201].includes(res.getStatus())) {\n'
            '  const b = res.getBody();\n'
            f'  bru.setVar("{idvar}", b.id || b.policyId || b.uid);\n'
            '  const quote = String.fromCharCode(34), backslash = String.fromCharCode(92);\n'
            f'  bru.setVar("{contentvar}", JSON.stringify(b.odrlPolicy || b.policy || b).split(quote).join(backslash + quote));\n'
            '}')


def data_exchange():
    F = "06-Data-exchange"
    folder(F, 7, """
        # 06 · Data exchange: publish, find, contract, transfer (Simpl 4.0, flow ported from 4.1)

        The Data Provider publishes a **data offering** (a signed self-description with access and usage policy) to the
        Authority's federated catalogue; the Consumer finds it, negotiates a contract through its EDC and has the data
        pushed into its own S3 bucket. Started from the Simpl test team's flows (PSO collection, code.europa.eu
        `simpl/pso/pso-test`) and adapted to 4.1: schema from the **Schema Manager**, SD body with
        `simpl:contractClauses`, SD tooling `finalized` (EDC registration + signature) before `publications`,
        MinIO S3 instead of HTTP push (4.1 has no HTTP push template).

        **Once per installation:** `simpl-open/local-install/33-data-exchange-prereqs.sh` (VC issuer test identity,
        catalogue ontology fix L52, sample object in the Provider bucket).

        Needs the data-exchange services (EDC, SD tooling, catalogue, contract): they run on STACKIT; in the local lab
        they may be paused (`22-pause-data-services.sh`). Locally: `bru run --env simpl-local --exclude-tags dataexchange`.""")

    counter = iter(range(1, 100))

    def nxt():
        return next(counter)

    def tok(seq, name, base, realm, user, var, role, docs):
        token_request(F, seq, name, base, realm, user, var, role, docs)

    ok2xx = 'test("2xx", function () { expect(res.getStatus()).to.be.within(200, 299); });'

    # ---- Authority: the data offering schema ----------------------------------------------------------------
    tok(nxt(), "Schema admin ga.manager logs in (Authority)", "ga", "authority", "{{schema_admin_user}}", "schema_admin_token",
        "GA_SCHEMA_ADMIN", "**Who:** `ga.manager`, schema administrator of the Governance Authority.")
    request(F, nxt(), "The data offering schema is in the Schema Manager", "POST", "{{ga}}/schema-manager/schemas",
            bearer="{{schema_admin_token}}",
            multipart=[("name", "text", "DataOffering"), ("title", "text", "Data Offering"),
                       ("description", "text", "Simpl data offering shape (sdtooling-sd-schemas)"),
                       ("resourceType", "text", "Data"), ("schemaFile", "file", "tools/schema/data-offeringShape.ttl")],
            tests='test("201 created or 409 already there", function () { expect([201, 409]).to.include(res.getStatus()); });',
            docs="""
            **Who:** `ga.manager` → Schema Manager of the Authority (`/schema-manager`, the API behind `schema-manager-fe`).

            **What:** uploads the official `DataOfferingShape` (code.europa.eu `simpl/simpl-open/development/data1/sdtooling-sd-schemas`,
            `shape/service-offering/data-offeringShape.ttl`) as schema **DataOffering** (names must be PascalCase). A new
            schema is published at once; the schema-sync adapter hands it to every participant's SD tooling.
            A fresh install has **no** schema, so the SD tooling lists none and nothing can be published (finding L45). 409 = already there.""")

    # ---- Provider: roles, publisher, policies, finalized, publication ---------------------------------------
    tok(nxt(), "Users-and-roles manager t.w logs in (Provider)", "provider_be", "participant", "{{t1uar_user}}",
        "provider_t1uar_token", "T1UAR_M", "**Who:** `t.w`, manages roles of the Data Provider.")
    request(F, nxt(), "The Provider role SD_PUBLISHER", "GET", "{{provider_be}}/userApi/tier1/v2/roles?code=SD_PUBLISHER",
            bearer="{{provider_t1uar_token}}",
            after=(ITEMS + '\n'
                   'const r = items(res.getBody()).filter(function (x) { return x.code === "SD_PUBLISHER" || x.name === "SD_PUBLISHER"; })[0];\n'
                   'if (r) { bru.setVar("sd_publisher_role_id", r.id); }'),
            tests=STATUS.format(200) + '\ntest("role SD_PUBLISHER found", function () { expect(bru.getVar("sd_publisher_role_id")).to.be.a("string"); });',
            docs="**Who:** `t.w` → users-and-roles of the Data Provider.")
    request(F, nxt(), "SD_PUBLISHER may publish to the federated catalogue", "PUT",
            "{{provider_be}}/userApi/tier1/v2/roles/{{sd_publisher_role_id}}/identityAttributes",
            bearer="{{provider_t1uar_token}}", body='[{"code": "DATA_PROVIDER_PUBLISHER"}, {"code": "CATALOGUE_SEARCHER"}]',
            tests=ok2xx,
            docs="""
            **What:** the Authority's federated catalogue only accepts self-descriptions from a user whose role carries
            DATA_PROVIDER_PUBLISHER (or APP_/INFRA_PROVIDER_PUBLISHER); otherwise publication fails with 403 (finding L44).
            The PSO environments have this mapping preconfigured; a fresh install doesn't.""")
    tok(nxt(), "Publisher provider.user logs in (Provider)", "provider_be", "participant", "{{publisher_user}}", "publisher_token",
        "SD_PUBLISHER", "**Who:** `provider.user`, may publish self-descriptions for the Data Provider.")
    request(F, nxt(), "The Provider SD tooling lists the schema", "GET", "{{provider_be}}/sdtooling-api/v2/schemas",
            bearer="{{publisher_token}}", before="await bru.sleep(2000);",
            tests=STATUS.format(200) + '''
test("schema DataOffering is available", function () {
  expect((res.getBody().schemas || []).map(function (s) { return s.id; })).to.include("DataOffering");
});''', docs="**What:** the schemas the SD wizard (`sd-ui`) offers; filled from the Authority's Schema Manager.")
    window = '"fromDatetime": "2026-01-01T00:00:00Z", "toDatetime": "2030-12-31T23:59:59Z"'
    policies = [
        ("access", '{"permissions": [{"assignee": "CONSUMER", "action": "SEARCH", ' + window + '}]}', "sd_access_policy"),
        ("usage", '{"permissions": [{"assignee": "CONSUMER", "action": "USE", "constraints": [{"type": "Deletion", "afterUse": true}, '
                  '{"type": "RestrictedDuration", ' + window + '}, {"type": "RestrictedNumber", "maxCount": 10}]}]}', "sd_usage_policy")]
    for kind, body, var in policies:
        request(F, nxt(), f"The {kind} policy is generated", "POST", f"{{{{provider_be}}}}/sdtooling-api/v1/policies/{kind}",
                bearer="{{publisher_token}}", body=body,
                after=f'if ([200, 201].includes(res.getStatus())) {{ bru.setVar("{var}", JSON.stringify(res.getBody())); }}',
                tests=(f'test("200/201", function () {{ expect([200, 201]).to.include(res.getStatus()); }});\n'
                       f'test("an ODRL {kind} policy with a uid", function () {{ expect(res.getBody().uid).to.be.a("string"); }});'),
                docs=f"**Who:** `provider.user` → SD tooling. **What:** turns a simple {kind} rule (for identity attribute CONSUMER) into an ODRL policy for the offering.")
    request(F, nxt(), "The data offering is registered and signed", "POST",
            "{{provider_be}}/sdtooling-api/v1/selfDescriptions/finalized?schemaId=DataOffering", bearer="{{publisher_token}}",
            body="{}",
            before=r'''const num = String(Math.floor(100 + Math.random() * 900));
const name = "SIMPL" + num;
bru.setVar("sd_published_name", name);
const T = function (c) { return { "rdf:type": { "@id": "simpl:" + c } }; };
const merge = function (a, b) { return Object.assign({}, a, b); };
const uri = function (u) { return { "@type": "xsd:anyURI", "@value": u }; };
const sd = merge(T("DataOffering"), {
  "@context": { "gax-validation": "http://w3id.org/gaia-x/validation#", "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "sh": "http://www.w3.org/ns/shacl#", "simpl": "http://w3id.org/gaia-x/simpl#", "skos": "http://www.w3.org/2004/02/skos/core#",
    "xsd": "http://www.w3.org/2001/XMLSchema#", "dcterms": "http://purl.org/dc/terms/", "schema": "https://schema.org/" },
  "simpl:generalServiceProperties": merge(T("GeneralServiceProperties"), {
    "simpl:name": name, "simpl:description": "Simpl test data " + num, "simpl:inLanguage": "en", "simpl:offeringType": "data",
    "simpl:sharingMethodId": "MINIO_S3", "dcterms:identifier": "urn:simpl-test:" + name,
    "schema:version": "0",
    "simpl:serviceAccessPoint": uri(bru.interpolate("{{provider_fe}}")), "simpl:keywords": ["test"] }),
  "simpl:dataProperties": merge(T("DataProperties"), { "simpl:format": "csv" }),
  "simpl:assetProperties": T("AssetProperties"),
  "simpl:providerInformation": merge(T("ProviderInformation"), {
    "simpl:providedBy": "Data Provider", "simpl:contact": "provider@example.org", "simpl:signature": "Data Provider" }),
  "simpl:offeringPrice": merge(T("OfferingPrice"), { "simpl:license": uri("https://creativecommons.org/licenses/by/4.0/"),
    "simpl:currency": "EUR", "simpl:price": { "@type": "xsd:decimal", "@value": 0 }, "simpl:priceType": "free" }),
  "simpl:servicePolicy": merge(T("ServicePolicy"), {
    "simpl:access-policy": bru.getVar("sd_access_policy"), "simpl:usage-policy": bru.getVar("sd_usage_policy") }),
  "simpl:contractTemplate": merge(T("ContractTemplate"), { "simpl:contractTemplateDocument": "Contract Template 1",
    "simpl:contractTemplateHashAlg": "SHA256",
    "simpl:contractTemplateHashValue": "22275fe551e7a16f5f2c1cc10d39a534f547323d877109d98b8e8730047bc5ed",
    "simpl:contractTemplateURL": "https://example.org/contract-template-1.pdf" }),
  "simpl:contractClauses": merge(T("ContractClauses"), {
    "simpl:billingSchema": merge(T("BillingSchema"), { "dcterms:title": "Free of charge", "simpl:billingModel": "freemium",
      "simpl:billingModelDetails": "No charge for test data", "simpl:billingSchedule": "none", "simpl:billingTrigger": "none" }),
    "simpl:slaAgreements": merge(T("SlaAgreements"), { "dcterms:title": "Best effort", "simpl:slaAgreementsEntry": [
      merge(T("SlaAgreementsEntry"), { "dcterms:type": "availability", "simpl:target": "95", "simpl:operator": "gte", "simpl:unit": "%" }) ] }),
    "simpl:licenseAgreement": merge(T("LicenseAgreement"), { "dcterms:title": "CC BY 4.0",
      "dcterms:source": "https://creativecommons.org/licenses/by/4.0/" }) }),
  "simpl:edcConnector": merge(T("EdcConnector"), { "simpl:providerEndpointURL": bru.interpolate("{{provider_edc}}") }),
  "simpl:edcRegistration": merge(T("EdcRegistration"), {
    "simpl:accessPolicyId": "", "simpl:assetId": "", "simpl:contractDefinitionId": "", "simpl:servicePolicyId": "" })
});
const address = { type: "MinioS3", endpoint: bru.interpolate("{{s3_endpoint}}"),
  bucketName: bru.interpolate("{{provider_bucket}}"), objectName: bru.interpolate("{{sample_object}}") };
req.setBody({ sdJson: sd, properties: { resourceAddress: { templateId: "5", value: JSON.stringify(address) } } });''',
            after='if (res.getStatus() === 200) { bru.setVar("sd_finalized", res.getBody()); }',
            tests=STATUS.format(200) + '''
test("a verifiable credential signed by the Provider", function () {
  expect(res.getBody().proof).to.be.an("object");
  expect(res.getBody().issuer).to.match(/^did:/);
});
test("the EDC asset and contract definition are registered", function () {
  const reg = res.getBody().credentialSubject["simpl:edcRegistration"];
  expect(reg["simpl:assetId"]).to.be.a("string").and.not.empty;
  expect(reg["simpl:contractDefinitionId"]).to.be.a("string").and.not.empty;
});''', docs="""
            **Who:** `provider.user` → SD tooling → Provider EDC (asset, policies, contract definition) → VC issuer (signature).

            **What:** the 4.1 way to create an offering: the body follows `DataOfferingShape` (with `simpl:contractClauses`:
            billing schema, SLA, licence; `dcterms:identifier`; `schema:version`), the data address uses the MinIO S3
            template 5 (`{{provider_bucket}}/{{sample_object}}`, read with the Provider EDC's own S3 credentials).

            **Pitfalls found (FINDINGS L44, L45, L51, L52):** `schema:version` must be an integer (the tooling adds 1; `0` gives
            version 1, `1.0` gives HTTP 500); the licence URL must be downloadable (it is hashed); the VC issuer needs a
            real signing identity for `actor_1` (placeholders give HTTP 500 "Last unit does not have enough valid bits").""")
    request(F, nxt(), "The data offering is published", "POST", "{{provider_be}}/sdtooling-api/v1/selfDescriptions/publications",
            bearer="{{publisher_token}}", body="{}",
            before=('// no throw: a missing self-description is reported as a failed test, not a run error\n'
                    'const fin = bru.getVar("sd_finalized");\n'
                    'if (fin) { req.setBody(fin); }'),
            tests='''test("the previous step (finalized) returned a signed self-description", function () {
  expect(bru.getVar("sd_finalized"), "step 10 failed, nothing to publish").to.be.ok;
});
''' + STATUS.format(200) + '''
test("active in the federated catalogue, version 1", function () {
  expect(res.getBody().status).to.equal("active");
  expect(res.getBody().currentVersion).to.equal(1);
});''', docs="""
            **Who:** `provider.user` → SD tooling → Authority's federated catalogue (tier 2).

            **What:** stores the signed offering; the catalogue validates it against the shape and the ontology and runs its
            quality rules. On a fresh 4.1 install this fails with 422 until the ontology fix L52 is applied
            (`simpl:hash` and six other properties are declared with several domains; the catalogue keeps only the last).""")

    # ---- Consumer: roles, search, contract, transfer --------------------------------------------------------
    tok(nxt(), "Users-and-roles manager t.w logs in (Consumer)", "consumer_be", "participant", "{{t1uar_user}}",
        "consumer_t1uar_token", "T1UAR_M", "**Who:** `t.w`, manages roles of the Consumer.")
    request(F, nxt(), "The Consumer role SD_CONSUMER", "GET", "{{consumer_be}}/userApi/tier1/v2/roles?code=SD_CONSUMER",
            bearer="{{consumer_t1uar_token}}",
            after=(ITEMS + '\n'
                   'const r = items(res.getBody()).filter(function (x) { return x.code === "SD_CONSUMER" || x.name === "SD_CONSUMER"; })[0];\n'
                   'if (r) { bru.setVar("sd_consumer_role_id", r.id); }'),
            tests=STATUS.format(200) + '\ntest("role SD_CONSUMER found", function () { expect(bru.getVar("sd_consumer_role_id")).to.be.a("string"); });',
            docs="**Who:** `t.w` → users-and-roles of the Consumer.")
    request(F, nxt(), "SD_CONSUMER may search the catalogue", "PUT",
            "{{consumer_be}}/userApi/tier1/v2/roles/{{sd_consumer_role_id}}/identityAttributes",
            bearer="{{consumer_t1uar_token}}", body=pso("co-04-put-identity-attributes-assign-data-s.json"), tests=ok2xx,
            docs="**What:** maps the identity attributes DATA_SEARCHER and CATALOGUE_SEARCHER (from the Consumer's credential) to the role, so its users may search.")
    tok(nxt(), "Consumer m.b logs in", "consumer_be", "participant", "{{sd_consumer_user}}", "sd_consumer_token", "SD_CONSUMER",
        "**Who:** `m.b`, catalogue reader and data consumer of the Consumer (logs in after the mapping, so the attributes are in the session).")
    request(F, nxt(), "The Consumer finds the offering", "GET",
            "{{consumer_be}}/xfsc-advsearch-be/v1/selfDescriptions?q={{sd_published_name}}", bearer="{{sd_consumer_token}}",
            before="await bru.sleep(3000);",
            after=('const hit = ((res.getBody() || {}).items || [])[0];\n'
                   'if (hit) { bru.setVar("sd_resource_id", encodeURIComponent([].concat(hit.n.claimsGraphUri)[0])); }'),
            tests=STATUS.format(200) + '\ntest("the published offering is in the results", function () {\n'
                                       '  expect(JSON.stringify(res.getBody())).to.contain(bru.getVar("sd_published_name"));\n});',
            docs="**Who:** `m.b` → Consumer's catalogue search → Authority's federated catalogue (over tier 2).")
    request(F, nxt(), "The offering names its EDC asset and contract definition", "GET",
            "{{consumer_be}}/xfsc-advsearch-be/v1/selfDescriptions/{{sd_resource_id}}", bearer="{{sd_consumer_token}}",
            after=(FIND + '\nconst reg = find(res.getBody(), "simpl:edcRegistration") || {};\n'
                   'bru.setVar("asset_id", reg["simpl:assetId"]);\n'
                   'bru.setVar("contract_definition_id", reg["simpl:contractDefinitionId"]);\n'
                   'bru.setVar("offer_edc", find(res.getBody(), "simpl:providerEndpointURL"));'),
            tests=STATUS.format(200) + '\ntest("simpl:assetId and simpl:contractDefinitionId", function () {\n'
                                       '  expect(bru.getVar("asset_id")).to.be.a("string").and.not.empty;\n'
                                       '  expect(bru.getVar("contract_definition_id")).to.be.a("string").and.not.empty;\n});',
            docs="**What:** the self-description's `simpl:edcRegistration` says where in the Provider's EDC the data sits; `simpl:edcConnector` names the EDC.")
    offer = ('{\n  "providerEndpoint": "{{offer_edc}}",\n  "contractDefinitionId": "{{contract_definition_id}}",\n'
             '  "assetId": "{{asset_id}}"\n}')
    request(F, nxt(), "The Provider EDC offers the asset", "POST", "{{consumer_be}}/contract-consumption/v1/connectorCatalog/assets",
            bearer="{{sd_consumer_token}}", body=offer,
            tests=STATUS.format(200) + '\ntest("at least one offer", function () { expect((res.getBody().offers || []).length).to.be.at.least(1); });',
            docs="**Who:** `m.b` → contract consumption → Consumer EDC → Provider EDC catalog (DSP over tier 2).")
    request(F, nxt(), "The contract negotiation starts", "POST", "{{consumer_be}}/contract-consumption/v1/contracts",
            bearer="{{sd_consumer_token}}", body=offer,
            after='if ([200, 201].includes(res.getStatus())) { bru.setVar("contract_negotiation_id", res.getBody().contractNegotiationId); }',
            tests=('test("200/201", function () { expect([200, 201]).to.include(res.getStatus()); });\n'
                   'test("a negotiation id", function () { expect(bru.getVar("contract_negotiation_id")).to.be.a("string"); });'),
            docs="**What:** the Consumer's EDC negotiates the offer's usage policy with the Provider's EDC.")
    seq = nxt()
    request(F, seq, "The contract is agreed", "GET", "{{consumer_be}}/contract-consumption/v1/contracts/{{contract_negotiation_id}}",
            bearer="{{sd_consumer_token}}", before="await bru.sleep(3000);",
            after=(poll(20, "contract_polls", '["FINALIZED", "TERMINATED"].includes(state)', f"{seq:02d}-The contract is agreed") + '\n'
                   'if (state === "FINALIZED") { const b = res.getBody(); bru.setVar("contract_id", b.contractAgreementId);'
                   ' bru.setVar("provider_dsp", b.counterPartyAddress); }'),
            tests=last_round("contract_polls", STATUS.format(200) + '\ntest("FINALIZED (polls up to 20 times)", function () { expect(res.getBody().state).to.equal("FINALIZED"); });'),
            docs="**What:** polls the negotiation until FINALIZED; then the contract agreement id and the Provider's DSP address are kept for the transfer.")
    request(F, nxt(), "A destination template for MinIO S3", "GET",
            "{{consumer_be}}/contract-consumption/v1/resourceAddresses/sharingMethods/MINIO_S3/templates?offeringType=DATA",
            bearer="{{sd_consumer_token}}",
            after='const t = [].concat(res.getBody() || [])[0]; if (t) { bru.setVar("template_id", String(t.id)); }',
            tests=STATUS.format(200) + '\ntest("at least one template", function () { expect(bru.getVar("template_id")).to.be.a("string"); });',
            docs="""
            **What:** the destination address templates the Consumer offers for the offering's sharing method. 4.1 has
            MinIO S3 (5), Bulk S3 (7) and DataStream (10), but **no HTTP push** template (the PSO flow used a fixed id 3).""")
    request(F, nxt(), "The transfer starts", "POST", "{{consumer_be}}/contract-consumption/v1/transfers", bearer="{{sd_consumer_token}}",
            body=('{\n  "contractId": "{{contract_id}}",\n  "providerEndpoint": "{{provider_dsp}}",\n  "templateId": "{{template_id}}",\n'
                  '  "dataDestination": {\n    "type": "MinioS3",\n    "endpoint": "{{s3_endpoint}}",\n'
                  '    "bucketName": "{{consumer_bucket}}",\n    "objectName": "received/{{sd_published_name}}.csv",\n'
                  '    "deprovisioningEnabled": "false"\n  }\n}'),
            after='if ([200, 201].includes(res.getStatus())) { bru.setVar("transfer_process_id", res.getBody().transferProcessId); }',
            tests=('test("200/201", function () { expect([200, 201]).to.include(res.getStatus()); });\n'
                   'test("a transfer process id", function () { expect(bru.getVar("transfer_process_id")).to.be.a("string"); });'),
            docs="**What:** the Provider's EDC pushes the object into the Consumer's bucket `{{consumer_bucket}}` as `received/<offering>.csv`.")
    seq = nxt()
    request(F, seq, "The transfer is completed", "GET",
            "{{consumer_be}}/contract-consumption/v1/transfers/{{transfer_process_id}}", bearer="{{sd_consumer_token}}",
            before="await bru.sleep(3000);",
            after=poll(20, "transfer_polls", '["COMPLETED", "FINALIZED", "TERMINATED"].includes(state)',
                       f"{seq:02d}-The transfer is completed"),
            tests=last_round("transfer_polls", STATUS.format(200) + '\ntest("COMPLETED (polls up to 20 times)", function () {\n'
                                       '  expect(["COMPLETED", "FINALIZED"]).to.include(res.getBody().state);\n});'),
            docs="""
            **What:** polls the transfer until COMPLETED: the CSV is in the Consumer's bucket. Check it with
            `aws --endpoint-url {{s3_endpoint}} s3 ls s3://{{consumer_bucket}}/received/`.""")


# ---- 07-11: management APIs and negative cases (gaps against the official Cucumber suites) --------------------
# Reference: code.europa.eu simpl/simpl-open/testing/simpl-iaa-test-automation (features/usersroles,
# securityattributesprovider, authenticationprovider, identityprovider) and simpl-test-automation
# (features/functionalTests/catalogue_connector, contract, sdSearch, sdTool, edc, metadataQuality).
TEST_ROLE = "BRUNO_TEST_ROLE"
TEST_ATTR = "BRUNO_TEST_ATTR"
ZERO = "00000000-0000-0000-0000-000000000000"
SEND = '''async function send(o) {  // bru.sendRequest that also returns 4xx answers instead of throwing
  try { return await bru.sendRequest(o); } catch (e) { return e.response || { status: 0, data: null }; }
}'''


def codes_of(expr):
    return f"({expr} || []).map(function (a) {{ return a.code; }})"


def users_and_roles():
    F = "07-Users-and-roles"
    folder(F, 8, f"""
        # 07 · Users and roles: the users-and-roles service of the Provider and the Consumer

        What the users-and-roles manager `t.w` (T1UAR_M) of the Data Provider sees and may change: the users, the
        roles, which identity attributes a role is mapped to. Then a full round with a **test role** `{TEST_ROLE}`:
        create, map an identity attribute, check, refuse a duplicate and an incomplete one, delete, gone.
        Then the same service on the **Consumer** (its own Keycloak and users): `t.w` of the Consumer reads its users
        and the SD_CONSUMER mapping, creates and deletes a test role there, and the Consumer's `a.w` is refused.
        Everything created here is deleted in the same run; a leftover from an aborted run is removed before the
        role is created again.

        Reference: official feature files `usersroles/` (Create-New-Role, Delete-Role, Find-Roles-IdentityAttributes,
        Update-Roles-Identity-Attributes, Search-Users, Search-Roles, User-retrieves-basic-user-info).""")
    s = iter(range(1, 100))
    token_request(F, next(s), "Users-and-roles manager t.w logs in (Provider)", "provider_be", "participant",
                  "{{t1uar_user}}", "ur_token", "T1UAR_M", "**Who:** `t.w`, users-and-roles manager of the Data Provider.")
    request(F, next(s), "The session of t.w", "GET", "{{provider_be}}/userApi/tier1/v2/user", bearer="{{ur_token}}",
            tests=STATUS.format(200) + '''
test("user t.w with role T1UAR_M", function () {
  expect(res.getBody().username).to.equal(bru.interpolate("{{t1uar_user}}"));
  expect(res.getBody().roles).to.include("T1UAR_M");
});''', docs="**Who:** `t.w` → users-and-roles. **What:** the logged-in user's basic data, as the portal header shows it (`GET /user`).")
    request(F, next(s), "The Provider's users", "GET", "{{provider_be}}/userApi/tier1/v2/users?page=0&pageSize=10",
            bearer="{{ur_token}}", tests=ITEMS + "\n" + STATUS.format(200) + '''
test("a paged list with several users", function () {
  expect(res.getBody().total).to.be.at.least(5);
  expect(items(res.getBody()).length).to.be.at.least(1);
});''', docs="**What:** the Keycloak users of the Provider's realm `participant`, through the users-and-roles API (page size is capped at 10).")
    request(F, next(s), "Search the user a.w", "GET", "{{provider_be}}/userApi/tier1/v2/users?username={{onboarder_user}}",
            bearer="{{ur_token}}", tests=ITEMS + "\n" + STATUS.format(200) + '''
test("exactly a.w, with role ONBOARDER_M", function () {
  const u = items(res.getBody());
  expect(u.length).to.equal(1);
  expect(u[0].username).to.equal(bru.interpolate("{{onboarder_user}}"));
  expect(u[0].roles).to.include("ONBOARDER_M");
});''', docs="**What:** search by user name; each user lists its roles.")
    request(F, next(s), "The Provider's roles", "GET", "{{provider_be}}/userApi/tier1/v2/roles?page=0&pageSize=10",
            bearer="{{ur_token}}", tests=ITEMS + "\n" + STATUS.format(200) + '''
test("built-in roles, more than one page", function () {
  expect(res.getBody().total).to.be.at.least(10);
  expect(items(res.getBody()).every(function (r) { return r.code && r.id; })).to.equal(true);
});''', docs="**What:** the roles of the Provider (built-in ones like SIMPL_USER, ONBOARDER_M, T1UAR_M, SD_PUBLISHER, SD_CONSUMER, …).")
    request(F, next(s), "Search the role SD_PUBLISHER", "GET", "{{provider_be}}/userApi/tier1/v2/roles?code=SD_PUBLISHER",
            bearer="{{ur_token}}", after=ITEMS + '''
const r = items(res.getBody()).filter(function (x) { return x.code === "SD_PUBLISHER"; })[0];
if (r) { bru.setVar("ur_publisher_role_id", r.id); }''', tests=STATUS.format(200) + '''
test("found, built in", function () { expect(bru.getVar("ur_publisher_role_id")).to.be.a("string"); });''',
            docs="**What:** search roles by code.")
    request(F, next(s), "SD_PUBLISHER is mapped to DATA_PROVIDER_PUBLISHER", "GET",
            "{{provider_be}}/userApi/tier1/v2/roles/{{ur_publisher_role_id}}/identityAttributes", bearer="{{ur_token}}",
            tests=STATUS.format(200) + f'''
test("DATA_PROVIDER_PUBLISHER", function () {{ expect({codes_of("res.getBody()")}).to.include("DATA_PROVIDER_PUBLISHER"); }});''',
            docs="""
            **What:** the role-to-attribute mapping that lets `provider.user` publish to the federated catalogue.
            Folder 06 sets it (a fresh install has none, finding L44); this request only reads it.""")
    request(F, next(s), "A test role is created", "POST", "{{provider_be}}/userApi/tier1/v2/roles", bearer="{{ur_token}}",
            body=f'{{"code": "{TEST_ROLE}", "name": "Bruno test role", "description": "created and deleted by the Bruno collection SIMPL", "enabled": true}}',
            before=SEND + f'''
// remove a leftover of an aborted run, so the create below can't fail with 409
const auth = {{ Authorization: "Bearer " + bru.getVar("ur_token") }};
const base = bru.interpolate("{{{{provider_be}}}}/userApi/tier1/v2/roles");
const old = await send({{ method: "GET", url: base + "?code={TEST_ROLE}", headers: auth }});
for (const r of ((old.data || {{}}).items || [])) {{
  if (r.code === "{TEST_ROLE}") {{ await send({{ method: "DELETE", url: base + "/" + r.id, headers: auth }}); }}
}}''', after='if (res.getStatus() === 201) { bru.setVar("ur_test_role_id", res.getBody().id); }',
            tests=STATUS.format(201) + f'''
test("role {TEST_ROLE} with an id, enabled", function () {{
  expect(res.getBody().code).to.equal("{TEST_ROLE}");
  expect(res.getBody().id).to.be.a("string");
  expect(res.getBody().enabled).to.equal(true);
}});''', docs="**What:** `POST /roles` (Create-New-Role.feature). Deleted again a few requests later.")
    request(F, next(s), "The test role gets an identity attribute", "PUT",
            "{{provider_be}}/userApi/tier1/v2/roles/{{ur_test_role_id}}/identityAttributes", bearer="{{ur_token}}",
            body='[{"code": "CATALOGUE_SEARCHER"}]', tests=STATUS.format(204),
            docs="**What:** maps the identity attribute CATALOGUE_SEARCHER to the test role; the PUT replaces the role's whole mapping.")
    request(F, next(s), "The test role is mapped to CATALOGUE_SEARCHER", "GET",
            "{{provider_be}}/userApi/tier1/v2/roles/{{ur_test_role_id}}/identityAttributes", bearer="{{ur_token}}",
            tests=STATUS.format(200) + f'''
test("exactly CATALOGUE_SEARCHER", function () {{ expect({codes_of("res.getBody()")}).to.deep.equal(["CATALOGUE_SEARCHER"]); }});''',
            docs="**What:** reads the mapping back (Find-Roles-IdentityAttributes.feature).")
    request(F, next(s), "A second role with the same code is refused", "POST", "{{provider_be}}/userApi/tier1/v2/roles",
            bearer="{{ur_token}}", negative=True,
            body=f'{{"code": "{TEST_ROLE}", "name": "Bruno test role", "description": "duplicate", "enabled": true}}',
            tests=STATUS.format(409), docs="**What:** role codes are unique (Create-New-Role.feature, *Create an existing role*).")
    request(F, next(s), "A role without code and name is refused", "POST", "{{provider_be}}/userApi/tier1/v2/roles",
            bearer="{{ur_token}}", negative=True, body='{"description": "no code, no name"}', tests=STATUS.format(400) + '''
test("the validation errors name code and name", function () {
  const keys = (res.getBody().errors || []).map(function (e) { return e.key; });
  expect(keys).to.include("code"); expect(keys).to.include("name");
});''', docs="**What:** `code`, `name` and `enabled` are required (Create-New-Role.feature, *Create role without name*).")
    token_request(F, next(s), "Onboarder a.w logs in (Provider)", "provider_be", "participant", "{{onboarder_user}}",
                  "ur_onboarder_token", "ONBOARDER_M", "**Who:** `a.w`, ONBOARDER_M only: no right to manage roles.")
    request(F, next(s), "An onboarder may not create roles", "POST", "{{provider_be}}/userApi/tier1/v2/roles",
            bearer="{{ur_onboarder_token}}", negative=True,
            body='{"code": "BRUNO_NOT_ALLOWED", "name": "not allowed", "enabled": true}', tests=STATUS.format(403),
            docs="**What:** creating roles needs T1UAR_M (Create-New-Role.feature, *A user without T1UAR_M role*).")
    request(F, next(s), "The test role is deleted", "DELETE", "{{provider_be}}/userApi/tier1/v2/roles/{{ur_test_role_id}}",
            bearer="{{ur_token}}", tests=STATUS.format(204), docs="**What:** clean-up: `DELETE /roles/{id}` (Delete-Role.feature).")
    request(F, next(s), "The test role is gone", "GET", "{{provider_be}}/userApi/tier1/v2/roles/{{ur_test_role_id}}",
            bearer="{{ur_token}}", tests=STATUS.format(404), docs="**What:** the deleted role is not found any more.")
    # -- the same service on the Consumer: its own Keycloak, users and roles --
    token_request(F, next(s), "Users-and-roles manager t.w logs in (Consumer)", "consumer_be", "participant",
                  "{{t1uar_user}}", "ur_c_token", "T1UAR_M",
                  "**Who:** `t.w`, users-and-roles manager of the **Consumer** (same user name, the Consumer's own realm).")
    request(F, next(s), "The session of t.w at the Consumer", "GET", "{{consumer_be}}/userApi/tier1/v2/user",
            bearer="{{ur_c_token}}", tests=STATUS.format(200) + '''
test("user t.w with role T1UAR_M", function () {
  expect(res.getBody().username).to.equal(bru.interpolate("{{t1uar_user}}"));
  expect(res.getBody().roles).to.include("T1UAR_M");
});''', docs="**Who:** `t.w` → the Consumer's users-and-roles service.")
    request(F, next(s), "The Consumer's users", "GET", "{{consumer_be}}/userApi/tier1/v2/users?username={{onboarder_user}}",
            bearer="{{ur_c_token}}", tests=ITEMS + "\n" + STATUS.format(200) + '''
test("the Consumer's own a.w, with role ONBOARDER_M", function () {
  const u = items(res.getBody());
  expect(u.length).to.equal(1);
  expect(u[0].roles).to.include("ONBOARDER_M");
});''', docs="**What:** user search in the Consumer's realm `participant` (not the Provider's).")
    request(F, next(s), "The Consumer's roles", "GET", "{{consumer_be}}/userApi/tier1/v2/roles?code=SD_CONSUMER",
            bearer="{{ur_c_token}}", after=ITEMS + '''
const r = items(res.getBody()).filter(function (x) { return x.code === "SD_CONSUMER"; })[0];
if (r) { bru.setVar("ur_c_consumer_role_id", r.id); }''', tests=STATUS.format(200) + '''
test("role SD_CONSUMER found", function () { expect(bru.getVar("ur_c_consumer_role_id")).to.be.a("string"); });''',
            docs="**What:** the Consumer's role for catalogue users.")
    request(F, next(s), "SD_CONSUMER is mapped to DATA_SEARCHER and CATALOGUE_SEARCHER", "GET",
            "{{consumer_be}}/userApi/tier1/v2/roles/{{ur_c_consumer_role_id}}/identityAttributes", bearer="{{ur_c_token}}",
            tests=STATUS.format(200) + f'''
test("DATA_SEARCHER and CATALOGUE_SEARCHER", function () {{
  const c = {codes_of("res.getBody()")};
  expect(c).to.include("DATA_SEARCHER"); expect(c).to.include("CATALOGUE_SEARCHER");
}});''', docs="**What:** the mapping that lets `m.b` search the catalogue. Folder 06 sets it (finding L44); read only here.")
    request(F, next(s), "A test role is created at the Consumer", "POST", "{{consumer_be}}/userApi/tier1/v2/roles",
            bearer="{{ur_c_token}}",
            body=f'{{"code": "{TEST_ROLE}", "name": "Bruno test role", "description": "created and deleted by the Bruno collection SIMPL", "enabled": true}}',
            before=SEND + f'''
const auth = {{ Authorization: "Bearer " + bru.getVar("ur_c_token") }};
const base = bru.interpolate("{{{{consumer_be}}}}/userApi/tier1/v2/roles");
const old = await send({{ method: "GET", url: base + "?code={TEST_ROLE}", headers: auth }});
for (const r of ((old.data || {{}}).items || [])) {{
  if (r.code === "{TEST_ROLE}") {{ await send({{ method: "DELETE", url: base + "/" + r.id, headers: auth }}); }}
}}''', after='if (res.getStatus() === 201) { bru.setVar("ur_c_test_role_id", res.getBody().id); }',
            tests=STATUS.format(201) + f'''
test("role {TEST_ROLE} with an id", function () {{ expect(res.getBody().code).to.equal("{TEST_ROLE}"); }});''',
            docs="**What:** the same create round as on the Provider, in the Consumer's own service. Deleted below.")
    request(F, next(s), "A second role with the same code is refused at the Consumer", "POST",
            "{{consumer_be}}/userApi/tier1/v2/roles", bearer="{{ur_c_token}}", negative=True,
            body=f'{{"code": "{TEST_ROLE}", "name": "Bruno test role", "description": "duplicate", "enabled": true}}',
            tests=STATUS.format(409), docs="**What:** role codes are unique per participant.")
    token_request(F, next(s), "Onboarder a.w logs in (Consumer)", "consumer_be", "participant", "{{onboarder_user}}",
                  "ur_c_onboarder_token", "ONBOARDER_M", "**Who:** `a.w` of the Consumer, ONBOARDER_M only.")
    request(F, next(s), "An onboarder may not create roles at the Consumer", "POST", "{{consumer_be}}/userApi/tier1/v2/roles",
            bearer="{{ur_c_onboarder_token}}", negative=True,
            body='{"code": "BRUNO_NOT_ALLOWED", "name": "not allowed", "enabled": true}', tests=STATUS.format(403),
            docs="**What:** creating roles needs T1UAR_M, at the Consumer too.")
    request(F, next(s), "The Consumer's users need a login", "GET", "{{consumer_be}}/userApi/tier1/v2/users",
            negative=True, tests=STATUS.format(401), docs="**What:** no token, no user list.")
    request(F, next(s), "The Consumer's test role is deleted", "DELETE",
            "{{consumer_be}}/userApi/tier1/v2/roles/{{ur_c_test_role_id}}", bearer="{{ur_c_token}}", tests=STATUS.format(204),
            docs="**What:** clean-up.")
    request(F, next(s), "The Consumer's test role is gone", "GET",
            "{{consumer_be}}/userApi/tier1/v2/roles/{{ur_c_test_role_id}}", bearer="{{ur_c_token}}", tests=STATUS.format(404),
            docs="**What:** the deleted role is not found any more.")


def identity_attributes():
    F = "08-Identity-attributes"
    folder(F, 9, f"""
        # 08 · Identity attributes: the Authority's security attributes provider (SAP)

        The **security attributes provider** (`/sapApi`, a Simpl-Open component, not the software company) defines the
        dataspace's identity attributes and assigns them to participants. `m.m` (IATTR_M) of the Authority creates a
        **test attribute** `{TEST_ATTR}`, assigns it to the Data Provider next to its existing attributes, and the
        Provider's users-and-roles manager `t.w` synchronises the dataspace attributes. The Provider's echo then shows
        the new attribute; after that the original assignment is restored, the attribute deleted and the echo checked
        again. A leftover from an aborted run is removed first. Then the **Consumer**: its attributes at the
        Authority, `t.w` synchronises, `a.w`'s echo shows CONSUMER (and is refused the sync). Finally `f.a` (FED_M)
        reads the federation side.

        Reference: official feature files `securityattributesprovider/` (Identity-Attributes, Assign-/Delete-identity-
        attributes-to-onboarded-participant, Get-federation-mapping) and `authenticationprovider/`
        (Participant-agent-synchronizes-identity-attributes).""")
    s = iter(range(1, 100))
    token_request(F, next(s), "Attribute manager m.m logs in (Authority)", "ga", "authority", "{{attribute_manager_user}}",
                  "ia_token", "IATTR_M", "**Who:** `m.m`, identity attribute manager of the Governance Authority.")
    request(F, next(s), "The dataspace's identity attributes", "GET", "{{ga}}/sapApi/tier1/v2/identityAttributes?page=0&pageSize=100",
            bearer="{{ia_token}}", tests=ITEMS + "\n" + STATUS.format(200) + '''
const a = items(res.getBody());
test("the built-in attributes, each with public and federable flags", function () {
  const c = a.map(function (x) { return x.code; });
  ["CONSUMER", "DATA_PROVIDER", "DATA_PROVIDER_PUBLISHER", "DATA_SEARCHER", "CATALOGUE_SEARCHER"].forEach(function (x) { expect(c).to.include(x); });
  a.forEach(function (x) { expect(x.public).to.be.a("boolean"); expect(x.federable).to.be.a("boolean"); });
});''', docs="**Who:** `m.m` → SAP. **What:** all identity attributes (Identity-Attributes.feature).")
    request(F, next(s), "The Provider's participant id (public endpoint)", "GET", "{{provider_be}}/authApi/tier1/v2/identity/participant",
            after='if (res.getStatus() === 200) { bru.setVar("ia_provider_id", res.getBody().participantId); }',
            tests=STATUS.format(200) + '''
test("a participant id", function () { expect(bru.getVar("ia_provider_id")).to.be.a("string"); });''',
            docs="**What:** the Provider publishes its participant id without login; this folder needs it for the SAP calls.")
    request(F, next(s), "The Provider's attributes before the test", "GET",
            "{{ga}}/sapApi/tier1/v2/participants/{{ia_provider_id}}/identityAttributes", bearer="{{ia_token}}",
            after=f'''if (res.getStatus() === 200) {{
  // keep the original assignment (without a leftover test attribute) to restore it at the end
  const keep = res.getBody().filter(function (a) {{ return a.code !== "{TEST_ATTR}"; }}).map(function (a) {{ return {{ code: a.code }}; }});
  bru.setVar("ia_original", JSON.stringify(keep));
  bru.setVar("ia_with_test", JSON.stringify(keep.concat([{{ code: "{TEST_ATTR}" }}])));
}}''', tests=STATUS.format(200) + f'''
test("DATA_PROVIDER is assigned", function () {{ expect({codes_of("res.getBody()")}).to.include("DATA_PROVIDER"); }});''',
            docs="**What:** the attributes the Authority assigned to the Data Provider (from its onboarding template, plus what 06 relies on).")
    request(F, next(s), "A test attribute is created", "POST", "{{ga}}/sapApi/tier1/v2/identityAttributes", bearer="{{ia_token}}",
            body=(f'{{"code": "{TEST_ATTR}", "name": "Bruno test attribute", "description": "created and deleted by the Bruno '
                  'collection SIMPL", "assignableToRoles": true, "enabled": true, "public": false, "federable": false}'),
            before=SEND + f'''
// remove a leftover of an aborted run: unassign it from the Provider, then delete it
const auth = {{ Authorization: "Bearer " + bru.getVar("ia_token"), "Content-Type": "application/json" }};
const sap = bru.interpolate("{{{{ga}}}}/sapApi/tier1/v2");
const all = await send({{ method: "GET", url: sap + "/identityAttributes?page=0&pageSize=100", headers: auth }});
const old = (((all.data || {{}}).items) || []).filter(function (a) {{ return a.code === "{TEST_ATTR}"; }})[0];
if (old) {{
  await send({{ method: "PUT", url: sap + "/participants/" + bru.getVar("ia_provider_id") + "/identityAttributes",
    headers: auth, data: JSON.parse(bru.getVar("ia_original")) }});
  await send({{ method: "DELETE", url: sap + "/identityAttributes/" + old.id, headers: auth }});
}}''', after='if (res.getStatus() === 201) { bru.setVar("ia_test_id", res.getBody().id); }',
            tests=STATUS.format(201) + f'''
test("{TEST_ATTR}: not built in, not used yet", function () {{
  expect(res.getBody().code).to.equal("{TEST_ATTR}");
  expect(res.getBody().builtIn).to.equal(false);
  expect(res.getBody().used).to.equal(false);
}});''', docs="""
            **What:** `POST /identityAttributes` (Identity-Attributes.feature). `public` and `federable` are required
            (400 without them). Not public, not federable: it never leaves this dataspace.""")
    request(F, next(s), "The test attribute is assigned to the Provider", "PUT",
            "{{ga}}/sapApi/tier1/v2/participants/{{ia_provider_id}}/identityAttributes", bearer="{{ia_token}}",
            body="{{ia_with_test}}", tests=STATUS.format(204), docs="""
            **What:** the PUT **replaces** the participant's whole assignment, so the body is the original list plus
            the test attribute (Assign-identity-attributes-to-onboarded-participant.feature).""")
    request(F, next(s), "The Provider now has the test attribute", "GET",
            "{{ga}}/sapApi/tier1/v2/participants/{{ia_provider_id}}/identityAttributes", bearer="{{ia_token}}",
            tests=STATUS.format(200) + f'''
test("{TEST_ATTR} next to DATA_PROVIDER", function () {{
  const c = {codes_of("res.getBody()")};
  expect(c).to.include("{TEST_ATTR}"); expect(c).to.include("DATA_PROVIDER");
}});''', docs="**What:** reads the assignment back.")
    request(F, next(s), "An assigned attribute can't be deleted", "DELETE", "{{ga}}/sapApi/tier1/v2/identityAttributes/{{ia_test_id}}",
            bearer="{{ia_token}}", negative=True, tests=STATUS.format(403) + '''
test("identityAttributeInUse", function () { expect(res.getBody().type).to.contain("identityAttributeInUse"); });''',
            docs="**What:** the SAP refuses to delete an attribute that is assigned to a participant.")
    token_request(F, next(s), "Users-and-roles manager t.w logs in (Provider)", "provider_be", "participant", "{{t1uar_user}}",
                  "ia_provider_t1uar_token", "T1UAR_M", "**Who:** `t.w` of the Data Provider: may synchronise the dataspace attributes.")
    sync_docs = """
            **Who:** `t.w` (T1UAR_M) → the Provider's authentication provider → Authority.

            **What:** refreshes the Provider's local copy of the dataspace's identity attributes
            (Participant-agent-synchronizes-identity-attributes.feature); roles can only be mapped to attributes in that copy."""
    request(F, next(s), "The Provider synchronises the attributes", "POST",
            "{{provider_be}}/authApi/tier1/v2/identityAttributes/synchronize", bearer="{{ia_provider_t1uar_token}}",
            tests=STATUS.format(204), docs=sync_docs)
    request(F, next(s), "The Provider's local copy has the test attribute", "GET",
            "{{provider_be}}/authApi/tier1/v2/identityAttributes", bearer="{{ia_provider_t1uar_token}}",
            tests=ITEMS + "\n" + STATUS.format(200) + f'''
test("{TEST_ATTR} is in the local copy", function () {{ expect({codes_of("items(res.getBody())")}).to.include("{TEST_ATTR}"); }});''',
            docs="**What:** the dataspace attributes as the Provider knows them after the sync.")
    token_request(F, next(s), "Onboarder a.w logs in (Provider)", "provider_be", "participant", "{{onboarder_user}}",
                  "ia_onboarder_token", "ONBOARDER_M", "**Who:** `a.w` of the Data Provider: reads the echo.")
    def echo(present):
        c = codes_of("res.getBody().identityAttributes")
        t = STATUS.format(200) + '\ntest("CONNECTED", function () { expect(res.getBody().connectionStatus).to.equal("CONNECTED"); });\n'
        if present:
            return t + f'test("{TEST_ATTR} is listed", function () {{ expect({c}).to.include("{TEST_ATTR}"); }});'
        return t + (f'test("{TEST_ATTR} is gone, DATA_PROVIDER stays", function () {{\n'
                    f'  expect({c}).to.not.include("{TEST_ATTR}");\n  expect({c}).to.include("DATA_PROVIDER");\n}});')
    request(F, next(s), "The Provider's echo shows the test attribute", "GET", "{{provider_be}}/authApi/tier1/v2/echo",
            bearer="{{ia_onboarder_token}}", tests=echo(True),
            docs="**What:** the echo asks the Authority over tier 2 who the Provider is; the answer carries the newly assigned attribute.")
    request(F, next(s), "An onboarder may not synchronise", "POST", "{{provider_be}}/authApi/tier1/v2/identityAttributes/synchronize",
            bearer="{{ia_onboarder_token}}", negative=True, tests=STATUS.format(403),
            docs="**What:** synchronising needs T1UAR_M (Participant-agent-synchronizes-identity-attributes.feature, *unauthorized*).")
    request(F, next(s), "The original assignment is restored", "PUT",
            "{{ga}}/sapApi/tier1/v2/participants/{{ia_provider_id}}/identityAttributes", bearer="{{ia_token}}",
            body="{{ia_original}}", tests=STATUS.format(204), docs="**What:** clean-up: the Provider gets exactly the attributes it had before (Delete-identity-attributes-to-onboarded-participant.feature).")
    request(F, next(s), "The test attribute is deleted", "DELETE", "{{ga}}/sapApi/tier1/v2/identityAttributes/{{ia_test_id}}",
            bearer="{{ia_token}}", tests=STATUS.format(204), docs="**What:** clean-up: unassigned, so the delete now works.")
    request(F, next(s), "The test attribute is gone", "GET", "{{ga}}/sapApi/tier1/v2/identityAttributes/{{ia_test_id}}",
            bearer="{{ia_token}}", tests=STATUS.format(404), docs="**What:** the deleted attribute is not found any more.")
    request(F, next(s), "The Provider synchronises again", "POST", "{{provider_be}}/authApi/tier1/v2/identityAttributes/synchronize",
            bearer="{{ia_provider_t1uar_token}}", tests=STATUS.format(204), docs=sync_docs)
    request(F, next(s), "The Provider's echo no longer shows it", "GET", "{{provider_be}}/authApi/tier1/v2/echo",
            bearer="{{ia_onboarder_token}}", tests=echo(False),
            docs="**What:** back to the state before this folder.")
    # -- the Consumer: its attributes at the Authority, its sync, its echo --
    request(F, next(s), "The Consumer's participant id (public endpoint)", "GET", "{{consumer_be}}/authApi/tier1/v2/identity/participant",
            after='if (res.getStatus() === 200) { bru.setVar("ia_consumer_id", res.getBody().participantId); }',
            tests=STATUS.format(200) + '''
test("a participant id", function () { expect(bru.getVar("ia_consumer_id")).to.be.a("string"); });''',
            docs="**What:** the Consumer's participant id, published without login.")
    request(F, next(s), "The Consumer's attributes at the Authority", "GET",
            "{{ga}}/sapApi/tier1/v2/participants/{{ia_consumer_id}}/identityAttributes", bearer="{{ia_token}}",
            tests=STATUS.format(200) + f'''
test("CONSUMER, DATA_SEARCHER, CATALOGUE_SEARCHER; not the test attribute, not DATA_PROVIDER", function () {{
  const c = {codes_of("res.getBody()")};
  ["CONSUMER", "DATA_SEARCHER", "CATALOGUE_SEARCHER"].forEach(function (x) {{ expect(c).to.include(x); }});
  expect(c).to.not.include("{TEST_ATTR}"); expect(c).to.not.include("DATA_PROVIDER");
}});''', docs="**Who:** `m.m` → SAP. **What:** the attributes the Authority assigned to the Consumer (from its onboarding template).")
    token_request(F, next(s), "Users-and-roles manager t.w logs in (Consumer)", "consumer_be", "participant", "{{t1uar_user}}",
                  "ia_consumer_t1uar_token", "T1UAR_M", "**Who:** `t.w` of the Consumer: may synchronise the dataspace attributes.")
    request(F, next(s), "The Consumer synchronises the attributes", "POST",
            "{{consumer_be}}/authApi/tier1/v2/identityAttributes/synchronize", bearer="{{ia_consumer_t1uar_token}}",
            tests=STATUS.format(204), docs="**Who:** `t.w` (T1UAR_M) → the Consumer's authentication provider → Authority. **What:** as for the Provider.")
    request(F, next(s), "The Consumer's local copy of the attributes", "GET",
            "{{consumer_be}}/authApi/tier1/v2/identityAttributes", bearer="{{ia_consumer_t1uar_token}}",
            tests=ITEMS + "\n" + STATUS.format(200) + f'''
test("the dataspace's attributes, without the deleted test attribute", function () {{
  const c = {codes_of("items(res.getBody())")};
  ["CONSUMER", "DATA_PROVIDER", "CATALOGUE_SEARCHER"].forEach(function (x) {{ expect(c).to.include(x); }});
  expect(c).to.not.include("{TEST_ATTR}");
}});''', docs="**What:** the dataspace attributes as the Consumer knows them after the sync.")
    token_request(F, next(s), "Onboarder a.w logs in (Consumer)", "consumer_be", "participant", "{{onboarder_user}}",
                  "ia_consumer_onboarder_token", "ONBOARDER_M", "**Who:** `a.w` of the Consumer: reads the echo.")
    request(F, next(s), "The Consumer's echo shows its attributes", "GET", "{{consumer_be}}/authApi/tier1/v2/echo",
            bearer="{{ia_consumer_onboarder_token}}", tests=STATUS.format(200) + f'''
const b = res.getBody();
test("CONNECTED over mTLS", function () {{ expect(b.connectionStatus).to.equal("CONNECTED"); expect(b.mtlsStatus).to.equal("SECURED"); }});
test("CONSUMER, not DATA_PROVIDER", function () {{
  const c = {codes_of("b.identityAttributes")};
  expect(c).to.include("CONSUMER"); expect(c).to.not.include("DATA_PROVIDER");
}});''', docs="**What:** the Authority's answer over tier 2 about who the Consumer is.")
    request(F, next(s), "An onboarder may not synchronise at the Consumer", "POST",
            "{{consumer_be}}/authApi/tier1/v2/identityAttributes/synchronize", bearer="{{ia_consumer_onboarder_token}}",
            negative=True, tests=STATUS.format(403), docs="**What:** synchronising needs T1UAR_M, at the Consumer too.")
    token_request(F, next(s), "Federation manager f.a logs in (Authority)", "ga", "authority", "{{federation_user}}",
                  "ia_fed_token", "FED_M", "**Who:** `f.a`, federation manager of the Governance Authority.")
    request(F, next(s), "The Authority's trusted authorities", "GET",
            "{{ga}}/identityManagementApi/tier1/v2/trustedAuthorities?page=0&pageSize=10", bearer="{{ia_fed_token}}",
            tests=ITEMS + "\n" + STATUS.format(200) + '''
test("a list (empty while the dataspace is not federated)", function () { expect(items(res.getBody())).to.be.an("array"); });''',
            docs="**What:** other Governance Authorities this one trusts (federation); their attributes are mapped to ours per authority.")
    request(F, next(s), "No federation mapping for an unknown authority", "GET",
            f"{{{{ga}}}}/sapApi/tier1/v2/trustedAuthorities/{ZERO}/mapping", bearer="{{ia_fed_token}}", negative=True,
            tests=STATUS.format(404) + '''
test("federationMappingNotFound", function () { expect(res.getBody().type).to.contain("federationMappingNotFound"); });''',
            docs="**What:** `GET /trustedAuthorities/{id}/mapping` (Get-federation-mapping.feature) for an id that doesn't exist.")


def credentials():
    F = "09-Credentials"
    folder(F, 10, """
        # 09 · Credentials: public identity endpoints and the participant's own credential

        Each agent publishes, **without login**, who it is: its dataspace information (Authority), its participant
        profile, its credentials as a **DID document** (`did:web`, JsonWebKey2020) and as a **PEM certificate chain**.
        Other authorities use these to set up federation and to verify signatures. The Authority also publishes its
        public identity attributes. Then, logged in as the Provider's onboarder: the renewal configuration, the
        active credential, the key algorithm and the participant details. The same for the **Consumer** at the end.

        Reference: official feature files `authenticationprovider/` (Agent-publish-its-information-via-public-endpoint,
        Agent-publishes-credentials-as-did-document, -as-pem, Governance-authority-shares-public-dataspace-informations,
        Participant-Tier-2-admin-retrieves-participant-renewal-config, Participant-user-retrieve-active-credential,
        currentKeypairEncryptionAlgorithm, Retrieve-partecipant-details) and `securityattributesprovider/`
        (Authority-publishes-identity-attribute-via-public-endpoint).""")
    s = iter(range(1, 100))
    request(F, next(s), "The Authority's dataspace information is public", "GET", "{{ga}}/authApi/tier1/v2/identity/dataspace",
            smoke=True, tests=STATUS.format(200) + '''
test("a name and a contact email", function () {
  expect(res.getBody().name).to.be.a("string").and.not.empty;
  expect(res.getBody().contactEmail).to.match(/@/);
});''', docs="**Who:** anyone, no token → Authority. **What:** the dataspace's name and contact (set by FED_M with `PUT /identity/dataspace`).")
    request(F, next(s), "The Authority's public identity attributes", "GET", "{{ga}}/sapApi/tier1/v2/publicIdentityAttributes",
            smoke=True, tests=STATUS.format(200) + '''
const a = res.getBody();
test("only public attributes, CONSUMER among them", function () {
  expect(a.length).to.be.at.least(1);
  a.forEach(function (x) { expect(x.public).to.equal(true); });
  expect(a.map(function (x) { return x.code; })).to.include("CONSUMER");
});''', docs="**Who:** anyone → SAP. **What:** the attributes other dataspaces may map in a federation (Authority-publishes-identity-attribute-via-public-endpoint.feature).")
    request(F, next(s), "The Authority's public profile", "GET", "{{ga}}/authApi/tier1/v2/identity/participant", smoke=True,
            after='if (res.getStatus() === 200) { bru.setVar("authority_cert_url", res.getBody().activeCredentialUrl); }',
            tests=STATUS.format(200) + '''
const b = res.getBody();
test("a governance authority", function () { expect(b.isGovernanceAuthority).to.equal(true); });
test("its tier-2 and public gateway URLs", function () {
  expect(b.tierTwoGatewayUrl).to.equal(bru.interpolate("https://{{authority_tier2}}"));
  expect(b.publicGatewayUrl).to.equal(bru.interpolate("{{ga_public}}"));
});
test("a link to the active credential", function () { expect(b.activeCredentialUrl).to.match(/\\/cert\\.pem$/); });''',
            docs="**Who:** anyone → Authority. **What:** participant id, gateway URLs and active credential (Agent-publish-its-information-via-public-endpoint.feature).")
    request(F, next(s), "The Authority's DID document", "GET", "{{ga}}/authApi/tier1/v2/identity/did", smoke=True,
            tests=STATUS.format(200) + '''
const d = res.getBody();
test("did:web of the Authority's public host", function () { expect(d.id).to.equal("did:web:" + bru.interpolate("{{ga_public}}").replace("https://", "")); });
test("one JsonWebKey2020 method pointing at the active certificate", function () {
  expect(d.verificationMethod.length).to.be.at.least(1);
  const m = d.verificationMethod[0];
  expect(m.type).to.equal("JsonWebKey2020");
  expect(m.controller).to.equal(d.id);
  expect(m.publicKeyJwk.x5u).to.equal(bru.getVar("authority_cert_url"));
});''', docs="**What:** the active credential as a DID document (Agent-publishes-credentials-as-did-document.feature); `x5u` links the PEM chain.")
    request(F, next(s), "The Authority's certificate chain as PEM", "GET", "{{authority_cert_url}}", smoke=True,
            tests=STATUS.format(200) + '''
test("a PEM chain of at least two certificates (agent, onboarding CA)", function () {
  const n = (String(res.getBody()).match(/-----BEGIN CERTIFICATE-----/g) || []).length;
  expect(n).to.be.at.least(2);
});''', docs="**What:** `/.well-known/certificates/<id>/cert.pem`, the link from the profile and the DID document (Agent-publishes-credentials-as-pem.feature).")
    request(F, next(s), "No certificate for an unknown credential", "GET", f"{{{{ga}}}}/authApi/tier1/v2/identity/certificates/{ZERO}",
            smoke=True, negative=True, tests=STATUS.format(404),
            docs="**What:** `GET /identity/certificates/{id}` with an id that doesn't exist (Agent-publishes-credentials-as-pem.feature, *Active credential not found*).")
    request(F, next(s), "The Provider's public profile", "GET", "{{provider_be}}/authApi/tier1/v2/identity/participant", smoke=True,
            after='if (res.getStatus() === 200) { bru.setVar("cr_provider_id", res.getBody().participantId); bru.setVar("provider_cert_url", res.getBody().activeCredentialUrl); }',
            tests=STATUS.format(200) + '''
const b = res.getBody();
test("a participant, not an authority", function () { expect(b.isGovernanceAuthority).to.equal(false); });
test("its tier-2 gateway", function () { expect(b.tierTwoGatewayUrl).to.equal(bru.interpolate("https://{{provider_tier2}}")); });''',
            docs="**Who:** anyone → Data Provider. **What:** the same public profile on a participant agent.")
    request(F, next(s), "The Provider's DID document", "GET", "{{provider_be}}/authApi/tier1/v2/identity/did", smoke=True,
            tests=STATUS.format(200) + '''
test("did:web of the Provider, key linked to its active certificate", function () {
  const d = res.getBody();
  expect(d.id).to.equal("did:web:" + bru.interpolate("{{provider_be_public}}").replace("https://", ""));
  expect(d.verificationMethod[0].publicKeyJwk.x5u).to.equal(bru.getVar("provider_cert_url"));
});''', docs="**What:** the Provider's credential as a DID document.")
    request(F, next(s), "The Provider's certificate chain as PEM", "GET", "{{provider_cert_url}}", smoke=True,
            tests=STATUS.format(200) + '''
test("PEM, issued by the Authority's onboarding CA", function () {
  expect(String(res.getBody())).to.contain("-----BEGIN CERTIFICATE-----");
});''', docs="**What:** the Provider's chain, as other participants fetch it to verify its signatures.")
    token_request(F, next(s), "Onboarder a.w logs in (Provider)", "provider_be", "participant", "{{onboarder_user}}",
                  "cr_token", "ONBOARDER_M", "**Who:** `a.w`, tier-2 setup administrator of the Data Provider.")
    request(F, next(s), "The Provider's renewal configuration", "GET", "{{provider_be}}/authApi/tier1/v2/automaticRenewal",
            bearer="{{cr_token}}", tests=STATUS.format(200) + '''
test("says whether automatic renewal is set", function () { expect(res.getBody().set).to.be.a("boolean"); });''',
            docs="""
            **What:** the participant's automatic credential renewal configuration
            (Participant-Tier-2-admin-retrieves-participant-renewal-config.feature). Read only: setting it (`PATCH`)
            would change how the credential is renewed.""")
    request(F, next(s), "The Provider's active credential", "GET", "{{provider_be}}/authApi/tier1/v2/credentials/active",
            bearer="{{cr_token}}", headers=[("Accept", "application/json")], tests=STATUS.format(200) + '''
const c = res.getBody();
test("VALID, with a certificate and a validity period", function () {
  expect(c.status).to.equal("VALID");
  expect(c.content).to.contain("-----BEGIN CERTIFICATE-----");
  expect(new Date(c.expiryDate).getTime()).to.be.above(Date.now());
});''', docs="**What:** the credential the Authority issued at onboarding (Participant-user-retrieve-active-credential.feature). Needs `Accept: application/json` (406 otherwise).")
    request(F, next(s), "The Provider's key algorithm", "GET", "{{provider_be}}/authApi/tier1/v2/keypairs/algorithm",
            bearer="{{cr_token}}", tests=STATUS.format(200) + '''
test("ECDSA P-256 with SHA-256", function () {
  expect(res.getBody().algorithm).to.equal("ECDSA");
  expect(res.getBody().keyLength).to.equal(256);
});''', docs="**What:** the algorithm the agent uses for new keypairs (currentKeypairEncryptionAlgorithm.feature).")
    request(F, next(s), "The Provider's participant details", "GET", "{{provider_be}}/authApi/tier1/v2/participant",
            bearer="{{cr_token}}", tests=STATUS.format(200) + '''
test("Data Provider organisation, same id as the public profile", function () {
  expect(res.getBody().organization).to.equal(bru.interpolate("{{provider_org}}"));
  expect(res.getBody().id).to.equal(bru.getVar("cr_provider_id"));
});''', docs="**What:** the current agent's participant as the Authority knows it (Retrieve-partecipant-details.feature).")
    request(F, next(s), "The renewal configuration needs a login", "GET", "{{provider_be}}/authApi/tier1/v2/automaticRenewal",
            negative=True, tests=STATUS.format(401), docs="**What:** unlike the public identity endpoints, the renewal configuration is behind the tier-1 gateway's token check.")
    # -- the Consumer: public profile, DID, PEM, and its own credential --
    request(F, next(s), "The Consumer's public profile", "GET", "{{consumer_be}}/authApi/tier1/v2/identity/participant", smoke=True,
            after='if (res.getStatus() === 200) { bru.setVar("cr_consumer_id", res.getBody().participantId); bru.setVar("consumer_cert_url", res.getBody().activeCredentialUrl); }',
            tests=STATUS.format(200) + '''
const b = res.getBody();
test("a participant, not an authority", function () { expect(b.isGovernanceAuthority).to.equal(false); });
test("its tier-2 gateway", function () { expect(b.tierTwoGatewayUrl).to.equal(bru.interpolate("https://{{consumer_tier2}}")); });
test("not the Provider", function () { expect(b.participantId).to.not.equal(bru.getVar("cr_provider_id")); });''',
            docs="**Who:** anyone → Consumer. **What:** the Consumer's public profile.")
    request(F, next(s), "The Consumer's DID document", "GET", "{{consumer_be}}/authApi/tier1/v2/identity/did", smoke=True,
            tests=STATUS.format(200) + '''
test("did:web of the Consumer, key linked to its active certificate", function () {
  const d = res.getBody();
  expect(d.id).to.equal("did:web:" + bru.interpolate("{{consumer_be_public}}").replace("https://", ""));
  expect(d.verificationMethod[0].type).to.equal("JsonWebKey2020");
  expect(d.verificationMethod[0].publicKeyJwk.x5u).to.equal(bru.getVar("consumer_cert_url"));
});''', docs="**What:** the Consumer's credential as a DID document.")
    request(F, next(s), "The Consumer's certificate chain as PEM", "GET", "{{consumer_cert_url}}", smoke=True,
            tests=STATUS.format(200) + '''
test("a PEM chain of at least two certificates", function () {
  expect((String(res.getBody()).match(/-----BEGIN CERTIFICATE-----/g) || []).length).to.be.at.least(2);
});''', docs="**What:** the Consumer's chain, as the Provider fetches it to verify the Consumer's signatures.")
    token_request(F, next(s), "Onboarder a.w logs in (Consumer)", "consumer_be", "participant", "{{onboarder_user}}",
                  "cr_c_token", "ONBOARDER_M", "**Who:** `a.w`, tier-2 setup administrator of the Consumer.")
    request(F, next(s), "The Consumer's active credential", "GET", "{{consumer_be}}/authApi/tier1/v2/credentials/active",
            bearer="{{cr_c_token}}", headers=[("Accept", "application/json")], tests=STATUS.format(200) + '''
const c = res.getBody();
test("VALID, with a certificate, not expired", function () {
  expect(c.status).to.equal("VALID");
  expect(c.content).to.contain("-----BEGIN CERTIFICATE-----");
  expect(new Date(c.expiryDate).getTime()).to.be.above(Date.now());
});''', docs="**What:** the credential the Authority issued to the Consumer at onboarding.")
    request(F, next(s), "The Consumer's key algorithm", "GET", "{{consumer_be}}/authApi/tier1/v2/keypairs/algorithm",
            bearer="{{cr_c_token}}", tests=STATUS.format(200) + '''
test("ECDSA P-256 with SHA-256", function () {
  expect(res.getBody().algorithm).to.equal("ECDSA");
  expect(res.getBody().keyLength).to.equal(256);
});''', docs="**What:** the algorithm the Consumer's agent uses for new keypairs.")
    request(F, next(s), "The Consumer's participant details", "GET", "{{consumer_be}}/authApi/tier1/v2/participant",
            bearer="{{cr_c_token}}", tests=STATUS.format(200) + '''
test("Consumer organisation, same id as the public profile", function () {
  expect(res.getBody().organization).to.equal(bru.interpolate("{{consumer_org}}"));
  expect(res.getBody().id).to.equal(bru.getVar("cr_consumer_id"));
});''', docs="**What:** the Consumer as the Authority knows it.")
    request(F, next(s), "The Consumer's renewal configuration needs a login", "GET", "{{consumer_be}}/authApi/tier1/v2/automaticRenewal",
            negative=True, tests=STATUS.format(401), docs="**What:** behind the token check, at the Consumer too.")


def catalogue_negative():
    F = "10-Catalogue-and-contract-negative"
    folder(F, 11, """
        # 10 · Catalogue and contract: search variants and what must fail

        As the Consumer's `m.b`: quick search and advanced search over the federated catalogue, searches without hits,
        the schema versions the catalogue offers, and contract and transfer calls with ids that don't exist. Reads only:
        nothing is created (a transfer for an unknown agreement is refused before anything starts).

        Needs the data-exchange services and at least one published offering (folder 06 publishes one per run).

        Reference: official feature files `catalogue_connector/` (adapterQuickSearch, adapterAdvancedSearch),
        `sdSearch/` (schema), `sdTool/schema`, `edc/contract` (contractNegotiationIdNegative, connectorCatalogAssetsNegative)
        and `edc/transfer` (transfersNegative, transfersIdNegative). The contract manager's
        `/contract/v1/agreements/{id}` (contract/getContractAgreement) is **not routed** through the 4.1 tier-1
        gateways; the agreement lookup here is the contract-consumption negotiation lookup.""")
    s = iter(range(1, 100))
    token_request(F, next(s), "Consumer m.b logs in", "consumer_be", "participant", "{{sd_consumer_user}}", "cn_token",
                  "SD_CONSUMER", "**Who:** `m.b`, catalogue reader and data consumer of the Consumer.")
    search = "{{consumer_be}}/xfsc-advsearch-be"
    request(F, next(s), "Quick search finds the test offerings", "GET", search + "/v1/selfDescriptions?q=SIMPL",
            bearer="{{cn_token}}", after='bru.setVar("cn_quick_total", (res.getBody() || {}).totalCount);',
            tests=STATUS.format(200) + '''
const b = res.getBody();
test("at least one hit, with name, description and quality score", function () {
  expect(b.totalCount).to.be.at.least(1);
  const n = b.items[0].n;
  expect(n.name).to.be.a("string"); expect(n.description).to.be.a("string");
  expect(n.overallScore).to.be.a("number");
});''', docs="**What:** free-text search (`q`) as the catalogue UI's search box (adapterQuickSearch.feature).")
    adv = '{\n  "simpl:GeneralServiceProperties": {\n    "@type": "simpl:GeneralServiceProperties",\n    "name": "%s"\n  }\n}'
    request(F, next(s), "Advanced search by name", "POST", search + "/v1/selfDescriptions/advanced", bearer="{{cn_token}}",
            body=adv % "SIMPL", tests=STATUS.format(200) + '''
const b = res.getBody();
test("hits, every name contains SIMPL", function () {
  expect(b.totalCount).to.be.at.least(1);
  b.items.forEach(function (i) { expect(i.n.name).to.contain("SIMPL"); });
});''', docs="**What:** structured search on `simpl:GeneralServiceProperties` (adapterAdvancedSearch.feature, happy flow).")
    request(F, next(s), "Advanced search by language", "POST", search + "/v1/selfDescriptions/advanced", bearer="{{cn_token}}",
            body='{\n  "simpl:GeneralServiceProperties": {\n    "@type": "simpl:GeneralServiceProperties",\n    "inLanguage": "en"\n  }\n}',
            tests=STATUS.format(200) + '''
test("hits, all in English", function () {
  expect(res.getBody().totalCount).to.be.at.least(1);
  res.getBody().items.forEach(function (i) { expect(i.n.inLanguage).to.equal("en"); });
});''', docs="**What:** another property of the same node: the offering's language.")
    nohit = "zzNoSuchOfferingzz"
    request(F, next(s), "Quick search without hits", "GET", search + "/v1/selfDescriptions?q=" + nohit, bearer="{{cn_token}}",
            negative=True, tests=STATUS.format(200) + '''
test("an empty page, not an error", function () {
  expect(res.getBody().totalCount).to.equal(0);
  expect(res.getBody().items).to.deep.equal([]);
});''', docs="**What:** no match is a 200 with an empty list.")
    request(F, next(s), "Advanced search without hits", "POST", search + "/v1/selfDescriptions/advanced", bearer="{{cn_token}}",
            negative=True, body=adv % nohit, tests=STATUS.format(200) + '''
test("an empty page", function () { expect(res.getBody().totalCount).to.equal(0); });''',
            docs="**What:** the same for the advanced search (adapterAdvancedSearch.feature, negative flow).")
    request(F, next(s), "Quick search needs a search term", "GET", search + "/v1/selfDescriptions", bearer="{{cn_token}}",
            negative=True, tests=STATUS.format(400) + '''
test("names the missing parameter q", function () { expect(JSON.stringify(res.getBody().issues)).to.contain("q"); });''',
            docs="**What:** `q` is required.")
    request(F, next(s), "Advanced search refuses page 0", "POST", search + "/v1/selfDescriptions/advanced?page=0",
            bearer="{{cn_token}}", negative=True, body=adv % "SIMPL", tests=STATUS.format(400),
            docs="**What:** pages start at 1; the Authority's catalogue adapter answers 400, the Consumer passes it on.")
    request(F, next(s), "Search needs a login", "GET", search + "/v1/selfDescriptions?q=SIMPL", negative=True,
            tests=STATUS.format(401), docs="**What:** catalogue search is behind the Consumer's tier-1 gateway.")
    request(F, next(s), "The catalogue's schemas", "GET", search + "/v2/schemas", bearer="{{cn_token}}",
            after='const d = ((res.getBody() || {}).schemas || []).filter(function (x) { return x.id === "DataOffering"; })[0];\n'
                  'if (d) { bru.setVar("cn_schema_version", d.version); }',
            tests=STATUS.format(200) + '''
test("DataOffering with a version", function () { expect(bru.getVar("cn_schema_version")).to.match(/^\\d+$/); });''',
            docs="**What:** the schemas the search UI offers (sdSearch/schema), synchronised from the Authority's Schema Manager (06 uploads DataOffering).")
    request(F, next(s), "A schema version as SHACL", "GET", search + "/v2/schemas/DataOffering/{{cn_schema_version}}",
            bearer="{{cn_token}}", tests=STATUS.format(200) + '''
test("Turtle with the DataOffering node shape", function () {
  const t = String(res.getBody());
  expect(t).to.contain("sh:NodeShape"); expect(t).to.contain("DataOffering");
});''', docs="**What:** `GET /v2/schemas/{id}/{version}`: the shape of exactly that version.")
    token_request(F, next(s), "Publisher provider.user logs in (Provider)", "provider_be", "participant", "{{publisher_user}}",
                  "cn_publisher_token", "SD_PUBLISHER", "**Who:** `provider.user`, publisher of the Data Provider.")
    request(F, next(s), "The same version in the Provider's SD tooling", "GET",
            "{{provider_be}}/sdtooling-api/v2/schemas/DataOffering/{{cn_schema_version}}", bearer="{{cn_publisher_token}}",
            tests=STATUS.format(200) + '''
test("the Provider publishes against the same shape", function () { expect(String(res.getBody())).to.contain("sh:NodeShape"); });''',
            docs="**What:** the SD tooling (sdTool/schema) gets its schemas through the same schema-sync adapter; Provider and Consumer must agree on the version.")
    request(F, next(s), "An unknown schema version", "GET", search + "/v2/schemas/DataOffering/99", bearer="{{cn_token}}",
            negative=True, tests=STATUS.format(404), docs="**What:** a version that was never published: 404 from the schema-sync adapter.")
    request(F, next(s), "An unknown schema", "GET", search + "/v2/schemas/NoSuchSchema/content", bearer="{{cn_token}}",
            negative=True, tests=STATUS.format(404) + '''
test("resourcesNotFound", function () { expect(res.getBody().type).to.contain("resourcesNotFound"); });''',
            docs="**What:** content of a schema that doesn't exist.")
    cc = "{{consumer_be}}/contract-consumption/v1"
    request(F, next(s), "No contract for an unknown negotiation id", "GET", cc + "/contracts/" + ZERO, bearer="{{cn_token}}",
            negative=True, tests=STATUS.format(404),
            docs="**What:** the contract (negotiation and agreement) lookup with an id the Consumer's EDC doesn't know (contractNegotiationIdNegative.feature).")
    request(F, next(s), "No transfer for an unknown id", "GET", cc + "/transfers/" + ZERO, bearer="{{cn_token}}",
            negative=True, tests=STATUS.format(404), docs="**What:** transfer status with an unknown id (transfersIdNegative.feature).")
    request(F, next(s), "A transfer for an unknown agreement is refused", "POST", cc + "/transfers", bearer="{{cn_token}}",
            negative=True, body=('{\n  "contractId": "' + ZERO + '",\n  "providerEndpoint": "https://{{provider_tier2}}/edc/protocol",\n'
                                 '  "templateId": "5",\n  "dataDestination": {\n    "type": "MinioS3",\n    "endpoint": "{{s3_endpoint}}",\n'
                                 '    "bucketName": "{{consumer_bucket}}",\n    "objectName": "received/never.csv"\n  }\n}'),
            tests=STATUS.format(400) + '''
test("no transfer process was started", function () { expect(res.getBody().transferProcessId).to.be.undefined; });''',
            docs="**What:** the Consumer's EDC refuses to start a transfer without a valid contract agreement (transfersNegative.feature).")
    request(F, next(s), "No offer for an unknown asset", "POST", cc + "/connectorCatalog/assets", bearer="{{cn_token}}",
            negative=True, body='{\n  "providerEndpoint": "{{provider_edc}}",\n  "contractDefinitionId": "' + ZERO + '",\n  "assetId": "' + ZERO + '"\n}',
            tests=STATUS.format(200) + '''
test("an empty offer list", function () { expect(res.getBody().offers).to.deep.equal([]); });''',
            docs="**What:** the Provider EDC's catalog has nothing for an unknown asset (connectorCatalogAssetsNegative.feature).")


def consent_and_quality():
    F = "11-Consent-and-quality"
    folder(F, 12, """
        # 11 · Consent management and quality scoring

        Two services the other folders don't touch:
        - **Consent management** of the Data Provider (`/consentManagementApi/tier1/v1`, the API behind
          `participant.fe…/consent-management`): consent assertions of data subjects. `d.c` has CONSENT_M.
        - **Quality scoring** of the Authority, through its tier-1 gateway (`{{ga}}/qss/…`, token of realm `authority`):
          scores a self-description against the schema's metadata quality profile; the catalogue shows these scores
          (`overallScore`). Its own public Ingress was removed on STACKIT (`stackit/05-lockdown-quality-scoring.sh`,
          finding S10): it answered without any token.

        Both exist only once: consent management only in the **Data Provider** agent (the Consumer chart doesn't
        deploy it, and its realm has no CONSENT_M user), quality scoring only at the **Authority**. So this folder has
        no Consumer requests; the Consumer's management APIs are covered in 07–09.

        Reference: official feature files `metadataQuality/metadataQualityQualityScoringService.feature`; the sample
        self-description `tools/quality/selfDescriptionDataOffering.json` is the one that suite uses.""")
    s = iter(range(1, 100))
    request(F, next(s), "Quality scoring is up", "GET", "{{quality_scoring}}/health", smoke=True,
            tests=STATUS.format(200) + '\ntest("UP", function () { expect(res.getBody().status).to.equal("UP"); });',
            docs="**Who:** anyone → Authority's tier-1 gateway → quality scoring service. **What:** only the health check is open without a token.")
    token_request(F, next(s), "Attribute manager m.m logs in (Authority)", "ga", "authority", "{{attribute_manager_user}}",
                  "qs_token", "IATTR_M", "**Who:** `m.m` (IATTR_M), the role the official suite uses for quality scoring.")
    request(F, next(s), "A data offering gets a quality score", "POST", "{{quality_scoring}}/qualityscoring/validate",
            bearer="{{qs_token}}",
            body=open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "quality", "selfDescriptionDataOffering.json")).read(),
            tests=STATUS.format(200) + '''
const g = res.getBody()["@graph"] || [];
function of(t) { return g.filter(function (x) { return x["@type"] === t; }); }
test("rule evaluations and dimension scores", function () {
  expect(of("mqr:RuleEvaluation").length).to.be.at.least(1);
  expect(of("mqr:DimensionScore").length).to.be.at.least(1);
});
test("a profile score with classification and threshold", function () {
  const p = JSON.stringify(of("mqr:ProfileScore"));
  ["classification", "thresholdStatus", "thresholdValue"].forEach(function (k) { expect(p).to.contain(k); });
});''', docs="""
            **What:** `POST /qualityscoring/validate` with the official suite's sample offering: one evaluation per
            rule, a score per dimension and a profile score with classification and threshold.

            Through the gateway: the chart's own public Ingress answered without any token and was removed on STACKIT
            (finding S10).""")
    request(F, next(s), "An empty document is not scored", "POST", "{{quality_scoring}}/qualityscoring/validate", body="{}",
            bearer="{{qs_token}}", negative=True, tests=STATUS.format(400) + '''
test("explains that the input can't be identified", function () { expect(res.getBody().detail).to.contain("could not be identified"); });''',
            docs="**What:** an empty JSON object has no resource to score (feature: *Validate empty JSON-LD negative flow*; 4.1 words the message differently).")
    request(F, next(s), "Quality scoring needs a login", "POST", "{{quality_scoring}}/qualityscoring/validate", body="{}",
            negative=True, tests=STATUS.format(401),
            docs="**What:** the lock-down itself: without a token the gateway refuses before the service sees the request.")
    token_request(F, next(s), "Onboarder a.w logs in (Provider)", "provider_be", "participant", "{{onboarder_user}}",
                  "qs_provider_token", "ONBOARDER_M", "**Who:** `a.w` of the Data Provider: a valid token, but from another agent.")
    request(F, next(s), "A Provider token is refused", "POST", "{{quality_scoring}}/qualityscoring/validate", body="{}",
            bearer="{{qs_provider_token}}", negative=True, tests=STATUS.format(401),
            docs="**What:** the Authority's gateway only accepts tokens of its own Keycloak (realm `authority`).")
    token_request(F, next(s), "Consent manager d.c logs in (Provider)", "provider_be", "participant", "{{consent_user}}",
                  "cm_token", "CONSENT_M", "**Who:** `d.c`, consent manager of the Data Provider.")
    request(F, next(s), "The Provider's consent assertions", "GET",
            "{{provider_be}}/consentManagementApi/tier1/v1/consentAssertions?page=0&pageSize=10", bearer="{{cm_token}}",
            tests=ITEMS + "\n" + STATUS.format(200) + '''
test("a paged list", function () {
  expect(items(res.getBody())).to.be.an("array");
  expect(res.getBody().total).to.be.a("number");
});''', docs="**Who:** `d.c` → consent management. **What:** the consent assertions the Provider holds (empty on a fresh install).")
    request(F, next(s), "Consent management needs a login", "GET", "{{provider_be}}/consentManagementApi/tier1/v1/consentAssertions",
            negative=True, tests=STATUS.format(401), docs="**What:** behind the tier-1 gateway's token check.")
    token_request(F, next(s), "Onboarder a.w logs in (Provider)", "provider_be", "participant", "{{onboarder_user}}",
                  "cm_onboarder_token", "ONBOARDER_M", "**Who:** `a.w`: no consent role.")
    request(F, next(s), "An onboarder may not read consents", "GET", "{{provider_be}}/consentManagementApi/tier1/v1/consentAssertions",
            bearer="{{cm_onboarder_token}}", negative=True, tests=STATUS.format(403),
            docs="**What:** reading consent assertions needs CONSENT_M.")


# ---- 12-13: load (run many times in parallel inside the cluster: load/run-load.sh) ---------------------------
PICK = '''const hits = ((res.getBody() || {}).items || []).filter(function (h) { return h && h.n && h.n.claimsGraphUri; });
const hit = hits[Math.floor(Math.random() * hits.length)];
bru.setVar("load_hits", hits.length);
if (hit) { bru.setVar("load_resource_id", encodeURIComponent([].concat(hit.n.claimsGraphUri)[0])); }'''


def load_data_exchange():
    F = "12-Load-data-exchange"
    folder(F, 13, """
        # 12 · Load: one real data exchange per run

        One run = one complete exchange between the Consumer and the Data Provider, exactly as a user does it:
        log in, search the catalogue, open a **random** published offering, ask the Provider's EDC for it,
        negotiate a contract until FINALIZED, transfer the data into the Consumer's Garage bucket until COMPLETED.

        Built to be repeated: `load/run-load.sh` runs this folder N times in each of P pods **inside the cluster**
        (environment `dev01-incluster`, service DNS, nothing over the internet). Each transfer writes its own object
        `received/load/<pod>-<timestamp>.csv`, so runs never collide.

        **Needs:** at least one published offering (run 06 once: it publishes `SIMPL<nnn>`), and the Stage 9
        onboarding of both participants (tier 2 and EDC up). Every request shows up in Kibana: dashboard
        *Simpl · Data access audit and breach detection*; under heavy load the *Request spike* alert rule fires
        on purpose.""")
    s = iter(range(1, 100))
    token_request(F, next(s), "Consumer m.b logs in", "consumer_be", "participant", "{{sd_consumer_user}}",
                  "load_token", "SD_CONSUMER", "**Who:** `m.b`, data consumer. Logs in on every run, like a real user.")
    request(F, next(s), "The Consumer searches the catalogue", "GET",
            "{{consumer_be}}/xfsc-advsearch-be/v1/selfDescriptions?q={{load_query}}", bearer="{{load_token}}",
            after=PICK, tests=STATUS.format(200) + '''
test("at least one offering to exchange", function () { expect(bru.getVar("load_hits")).to.be.at.least(1); });''',
            docs="**What:** quick search for `{{load_query}}`; one of the hits is picked at random, so parallel runs spread over all offerings.")
    request(F, next(s), "The Consumer opens the offering", "GET",
            "{{consumer_be}}/xfsc-advsearch-be/v1/selfDescriptions/{{load_resource_id}}", bearer="{{load_token}}",
            after=(FIND + '\nconst reg = find(res.getBody(), "simpl:edcRegistration") || {};\n'
                   'bru.setVar("load_asset_id", reg["simpl:assetId"]);\n'
                   'bru.setVar("load_contract_definition_id", reg["simpl:contractDefinitionId"]);\n'
                   'bru.setVar("load_offer_edc", find(res.getBody(), "simpl:providerEndpointURL"));'),
            tests=STATUS.format(200) + '\ntest("EDC asset and contract definition", function () {\n'
                                       '  expect(bru.getVar("load_asset_id")).to.be.a("string").and.not.empty;\n'
                                       '  expect(bru.getVar("load_contract_definition_id")).to.be.a("string").and.not.empty;\n});',
            docs="**What:** the offering's `simpl:edcRegistration` (asset, contract definition) and the Provider's EDC address.")
    offer = ('{\n  "providerEndpoint": "{{load_offer_edc}}",\n  "contractDefinitionId": "{{load_contract_definition_id}}",\n'
             '  "assetId": "{{load_asset_id}}"\n}')
    request(F, next(s), "The Provider EDC offers the asset", "POST",
            "{{consumer_be}}/contract-consumption/v1/connectorCatalog/assets", bearer="{{load_token}}", body=offer,
            tests=STATUS.format(200) + '\ntest("at least one offer", function () { expect((res.getBody().offers || []).length).to.be.at.least(1); });',
            docs="**What:** Consumer EDC → Provider EDC catalog request (DSP over tier-2 mTLS).")
    request(F, next(s), "The contract negotiation starts", "POST", "{{consumer_be}}/contract-consumption/v1/contracts",
            bearer="{{load_token}}", body=offer,
            after='if ([200, 201].includes(res.getStatus())) { bru.setVar("load_negotiation_id", res.getBody().contractNegotiationId); }',
            tests=('test("200/201", function () { expect([200, 201]).to.include(res.getStatus()); });\n'
                   'test("a negotiation id", function () { expect(bru.getVar("load_negotiation_id")).to.be.a("string"); });'),
            docs="**What:** a new contract negotiation for every run (no reuse of agreements: real load on both EDCs).")
    seq = next(s)
    request(F, seq, "The contract is agreed", "GET", "{{consumer_be}}/contract-consumption/v1/contracts/{{load_negotiation_id}}",
            bearer="{{load_token}}", before="await bru.sleep(2000);",
            after=(poll(30, "load_contract_polls", '["FINALIZED", "TERMINATED"].includes(state)', f"{seq:02d}-The contract is agreed") + '\n'
                   'if (state === "FINALIZED") { const b = res.getBody(); bru.setVar("load_contract_id", b.contractAgreementId);'
                   ' bru.setVar("load_provider_dsp", b.counterPartyAddress); }'),
            tests=last_round("load_contract_polls", STATUS.format(200) + '\ntest("FINALIZED (polls up to 30 times, 2 s apart)", function () { expect(res.getBody().state).to.equal("FINALIZED"); });'),
            docs="**What:** polls until FINALIZED.")
    request(F, next(s), "A destination template for S3", "GET",
            "{{consumer_be}}/contract-consumption/v1/resourceAddresses/sharingMethods/MINIO_S3/templates?offeringType=DATA",
            bearer="{{load_token}}",
            after='const t = [].concat(res.getBody() || [])[0]; if (t) { bru.setVar("load_template_id", String(t.id)); }',
            tests=STATUS.format(200) + '\ntest("a template", function () { expect(bru.getVar("load_template_id")).to.be.a("string"); });',
            docs="**What:** the S3 destination template (Garage speaks the MinIO S3 API).")
    request(F, next(s), "The transfer starts", "POST", "{{consumer_be}}/contract-consumption/v1/transfers", bearer="{{load_token}}",
            before='bru.setVar("load_object", "received/load/" + bru.interpolate("{{process.env.HOSTNAME}}") + "-" + Date.now() + ".csv");',
            body=('{\n  "contractId": "{{load_contract_id}}",\n  "providerEndpoint": "{{load_provider_dsp}}",\n  "templateId": "{{load_template_id}}",\n'
                  '  "dataDestination": {\n    "type": "MinioS3",\n    "endpoint": "{{s3_endpoint}}",\n'
                  '    "bucketName": "{{consumer_bucket}}",\n    "objectName": "{{load_object}}",\n'
                  '    "deprovisioningEnabled": "false"\n  }\n}'),
            after='if ([200, 201].includes(res.getStatus())) { bru.setVar("load_transfer_id", res.getBody().transferProcessId); }',
            tests=('test("200/201", function () { expect([200, 201]).to.include(res.getStatus()); });\n'
                   'test("a transfer process id", function () { expect(bru.getVar("load_transfer_id")).to.be.a("string"); });'),
            docs="**What:** the Provider's EDC pushes the offering's object into `{{consumer_bucket}}/{{load_object}}`.")
    seq = next(s)
    request(F, seq, "The transfer is completed", "GET", "{{consumer_be}}/contract-consumption/v1/transfers/{{load_transfer_id}}",
            bearer="{{load_token}}", before="await bru.sleep(2000);",
            after=poll(30, "load_transfer_polls", '["COMPLETED", "FINALIZED", "TERMINATED"].includes(state)',
                       f"{seq:02d}-The transfer is completed"),
            tests=last_round("load_transfer_polls", STATUS.format(200) + '\ntest("COMPLETED (polls up to 30 times, 2 s apart)", function () {\n'
                                                    '  expect(["COMPLETED", "FINALIZED"]).to.include(res.getBody().state);\n});'),
            docs="**What:** polls until COMPLETED: one more object in the Consumer's bucket.")


def load_catalogue_search():
    F = "13-Load-catalogue-search"
    folder(F, 14, """
        # 13 · Load: catalogue browsing (read only)

        What many users do most of the time: log in, search, open offerings, look at schemas. Reads only, no EDC.
        `load/run-load.sh --folder 13-Load-catalogue-search`.""")
    s = iter(range(1, 100))
    token_request(F, next(s), "Consumer m.b logs in", "consumer_be", "participant", "{{sd_consumer_user}}",
                  "browse_token", "SD_CONSUMER", "**Who:** `m.b`, data consumer.")
    for q in ("{{load_query}}", "data", "test"):
        request(F, next(s), f"Quick search for {q.strip('{}')}", "GET",
                f"{{{{consumer_be}}}}/xfsc-advsearch-be/v1/selfDescriptions?q={q}", bearer="{{browse_token}}",
                after=PICK, tests=STATUS.format(200), docs=f"**What:** quick search `{q}` in the federated catalogue.")
    request(F, next(s), "Open a random offering", "GET",
            "{{consumer_be}}/xfsc-advsearch-be/v1/selfDescriptions/{{load_resource_id}}", bearer="{{browse_token}}",
            tests='test("200, or nothing to open", function () { expect(bru.getVar("load_resource_id") ? [200] : [200, 400, 404]).to.include(res.getStatus()); });',
            docs="**What:** details of a random hit of the last search.")
    request(F, next(s), "The catalogue schemas", "GET", "{{consumer_be}}/xfsc-advsearch-be/v2/schemas", bearer="{{browse_token}}",
            tests=STATUS.format(200), docs="**What:** the schemas the catalogue offers for advanced search.")


if __name__ == "__main__":
    build()
