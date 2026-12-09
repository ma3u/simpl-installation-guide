#!/usr/bin/env python3
"""Build Kibana dashboards for Simpl-Open data sharing and auditing.

Writes simpl-dashboards.ndjson next to this script. Import it with
Stack Management > Saved objects > Import, or with the API:

    curl -u elastic:$PW -H 'kbn-xsrf: true' \
      -F file=@simpl-dashboards.ndjson \
      'https://<kibana>/api/saved_objects/_import?overwrite=true'

The dashboards reuse the data views that eck-monitoring (0.9.x) loads:
  business-logs   8fb2ef7f-dfa5-4b7a-8792-48083812a9c7
  technical-logs  51dec46a-a4ef-4f74-a997-851bd2164f4f
Fields come from the index templates business-template / technical-template
and from the Logstash beats pipeline of the R4.0 monitoring stack.
"""
import json
import uuid
from pathlib import Path

BUSINESS_DV = "8fb2ef7f-dfa5-4b7a-8792-48083812a9c7"
TECHNICAL_DV = "51dec46a-a4ef-4f74-a997-851bd2164f4f"
NS = uuid.UUID("6f1c3b52-6a0e-4d0e-9a51-5e1a7c0d2b11")


def uid(*parts):
    """Stable ids, so re-importing overwrites instead of duplicating."""
    return str(uuid.uuid5(NS, "/".join(parts)))


# ---------------------------------------------------------------- columns
def col_count(label="Events", kql=None):
    c = {"label": label, "dataType": "number", "operationType": "count",
         "isBucketed": False, "scale": "ratio", "sourceField": "___records___",
         "params": {"emptyAsNull": False}, "customLabel": True}
    if kql:
        c["filter"] = {"query": kql, "language": "kuery"}
    return c


def col_unique(field, label):
    return {"label": label, "dataType": "number", "operationType": "unique_count",
            "isBucketed": False, "scale": "ratio", "sourceField": field,
            "params": {"emptyAsNull": False}, "customLabel": True}


def col_avg(field, label):
    return {"label": label, "dataType": "number", "operationType": "average",
            "isBucketed": False, "scale": "ratio", "sourceField": field,
            "params": {"emptyAsNull": True}, "customLabel": True}


def col_terms(field, label, order_col, size=10, other=True):
    return {"label": label, "dataType": "string", "operationType": "terms",
            "isBucketed": True, "scale": "ordinal", "sourceField": field,
            "customLabel": True,
            "params": {"size": size, "orderBy": {"type": "column", "columnId": order_col},
                       "orderDirection": "desc", "otherBucket": other,
                       "missingBucket": False, "parentFormat": {"id": "terms"},
                       "include": [], "exclude": [], "includeIsRegex": False,
                       "excludeIsRegex": False}}


def col_date(interval="auto"):
    return {"label": "@timestamp", "dataType": "date", "operationType": "date_histogram",
            "isBucketed": True, "scale": "interval", "sourceField": "@timestamp",
            "params": {"interval": interval, "includeEmptyRows": True, "dropPartials": False}}


def col_sum_bytes(field, label):
    return {"label": label, "dataType": "number", "operationType": "sum",
            "isBucketed": False, "scale": "ratio", "sourceField": field, "customLabel": True,
            "params": {"emptyAsNull": False, "format": {"id": "bytes", "params": {"decimals": 1}}}}


def col_last_seen():
    return {"label": "Last seen", "dataType": "date", "operationType": "max",
            "isBucketed": False, "scale": "ratio", "sourceField": "@timestamp",
            "customLabel": True, "params": {"emptyAsNull": True}}


def data_view(key, title, name, runtime):
    """Own data view with runtime fields, so the upstream loader cannot overwrite it."""
    return {
        "id": uid("data-view", key), "type": "index-pattern", "managed": False,
        "coreMigrationVersion": "8.8.0", "typeMigrationVersion": "8.0.0", "references": [],
        "attributes": {"title": title, "name": name, "timeFieldName": "@timestamp",
                       "allowNoIndex": True, "fieldAttrs": "{}", "fieldFormatMap": "{}",
                       "sourceFilters": "[]", "fields": "[]",
                       "runtimeFieldMap": json.dumps(runtime)}}


# ----------------------------------------------------------------- panels
GREEN, AMBER, RED = "#54B399", "#F5A700", "#BD271E"


