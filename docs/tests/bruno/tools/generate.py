#!/usr/bin/env python3
"""Generates the SIMPL Bruno collection (OpenCollection YAML): python3 tools/generate.py .

Simpl-Open 4.1 (Hamburg): Governance Authority, Data Provider and Consumer agents, IAA components
(Keycloak, tier-1 gateway, onboarding, identity provider, authentication provider, security attributes
provider) and tier-2 mTLS. Not to be mixed up with the Tractus-X collections: different components,
different APIs, different versions.
"""
import glob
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
               "06-Data-exchange": ["dataexchange"]}
COMPONENTS = [("/auth/realms", ["keycloak"]), ("/onboardingManagementApi", ["onboarding"]),
              ("/onboardingApplicantApi", ["onboarding"]), ("/sapApi", ["security-attributes"]),
              ("/identityManagementApi", ["identity-provider"]), ("/identityApplicantApi", ["identity-provider"]),
              ("/authApi", ["authentication-provider"]), ("/userApi", ["users-roles"]),
              ("/fc/", ["federated-catalogue"]), ("/sdtooling-api", ["sd-tooling"]), ("/xfsc-advsearch-be", ["catalogue-search"]),
              ("/contract-consumption", ["contract", "edc"])]


def tags_for(folder, url):
    tags = list(FOLDER_TAGS.get(folder, []))
    tags.append("negative" if folder == "05-Refusals" else "positive")
    for part, comps in COMPONENTS:
        if part in url:
            tags += comps
    return list(dict.fromkeys(tags))


def request(folder, seq, name, method, url, *, bearer=None, headers=(), body=None, text=None, form=None, before=None,
            after=None, tests=None, docs="", multipart=None):
    lines = ["info:", f"  name: {seq:02d}-{name}", "  type: http", f"  seq: {seq}", "  tags:"]
    lines += [f"    - {tag}" for tag in tags_for(folder, url)]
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
    lines += ["", "settings:", "  encodeUrl: false", "  timeout: 0", "  followRedirects: true", "  maxRedirects: 5", "",
              "docs: |-", block(docs, 2), ""]
    with out(os.path.join(OUT, folder, f"{seq:02d}-{name}.yml")) as f:
        f.write("\n".join(lines))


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