def traffic(amber, red=None, worst=RED):
    """Colour by value: below `amber` green, from `amber` amber, from `red` red (red=None: amber means `worst`)."""
    starts = [(0, GREEN), (amber, AMBER if red else worst)] + ([(red, RED)] if red else [])
    top = starts[-1][0] * 2 or 1
    return {"type": "palette", "name": "custom", "params": {
        "name": "custom", "reverse": False, "rangeType": "number", "rangeMin": 0, "rangeMax": top,
        "progression": "fixed", "continuity": "above", "maxSteps": 5, "steps": len(starts),
        "colorStops": [{"color": c, "stop": v} for v, c in starts],
        "stops": [{"color": c, "stop": (starts[i + 1][0] if i + 1 < len(starts) else top)}
                  for i, (v, c) in enumerate(starts)]}}


class Dash:
    def __init__(self, key, title, description):
        self.id = uid("dashboard", key)
        self.key = key
        self.title = title
        self.description = description
        self.panels = []
        self.refs = []
        self.y = 0
        self.row = []  # pending (w, h) placements in the current row
        self.x = 0
        self.row_h = 0

    def _place(self, w, h):
        if self.x + w > 48:
            self.y += self.row_h
            self.x, self.row_h = 0, 0
        g = {"x": self.x, "y": self.y, "w": w, "h": h}
        self.x += w
        self.row_h = max(self.row_h, h)
        return g

    def newline(self):
        if self.x:
            self.y += self.row_h
            self.x, self.row_h = 0, 0

    def _lens(self, name, w, h, title, vis_type, dv, columns, order, visualization,
              query="", hide_title=False):
        pid = uid(self.key, "panel", name)
        layer = uid(self.key, "layer", name)
        g = self._place(w, h)
        g["i"] = pid
        ref_name = f"indexpattern-datasource-layer-{layer}"
        self.refs.append({"id": dv, "name": f"{pid}:{ref_name}", "type": "index-pattern"})
        vis = visualization(layer)
        self.panels.append({
            "type": "lens", "panelIndex": pid, "gridData": g, "title": title,
            "embeddableConfig": {
                "enhancements": {"dynamicActions": {"events": []}},
                "hidePanelTitles": hide_title, "syncColors": False, "syncCursor": True,
                "syncTooltips": False, "filters": [],
                "query": {"query": "", "language": "kuery"},
                "attributes": {
                    "title": title, "visualizationType": vis_type, "type": "lens",
                    "references": [{"id": dv, "name": ref_name, "type": "index-pattern"}],
                    "state": {
                        "visualization": vis,
                        "query": {"query": query, "language": "kuery"},
                        "filters": [],
                        "datasourceStates": {
                            "formBased": {"layers": {layer: {
                                "columns": columns, "columnOrder": order,
                                "sampling": 1, "ignoreGlobalFilters": False,
                                "incompleteColumns": {}}}},
                            "indexpattern": {"layers": {}},
                            "textBased": {"layers": {}}},
                        "internalReferences": [], "adHocDataViews": {}}}}})

    def metric(self, name, title, dv, column, query="", w=9, h=7, palette=None):
        cid = uid(self.key, name, "m")
        column = dict(column, label=title, customLabel=True)
        self._lens(name, w, h, title, "lnsMetric", dv, {cid: column}, [cid],
                   lambda layer: dict({"layerId": layer, "layerType": "data",
                                       "metricAccessor": cid},
                                      **({"palette": palette, "applyColorTo": "background"} if palette else {})),
                   query=query, hide_title=True)

    def bars_over_time(self, name, title, dv, split_field, split_label, query="",
                       w=30, h=14, size=10, series="bar_stacked", interval="auto",
                       metric=None):
        d, c, s = (uid(self.key, name, x) for x in ("d", "c", "s"))
        cols = {d: col_date(interval), c: metric or col_count(),
                s: col_terms(split_field, split_label, c, size)}
        self._lens(name, w, h, title, "lnsXY", dv, cols, [s, d, c],
                   lambda layer: {
                       "legend": {"isVisible": True, "position": "right"},
                       "valueLabels": "hide", "preferredSeriesType": series,
                       "fittingFunction": "Zero" if series == "line" else "None",
                       "axisTitlesVisibilitySettings": {"x": False, "yLeft": False, "yRight": True},
                       "layers": [{"layerId": layer, "accessors": [c], "position": "top",
                                   "seriesType": series, "showGridlines": False,
                                   "layerType": "data", "xAccessor": d, "splitAccessor": s}]},
                   query=query)

    def donut(self, name, title, dv, field, label, query="", w=18, h=14, size=10):
        c, s = uid(self.key, name, "c"), uid(self.key, name, "s")
        cols = {s: col_terms(field, label, c, size), c: col_count()}
        self._lens(name, w, h, title, "lnsPie", dv, cols, [s, c],
                   lambda layer: {"shape": "donut", "layers": [{
                       "layerId": layer, "primaryGroups": [s], "metrics": [c],
                       "numberDisplay": "percent", "categoryDisplay": "default",
                       "legendDisplay": "default", "nestedLegend": False,
                       "layerType": "data"}]},
                   query=query)

    def table(self, name, title, dv, groups, metrics, query="", w=24, h=14):
        """groups: [(field, label, size)], metrics: [(key, column)]; sorted by first metric."""
        pals = {uid(self.key, name, "m", m[0]): m[2] for m in metrics if len(m) > 2}
        metrics = [m[:2] for m in metrics]
        mids = [uid(self.key, name, "m", k) for k, _ in metrics]
        cols, order = {}, []
        for i, (field, label, size) in enumerate(groups):
            gid = uid(self.key, name, "g", str(i))
            cols[gid] = col_terms(field, label, mids[0], size, other=False)
            order.append(gid)
        for mid, (_, column) in zip(mids, metrics):
            cols[mid] = column
            order.append(mid)
        self._lens(name, w, h, title, "lnsDatatable", dv, cols, order,
                   lambda layer: {"layerId": layer, "layerType": "data",
                                  "columns": [dict({"columnId": x, "isTransposed": False},
                                                   **({"colorMode": "cell", "palette": pals[x]} if x in pals else {}))
                                              for x in order],
                                  "rowHeight": "single", "headerRowHeight": "single"},
                   query=query)

    def markdown(self, name, text, w=48, h=6):
        pid = uid(self.key, "panel", name)
        g = self._place(w, h)
        g["i"] = pid
        self.panels.append({
            "type": "visualization", "panelIndex": pid, "gridData": g,
            "embeddableConfig": {
                "hidePanelTitles": True,
                "enhancements": {"dynamicActions": {"events": []}},
                "savedVis": {"id": "", "title": "", "description": "", "type": "markdown",
                             "uiState": {},
                             "params": {"fontSize": 11, "openLinksInNewTab": True,
                                        "markdown": text},
                             "data": {"aggs": [], "searchSource": {"query": {"query": "", "language": "kuery"}, "filter": []}}}}})

    def search(self, search_obj, w=48, h=18):
        pid = uid(self.key, "panel", search_obj["id"])
        g = self._place(w, h)
        g["i"] = pid
        self.panels.append({"type": "search", "panelIndex": pid, "gridData": g,
                            "embeddableConfig": {"enhancements": {"dynamicActions": {"events": []}}},
                            "panelRefName": f"panel_{pid}"})
        self.refs.append({"id": search_obj["id"], "name": f"{pid}:panel_{pid}", "type": "search"})

    def to_obj(self):
        ids = [p["panelIndex"] for p in self.panels]
        assert len(ids) == len(set(ids)), f"duplicate panel ids in {self.key}"
        return {
            "id": self.id, "type": "dashboard", "managed": False,
            "coreMigrationVersion": "8.8.0", "typeMigrationVersion": "10.3.0",
            "references": self.refs,
            "attributes": {
                "title": self.title, "description": self.description,
                "timeRestore": True, "timeFrom": "now-7d", "timeTo": "now",
                "refreshInterval": {"pause": False, "value": 60000},
                "optionsJSON": json.dumps({"useMargins": True, "syncColors": False,
                                           "syncCursor": True, "syncTooltips": False,
                                           "hidePanelTitles": False}),
                "panelsJSON": json.dumps(self.panels),
                "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps(
                    {"query": {"query": "", "language": "kuery"}, "filter": []})}}}


def saved_search(key, title, dv, columns, query):
    return {
        "id": uid("search", key), "type": "search", "managed": False,
        "coreMigrationVersion": "8.8.0", "typeMigrationVersion": "10.5.0",
        "references": [{"id": dv, "name": "kibanaSavedObjectMeta.searchSourceJSON.index",
                        "type": "index-pattern"}],
        "attributes": {
            "title": title, "description": "", "columns": columns,
            "sort": [["@timestamp", "desc"]], "grid": {}, "hideChart": False,
            "isTextBasedQuery": False,
            "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps({
                "query": {"query": query, "language": "kuery"}, "filter": [],
                "indexRefName": "kibanaSavedObjectMeta.searchSourceJSON.index"})}}}


# ---------------------------------------------------------------- content
FAIL = 'customFields.http.status : "FAILURE"'
DATA_COMPONENTS = ("edc-connector-adapter", "contract-consumer", "contract-dataprovider",
                   "contract-consumption-be-api", "xsfc-advsearch-be", "signer",
                   "sd-creation-wizard-api", "sd-creation-wizard-api-validation")
ONBOARDING_COMPONENTS = ("onboarding", "identity-provider", "users-roles",
                         "security-attributes-provider", "authentication-provider")


def kql_in(field, values):
    return f"{field} : (" + " or ".join(f'"{v}"' for v in values) + ")"