def token_request(folder_name, seq, name, base, realm, user, var, role, docs):
    request(folder_name, seq, name, "POST", f"{{{{{base}}}}}/auth/realms/{realm}/protocol/openid-connect/token",
            form=[("grant_type", "password"), ("client_id", "{{client_id}}"), ("username", user),
                  ("password", "{{demo_password}}")],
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
        f.write("opencollection: 1.0.0\n\ninfo:\n  name: SIMPL\nbundled: false\nextensions:\n  bruno:\n"
                "    ignore:\n      - node_modules\n      - .git\n\nrequest:\n  auth:\n    type: none\n\ndocs:\n"
                "  content: |-\n" + block(open(os.path.join(OUT, "tools", "OVERVIEW.md")).read(), 4) +
                "\n  type: text/markdown\n")
    envs = {
        "simpl-local": ("simpl.test", "SIMPL_LOCAL_PASSWORD", "local kind lab (../simpl-open/local-install)",
                        "http://s3.s3.svc.cluster.local:8333", "simpl-provider-edc", "simpl-consumer-edc"),
        "simpl-stackit": ("simplhack.runs.onstackit.cloud", "SIMPL_STACKIT_PASSWORD", "STACKIT SKE cluster simplhack",
                          "https://object.storage.eu01.onstackit.cloud", "simplhack-provider-edc", "simplhack-consumer-edc"),
    }
    os.makedirs(os.path.join(OUT, "environments"), exist_ok=True)
    for env, (domain, pw, what, s3, pbucket, cbucket) in envs.items():
        v = [("domain", domain), ("ga", "https://authority.be.authority.{{domain}}"),
             ("provider_be", "https://participant.be.provider.{{domain}}"),
             ("consumer_be", "https://participant.be.consumer.{{domain}}"),
             ("client_id", "frontend-cli"), ("t2iaa_user", "e.j"), ("notary_user", "m.t"), ("onboarder_user", "a.w"),
             ("applicant_provider", "applicant.provider@{{domain}}"),
             ("applicant_consumer", "applicant.consumer@{{domain}}"),
             ("provider_tier2", "tls.participant.provider.{{domain}}"),
             ("consumer_tier2", "tls.participant.consumer.{{domain}}"),
             ("authority_tier2", "tls.authority.authority.{{domain}}"),
             ("provider_edc", "https://tls.participant.provider.{{domain}}/edc"),
             ("schema_admin_user", "ga.manager"), ("publisher_user", "provider.user"), ("t1uar_user", "t.w"),
             ("sd_consumer_user", "m.b"),
             ("s3_endpoint", s3), ("provider_bucket", pbucket), ("consumer_bucket", cbucket),
             ("sample_object", "simpl-sample.csv"),
             ("demo_password", "{{process.env." + pw + "}}")]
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
  expect(res.getBody().issuer).to.equal(bru.interpolate("{{{{{base}}}}}/auth/realms/{realm}"));
}});''', docs=f"""
            **Who:** anyone → {who} (`{{{{{base}}}}}`).

            **What:** the OpenID discovery document of Keycloak realm `{realm}`, served through the agent's tier-1 gateway.

            **Look at:** `issuer` must be the public URL; a wrong `domainSuffix` or a missing ingress shows here first.""")
    request("00-Preflight", 5, "The gateway refuses a call without a token", "GET",
            "{{ga}}/onboardingManagementApi/v1/onboardingProcedureTemplates",
            tests=STATUS.format(401), docs="""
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
                  "applicant_provider_token", "APPLICANT", "**Who:** the Data Provider's applicant, realm `onboarding` (self-registered; role APPLICANT by default).")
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
test("Local Data Provider: APPROVED", function () { expect(org("Local Data Provider").status.value).to.equal("APPROVED"); });
test("Local Consumer: APPROVED", function () { expect(org("Local Consumer").status.value).to.equal("APPROVED"); });
test("each has a participant id", function () {
  expect(org("Local Data Provider").participantId).to.be.a("string");
  expect(org("Local Consumer").participantId).to.be.a("string");
  bru.setVar("provider_participant_id", org("Local Data Provider").participantId);
  bru.setVar("consumer_participant_id", org("Local Consumer").participantId);
});''', docs="""
            **Who:** `m.t` (NOTARY) → onboarding service.

            **What:** the requests the applicants submitted and the notary approved. Approval creates the participant
            in the identity provider; its id is kept for 04.""")
    request("02-Governance-Authority", 6, "The participants and their active credentials", "GET",
            "{{ga}}/identityManagementApi/tier1/v2/participants?page=0&size=50", bearer="{{notary_token}}",
            tests=ITEMS + "\n" + STATUS.format(200) + '''
const orgs = items(res.getBody()).map(function (p) { return p.organization; });
test("Authority, Local Data Provider and Local Consumer", function () {
  ["Local Data Provider", "Local Consumer"].forEach(function (x) { expect(orgs).to.include(x); });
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
test("the Authority answers", function () { expect(res.getBody().organization).to.equal("Authority"); });''',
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
  "organization": "Local Data Provider",
  "participantType": { "id": "{{data_provider_type_id}}" },
  "applicant": { "firstName": "Lab", "lastName": "Applicant", "email": "{{applicant_provider}}" }
}''', tests=STATUS.format(409), docs="**Who:** the Provider's applicant, already onboarded. **What:** one request per applicant.")
    request("05-Refusals", 6, "Ping to an unknown participant fails", "GET",
            "{{provider_be}}/authApi/tier1/v2/ping?fqdn=tls.unknown.{{domain}}", bearer="{{provider_token}}",
            tests='''
test("an error, not 200", function () { expect(res.getStatus()).to.not.equal(200); });''',
            docs="**What:** tier-2 only reaches gateways that resolve and present an Authority-issued certificate.")
    data_exchange()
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
        # 06 · Data exchange: publish, find, contract, transfer (Simpl 4.1)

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
                       ("description", "text", "Simpl 4.1 data offering shape (sdtooling-sd-schemas)"),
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
    "simpl:serviceAccessPoint": uri(bru.interpolate("https://participant.fe.provider.{{domain}}")), "simpl:keywords": ["test"] }),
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
            before=('const fin = bru.getVar("sd_finalized");\n'
                    'if (!fin) { throw new Error("The previous step (finalized) did not return a signed self-description."); }\n'
                    'req.setBody(fin);'),
            tests=STATUS.format(200) + '''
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


if __name__ == "__main__":
    build()