objects = []

# 1. Data sharing overview ------------------------------------------------
s_business = saved_search(
    "business-trail", "Simpl · Business event trail", BUSINESS_DV,
    ["origin", "destination", "businessOperation", "messageType", "user",
     "http.status", "customFields.http.status", "http.executionTime", "correlationId"], "")
s_data_err = saved_search(
    "data-exchange-errors", "Simpl · Data-exchange component errors", TECHNICAL_DV,
    ["kubernetes.namespace", "kubernetes.container.name", "level", "message", "error.type"],
    kql_in("kubernetes.container.name.keyword", DATA_COMPONENTS) + ' and level.keyword : ("ERROR" or "WARN")')
objects += [s_business, s_data_err]

d = Dash("data-sharing", "Simpl · Data sharing overview",
         "Business events from the tier-1/tier-2 gateways, contract services and identity "
         "provider (business-logs), plus errors of the data-exchange components.")
d.markdown("intro",
           "**What this shows.** Every business event that a Simpl agent logs with level `BUSINESS` "
           "(tier-1/tier-2 gateways, contract consumer/provider, identity provider): who talked to whom "
           "(`origin` → `destination`), which operation, the outcome, and the `correlationId` that ties "
           "the steps of one exchange together. **Empty until participants are onboarded (Stage 9) and "
           "exchange data (Stage 13).** Click a `correlationId` in the trail to follow one exchange end to end."
           "  \n**Colours:** 🟥 red = look here first · 🟧 amber = worth a look · 🟩 green = fine.",
           w=48, h=6)
d.metric("events", "Business events", BUSINESS_DV, col_count("Business events"))
d.metric("failed", "Failed exchanges", BUSINESS_DV, col_count("Failed", FAIL), palette=traffic(1, 10))
d.metric("tx", "Exchanges (correlation IDs)", BUSINESS_DV, col_unique("correlationId", "Exchanges"))
d.metric("users", "Active users", BUSINESS_DV, col_unique("user", "Users"), w=9)
d.metric("origins", "Participants sending", BUSINESS_DV, col_unique("origin", "Origins"), w=12)
d.newline()
d.bars_over_time("ops", "Business operations over time", BUSINESS_DV,
                 "businessOperation", "Operation")
d.donut("types", "Message types", BUSINESS_DV, "messageType", "Message type")
d.newline()
d.table("flows", "Data flows between participants", BUSINESS_DV,
        [("origin", "Origin", 20), ("destination", "Destination", 20)],
        [("n", col_count("Events")), ("f", col_count("Failed", FAIL), traffic(1, 10)),
         ("t", col_avg("http.executionTime", "Avg time (ms)"), traffic(1000, 5000))])
d.table("opstable", "Operations: volume, failures, latency", BUSINESS_DV,
        [("businessOperation", "Operation", 25)],
        [("n", col_count("Events")), ("f", col_count("Failed", FAIL), traffic(1, 10)),
         ("t", col_avg("http.executionTime", "Avg time (ms)"), traffic(1000, 5000))])
d.newline()
d.bars_over_time("outcome", "Outcome over time (SUCCESS / FAILURE)", BUSINESS_DV,
                 "customFields.http.status", "Outcome", w=24, h=12, size=3)
d.table("status", "HTTP status by operation", BUSINESS_DV,
        [("http.status", "HTTP status", 10), ("businessOperation", "Operation", 10)],
        [("n", col_count("Events"))], w=24, h=12)
d.newline()
d.search(s_business)
d.newline()
d.table("dataerr", "Errors and warnings in data-exchange components", TECHNICAL_DV,
        [("kubernetes.container.name.keyword", "Component", 10),
         ("error.type.keyword", "Error type", 10)],
        [("n", col_count("Log lines"), traffic(1, 50))],
        query=kql_in("kubernetes.container.name.keyword", DATA_COMPONENTS)
        + ' and level.keyword : ("ERROR" or "WARN")', w=48, h=12)
d.search(s_data_err, h=14)
objects.append(d.to_obj())

# 2. Audit: identity and access --------------------------------------------
KC = "type.keyword : *"
s_kc = saved_search(
    "keycloak-events", "Simpl · Keycloak audit events", TECHNICAL_DV,
    ["type", "realmName", "clientId", "username", "userId", "ipAddress", "auth_method",
     "grant_type", "error.message", "kubernetes.namespace"], KC)
objects.append(s_kc)
a = Dash("audit-identity", "Simpl · Audit – identity and access",
         "Keycloak login and token events from every agent (technical-logs): who signed in, "
         "from where, to which realm and client, and which attempts failed.")
a.markdown("intro",
           "**Audit questions:** Who signed in, when, from which IP, to which realm/client? Which sign-ins "
           "failed, and is anyone guessing passwords? Source: Keycloak events of the Authority and "
           "participant agents (field `type`: LOGIN, LOGIN_ERROR, CODE_TO_TOKEN, LOGOUT, …). "
           "Time range defaults to the last 7 days."
           "  \n**Colours:** 🟥 red = look here first · 🟧 amber = worth a look · 🟩 green = fine.", w=48, h=5)
a.metric("ok", "Successful sign-ins", TECHNICAL_DV, col_count("Sign-ins", 'type.keyword : "LOGIN"'), query=KC, w=12)
a.metric("fail", "Failed sign-ins", TECHNICAL_DV, col_count("Failed", 'type.keyword : *ERROR*'), query=KC, w=12,
         palette=traffic(1, 50))
a.metric("users", "Distinct users", TECHNICAL_DV, col_unique("username", "Users"), query=KC, w=12)
a.metric("ips", "Distinct source IPs", TECHNICAL_DV, col_unique("ipAddress", "IPs"), query=KC, w=12)
a.newline()
a.bars_over_time("types", "Keycloak events over time", TECHNICAL_DV, "type.keyword", "Event type",
                 query=KC, w=30)
a.donut("realms", "Events by realm", TECHNICAL_DV, "realmName", "Realm", query=KC)
a.newline()
a.table("failed", "Failed sign-ins by user and source IP", TECHNICAL_DV,
        [("username", "User", 20), ("ipAddress", "Source IP", 20)],
        [("n", col_count("Failures"), traffic(1, 6))], query="type.keyword : *ERROR*")
a.table("clients", "Sign-ins by realm and client", TECHNICAL_DV,
        [("realmName", "Realm", 10), ("clientId", "Client", 15)],
        [("n", col_count("Events")), ("u", col_unique("username", "Users"))], query=KC)
a.newline()
a.search(s_kc)
objects.append(a.to_obj())

# 3. Audit: onboarding and participant lifecycle -----------------------------
ONB = kql_in("kubernetes.container.name.keyword", ONBOARDING_COMPONENTS)
API = ONB + " and http.method : *"
s_onb = saved_search(
    "onboarding-api", "Simpl · Onboarding and IAA API calls", TECHNICAL_DV,
    ["kubernetes.namespace", "kubernetes.container.name", "http.method", "http.action",
     "level", "message"], API)
s_onb_err = saved_search(
    "onboarding-errors", "Simpl · Onboarding and IAA errors", TECHNICAL_DV,
    ["kubernetes.namespace", "kubernetes.container.name", "level", "error.type", "error.message",
     "message"], ONB + ' and level.keyword : ("ERROR" or "WARN")')
objects += [s_onb, s_onb_err]
o = Dash("audit-onboarding", "Simpl · Audit – onboarding and participant lifecycle",
         "API calls, errors and warnings of the Authority and participant IAA services: onboarding, "
         "identity provider (credentials), users and roles, security attributes, authentication provider.")
o.markdown("intro",
           "**Audit questions:** Which onboarding and identity operations ran (requests, approvals, CSR "
           "upload, credential issuance, role changes), in which agent, and what failed? "
           "Source: request logs of `onboarding`, `identity-provider`, `users-roles`, "
           "`security-attributes-provider` and `authentication-provider` in every namespace."
           "  \n**Colours:** 🟥 red = look here first · 🟧 amber = worth a look · 🟩 green = fine.", w=48, h=5)
o.metric("calls", "API calls", TECHNICAL_DV, col_count("Calls"), query=API, w=12)
o.metric("writes", "Changing calls (POST/PUT/PATCH/DELETE)", TECHNICAL_DV,
         col_count("Writes", 'http.method : ("POST" or "PUT" or "PATCH" or "DELETE")'), query=API, w=12)
o.metric("errors", "Errors", TECHNICAL_DV, col_count("Errors", 'level.keyword : "ERROR"'), query=ONB, w=12,
         palette=traffic(1, 10))
o.metric("warns", "Warnings", TECHNICAL_DV, col_count("Warnings", 'level.keyword : "WARN"'), query=ONB, w=12,
         palette=traffic(1, worst=AMBER))
o.newline()
o.bars_over_time("bycomp", "API calls over time by service", TECHNICAL_DV,
                 "kubernetes.container.name.keyword", "Service", query=API, w=30)
o.donut("byns", "Calls by agent (namespace)", TECHNICAL_DV, "kubernetes.namespace.keyword",
        "Agent", query=API)
o.newline()
o.table("endpoints", "Operations called (method and endpoint)", TECHNICAL_DV,
        [("http.method", "Method", 6), ("http.action", "Endpoint", 25)],
        [("n", col_count("Calls"))], query=API, w=30, h=16)
o.table("errs", "Errors by service and type", TECHNICAL_DV,
        [("kubernetes.container.name.keyword", "Service", 10),
         ("error.type.keyword", "Error type", 10)],
        [("n", col_count("Errors"), traffic(1, 10))], query=ONB + ' and level.keyword : "ERROR"', w=18, h=16)
o.newline()
o.search(s_onb, h=16)
o.newline()
o.search(s_onb_err, h=14)
objects.append(o.to_obj())

# 4. Data access audit and breach detection ----------------------------------
# Own data view on business-logs with runtime fields:
#   data_resource  path of the requested resource (http.action without host and query)
#   hour_of_day    hour (UTC) of the event, for off-hours access
#   denied         true for 401/403 answers (access attempts that were refused)
RUNTIME = {
    "data_resource": {"type": "keyword", "script": {"source": (
        "if (doc.containsKey('http.action') && doc['http.action'].size() > 0) {"
        " String a = doc['http.action'].value; int q = a.indexOf('?');"
        " if (q > 0) { a = a.substring(0, q); }"
        " int s = a.indexOf('://');"
        " if (s > 0) { int p = a.indexOf('/', s + 3); a = p > 0 ? a.substring(p) : '/'; }"
        " emit(a); }")}},
    "hour_of_day": {"type": "long", "script": {"source": (
        "emit(doc['@timestamp'].value.getHour());")}},
    "denied": {"type": "boolean", "script": {"source": (
        "if (doc.containsKey('http.status') && doc['http.status'].size() > 0) {"
        " String s = doc['http.status'].value; emit(s == '401' || s == '403'); }")}},
}
dv_audit = data_view("business-audit", "business-logs", "Simpl · business events (audit)", RUNTIME)
AUDIT_DV = dv_audit["id"]
objects.append(dv_audit)

dv_alerts = data_view("security-alerts", "simpl-security-alerts", "Simpl · security alerts (Group 1)", {})
ALERTS_DV = dv_alerts["id"]
objects.append(dv_alerts)
s_alerts = saved_search(
    "security-alerts", "Simpl · Breach alerts fired", ALERTS_DV,
    ["signal", "severity", "alertId", "reason", "message", "rows"], "")
objects.append(s_alerts)

s_access = saved_search(
    "data-access-trail", "Simpl · Data access trail (who, what, when)", AUDIT_DV,
    ["origin", "user", "userIp", "destination", "businessOperation", "data_resource",
     "http.method", "http.status", "http.responseSize", "correlationId"], "")
objects.append(s_access)

b = Dash("data-access-audit", "Simpl · Data access audit and breach detection",
         "Answers: who accessed our data, which data was used most, and is any participant "
         "pulling data abnormally? Default range: last 7 days. Source: business-logs "
         "(tier-1/tier-2 gateways and contract services of every agent).")
b.markdown("intro",
           "**1. Who is accessing our data?** → *Access by participant* (origin, user, source IP, volume, last seen).  \n"
           "**2. Which data is used most?** → *Most used data* (resource path from `http.action`, by requests and by bytes) and *Operations*.  \n"
           "**3. Any sign of a breach?** Look for: a participant whose curve jumps in *Requests per participant per hour*; "
           "a high number in *Distinct resources per participant* (one partner touching everything = scraping); "
           "many *Denied (401/403)* answers (probing); large *Bytes delivered*; activity in *Off-hours (22–06 UTC)*.  \n"
           "Click any participant to filter the whole dashboard. Empty until participants exchange data (Stages 9 and 13).  \n"
           "**Colours:** 🟥 red = look here first (an alert fired, many denials, scraping-level breadth) · "
           "🟧 amber = worth a look · 🟩 green = fine. Start with the top row.",
           w=48, h=8)
# Alerts raised by the breach rules (build_alert_rules.py -> index simpl-security-alerts)
b.metric("alerts-n", "Breach alerts fired", ALERTS_DV, col_count("Alerts"), w=10, h=9, palette=traffic(1))
b.table("alerts", "Breach alerts by signal and participant (Kibana alert rules)", ALERTS_DV,
        [("signal", "Signal", 10), ("severity", "Severity", 5), ("alertId", "Participant / IP", 20)],
        [("n", col_count("Alerts"), traffic(1)), ("l", col_last_seen())], w=38, h=9)
b.newline()
b.metric("req", "Requests (7 days)", AUDIT_DV, col_count("Requests"), w=10)
b.metric("who-n", "Participants accessing", AUDIT_DV, col_unique("origin", "Participants"), w=10)
b.metric("res", "Distinct data resources", AUDIT_DV, col_unique("data_resource", "Resources"), w=10)
b.metric("bytes", "Data delivered", AUDIT_DV, col_sum_bytes("http.responseSize", "Bytes"), w=9)
b.metric("denied", "Denied (401/403)", AUDIT_DV, col_count("Denied", "denied : true"), w=9, palette=traffic(1, 10))
b.newline()
b.newline()
# Question 1
b.table("who", "1 · Access by participant", AUDIT_DV,
        [("origin", "Participant (origin)", 25), ("user", "User", 10)],
        [("n", col_count("Requests")),
         ("r", col_unique("data_resource", "Distinct resources"), traffic(10, 25)),
         ("b", col_sum_bytes("http.responseSize", "Bytes delivered")),
         ("d", col_count("Denied", "denied : true"), traffic(1, 10)),
         ("l", col_last_seen())], w=30, h=15)
b.table("ips", "1 · Source IPs per participant", AUDIT_DV,
        [("origin", "Participant", 15), ("userIp", "Source IP", 10)],
        [("n", col_count("Requests"))], w=18, h=15)
b.newline()
# Question 2
b.table("top-res", "2 · Most used data (by requests)", AUDIT_DV,
        [("data_resource", "Resource", 20)],
        [("n", col_count("Requests")), ("p", col_unique("origin", "Participants")),
         ("b", col_sum_bytes("http.responseSize", "Bytes delivered"))], w=24, h=15)
b.table("top-ops", "2 · Operations used", AUDIT_DV,
        [("businessOperation", "Operation", 15), ("messageType", "Message type", 10)],
        [("n", col_count("Requests")), ("p", col_unique("origin", "Participants"))], w=24, h=15)
b.newline()
# Question 3
b.bars_over_time("rate", "3 · Requests per participant per hour (look for spikes)", AUDIT_DV,
                 "origin", "Participant", w=48, h=14, series="line", interval="1h")
b.table("breadth", "3 · Distinct resources per participant (scraping indicator)", AUDIT_DV,
        [("origin", "Participant", 15)],
        [("r", col_unique("data_resource", "Distinct resources"), traffic(10, 25)),
         ("n", col_count("Requests")),
         ("b", col_sum_bytes("http.responseSize", "Bytes delivered"))], w=16, h=14)
b.table("probe", "3 · Denied and failed requests per participant (probing)", AUDIT_DV,
        [("origin", "Participant", 15), ("http.status", "HTTP status", 8)],
        [("n", col_count("Requests"), traffic(1, 10))],
        query='denied : true or customFields.http.status : "FAILURE"', w=16, h=14)
b.table("night", "3 · Off-hours access 22–06 UTC", AUDIT_DV,
        [("origin", "Participant", 10), ("hour_of_day", "Hour (UTC)", 10)],
        [("n", col_count("Requests"), traffic(1, 20))],
        query="hour_of_day >= 22 or hour_of_day < 6", w=16, h=14)
b.newline()
b.bars_over_time("volume", "3 · Data delivered per participant per hour", AUDIT_DV,
                 "origin", "Participant", w=48, h=12, interval="1h",
                 metric=col_sum_bytes("http.responseSize", "Bytes delivered"))
b.newline()
b.search(s_access)
b.newline()
b.search(s_alerts, h=14)
objects.append(b.to_obj())

# Tags ------------------------------------------------------------------------
SIMPL_TAG = "588fa1a6-4f7c-448c-9a5c-54a0f82a4307"  # tag "simpl" that eck-monitoring creates


def tag(key, name, color, description=""):
    return {"id": SIMPL_TAG if key == "simpl" else uid("tag", key), "type": "tag",
            "managed": False, "references": [],
            "coreMigrationVersion": "8.8.0", "typeMigrationVersion": "8.0.0",
            "attributes": {"name": name, "description": description, "color": color}}


TAGS = {t[0]: tag(*t) for t in [
    ("simpl", "simpl", "#6ab8de"),
    ("group1", "Group 1", "#e7664c", "Built by hackathon Group 1 (dev01, R4.0)"),
    ("data-exchange", "Data exchange", "#54b399",
     "Data shared between participants (tier-1/tier-2 gateways, contracts)"),
    ("uc-access", "Use case: data access audit", "#6092c0", "Who accessed which data, and how much"),
    ("uc-breach", "Use case: breach detection", "#bd271e",
     "Spikes, scraping, probing, bulk downloads, off-hours access"),
    ("uc-sharing", "Use case: data sharing", "#d6bf57", "Flows, operations and failures of data exchanges"),
    ("uc-identity", "Use case: identity audit", "#9170b8", "Keycloak sign-ins and failed sign-ins"),
    ("uc-onboarding", "Use case: onboarding audit", "#ca8eae",
     "Onboarding and participant lifecycle operations"),
]}
SHARING = ["group1", "data-exchange", "uc-sharing"]
ACCESS = ["group1", "data-exchange", "uc-access", "uc-breach"]
TAGGING = {
    d.id: ["simpl"] + SHARING, s_business["id"]: SHARING, s_data_err["id"]: SHARING,
    a.id: ["simpl", "group1", "uc-identity"], s_kc["id"]: ["group1", "uc-identity"],
    o.id: ["simpl", "group1", "uc-onboarding"], s_onb["id"]: ["group1", "uc-onboarding"],
    s_onb_err["id"]: ["group1", "uc-onboarding"],
    b.id: ["simpl"] + ACCESS, s_access["id"]: ACCESS,
    s_alerts["id"]: ["group1", "data-exchange", "uc-breach"], ALERTS_DV: ["group1", "uc-breach"],
}
for obj in objects:
    for k in TAGGING.get(obj["id"], []):
        tid = TAGS[k]["id"]
        obj["references"].append({"type": "tag", "id": tid, "name": f"tag-ref-{tid}"})
objects = list(TAGS.values()) + objects

out = Path(__file__).with_name("simpl-dashboards.ndjson")
out.write_text("".join(json.dumps(x) + "\n" for x in objects))
print(f"wrote {out} with {len(objects)} objects")
for x in objects:
    if x["type"] == "dashboard":
        print(f"  {x['attributes']['title']}: {len(json.loads(x['attributes']['panelsJSON']))} panels, id {x['id']}")
