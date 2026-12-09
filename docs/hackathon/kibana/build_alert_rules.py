#!/usr/bin/env python3
"""Kibana alert rules for data-breach signals in Simpl-Open (Group 1).

Writes install-alert-rules.sh next to this script. Run it where curl can reach
Kibana and Elasticsearch, for example inside the Kibana pod's metricbeat sidecar:

    kubectl -n common01 exec -i <kibana-pod> -c metricbeat -- sh -s < install-alert-rules.sh

It is idempotent: it creates the index, the connector and the rules with fixed
IDs, or updates them when they exist. Tune the thresholds below.

Every rule is an Elasticsearch query rule in ES|QL mode on business-logs
(Keycloak rule: technical-logs) and raises one alert per participant (row).
Alerts appear in Stack Management > Alerts and are written to the index
simpl-security-alerts (shown on the "Data access audit and breach detection"
dashboard).
"""
import json
import uuid
from pathlib import Path

NS = uuid.UUID("6f1c3b52-6a0e-4d0e-9a51-5e1a7c0d2b11")
INDEX = "simpl-security-alerts"
CONNECTOR_ID = str(uuid.uuid5(NS, "connector/security-alerts-index"))
TAGS = ["simpl", "Group 1", "Data exchange", "Use case: breach detection"]

# Thresholds per participant (origin). Hackathon defaults; tune for production.
SPIKE_REQUESTS_PER_HOUR = 300
SCRAPE_DISTINCT_RESOURCES_PER_HOUR = 25
PROBE_DENIED_PER_15M = 10
BULK_MEGABYTES_PER_HOUR = 500
OFF_HOURS_REQUESTS_PER_HOUR = 20      # 22:00-06:00 UTC
BRUTE_FAILED_LOGINS_PER_15M = 5       # per source IP

RESOURCE = ('EVAL resource = REPLACE(REPLACE(http.action, "^[a-zA-Z]+://[^/]+", ""), '
            '"[?].*$", "")')


def rid(key):
    return str(uuid.uuid5(NS, "rule/" + key))


RULES = [
    dict(key="spike", severity="high", window=(1, "h"), every="5m",
         name="Simpl · G1 breach · Request spike per participant",
         why=f"A participant sent more than {SPIKE_REQUESTS_PER_HOUR} requests in 1 hour.",
         esql=("FROM business-logs | WHERE origin IS NOT NULL"
               " | STATS requests = COUNT(*), resources = COUNT_DISTINCT(http.action) BY origin"
               f" | WHERE requests > {SPIKE_REQUESTS_PER_HOUR} | SORT requests DESC | LIMIT 50")),
    dict(key="scrape", severity="critical", window=(1, "h"), every="5m",
         name="Simpl · G1 breach · Scraping (too many distinct resources)",
         why=(f"A participant touched more than {SCRAPE_DISTINCT_RESOURCES_PER_HOUR} distinct "
              "data resources in 1 hour, which looks like an attempt to pull everything."),
         esql=(f"FROM business-logs | WHERE origin IS NOT NULL | {RESOURCE}"
               " | STATS resources = COUNT_DISTINCT(resource), requests = COUNT(*) BY origin"
               f" | WHERE resources > {SCRAPE_DISTINCT_RESOURCES_PER_HOUR}"
               " | SORT resources DESC | LIMIT 50")),
    dict(key="probe", severity="high", window=(15, "m"), every="5m",
         name="Simpl · G1 breach · Probing (denied 401/403)",
         why=f"A participant got more than {PROBE_DENIED_PER_15M} denied answers (401/403) in 15 minutes.",
         esql=('FROM business-logs | WHERE http.status IN ("401", "403") AND origin IS NOT NULL'
               " | STATS denied = COUNT(*), source_ips = COUNT_DISTINCT(userIp) BY origin"
               f" | WHERE denied > {PROBE_DENIED_PER_15M} | SORT denied DESC | LIMIT 50")),
    dict(key="bulk", severity="high", window=(1, "h"), every="5m",
         name="Simpl · G1 breach · Bulk download (data volume)",
         why=f"More than {BULK_MEGABYTES_PER_HOUR} MB was delivered to one participant in 1 hour.",
         esql=("FROM business-logs | WHERE origin IS NOT NULL"
               " | STATS bytes = SUM(http.responseSize), requests = COUNT(*) BY origin"
               " | EVAL megabytes = ROUND(TO_DOUBLE(bytes) / 1048576, 1)"
               f" | WHERE megabytes > {BULK_MEGABYTES_PER_HOUR} | SORT megabytes DESC | LIMIT 50")),
    dict(key="night", severity="medium", window=(1, "h"), every="15m",
         name="Simpl · G1 breach · Off-hours access (22–06 UTC)",
         why=f"A participant sent more than {OFF_HOURS_REQUESTS_PER_HOUR} requests between 22:00 and 06:00 UTC.",
         esql=('FROM business-logs | EVAL hour = DATE_EXTRACT("HOUR_OF_DAY", @timestamp)'
               " | WHERE (hour >= 22 OR hour < 6) AND origin IS NOT NULL"
               " | STATS requests = COUNT(*) BY origin"
               f" | WHERE requests > {OFF_HOURS_REQUESTS_PER_HOUR} | SORT requests DESC | LIMIT 50")),
    dict(key="brute", severity="high", window=(15, "m"), every="5m",
         name="Simpl · G1 breach · Failed sign-ins (password guessing)",
         why=f"More than {BRUTE_FAILED_LOGINS_PER_15M} failed Keycloak sign-ins from one IP in 15 minutes.",
         # Participant Keycloak logs only have `type` parsed; ipAddress/username/realmName stay in `message`,
         # so they are extracted here (works for the Authority's logs too).
         esql=('FROM technical-logs | WHERE type.keyword LIKE "*_ERROR" AND message LIKE "*ipAddress=*"'
               ' | GROK message "realmName=\\"%{DATA:kc_realm}\\".*ipAddress=\\"%{DATA:kc_ip}\\".*username=\\"%{DATA:kc_user}\\""'
               " | WHERE kc_ip IS NOT NULL"
               " | STATS failures = COUNT(*), users = COUNT_DISTINCT(kc_user) BY ipAddress = kc_ip, realmName = kc_realm"
               f" | WHERE failures > {BRUTE_FAILED_LOGINS_PER_15M} | SORT failures DESC | LIMIT 50")),
]


def rule_body(r, create=True):
    size, unit = r["window"]
    doc = {
        "signal": r["key"], "severity": r["severity"], "group": "Group 1",
        "ruleName": "{{rule.name}}", "ruleId": "{{rule.id}}", "alertId": "{{alert.id}}",
        "reason": r["why"], "message": "{{context.message}}",
        "rows": "{{#context.hits}}{{_source}}\n{{/context.hits}}",
        "link": "{{context.link}}",
    }
    body = {
        "name": r["name"], "tags": TAGS + [f"signal:{r['key']}", f"severity:{r['severity']}"],
        "schedule": {"interval": r["every"]},
        "params": {
            "searchType": "esqlQuery", "esqlQuery": {"esql": r["esql"]},
            "timeField": "@timestamp", "timeWindowSize": size, "timeWindowUnit": unit,
            "threshold": [0], "thresholdComparator": ">", "size": 100,
            "groupBy": "row", "aggType": "count", "excludeHitsFromPreviousRun": True,
            "sourceFields": []},
        "actions": [{
            "group": "query matched", "id": CONNECTOR_ID,
            "frequency": {"summary": False, "notify_when": "onActionGroupChange", "throttle": None},
            "params": {"documents": [doc]}}],
    }
    if create:
        body.update({"rule_type_id": ".es-query", "consumer": "stackAlerts", "enabled": True})
    return body


INDEX_BODY = {"mappings": {"properties": {
    "@timestamp": {"type": "date"}, "signal": {"type": "keyword"}, "severity": {"type": "keyword"},
    "group": {"type": "keyword"}, "ruleName": {"type": "keyword"}, "ruleId": {"type": "keyword"},
    "alertId": {"type": "keyword"}, "reason": {"type": "text"}, "message": {"type": "text"},
    "rows": {"type": "text"}, "link": {"type": "keyword"}}}}
CONNECTOR_BODY = {"name": "Simpl G1 · security alerts index", "connector_type_id": ".index",
                  "config": {"index": INDEX, "refresh": True, "executionTimeField": "@timestamp"}}


def sq(obj):
    """JSON as a single-quoted shell word."""
    return "'" + json.dumps(obj).replace("'", "'\\''") + "'"


def main():
    sh = ['#!/bin/sh',
          '# Generated by build_alert_rules.py - do not edit by hand.',
          'KB=${KB:-https://localhost:5601}',
          'ES=${ES:-https://elastic-elasticsearch-es-http.common01.svc:9200}',
          'AUTH="elastic:${ELASTIC_PASSWORD:?set ELASTIC_PASSWORD}"',
          '# kb sets C (HTTP code) and B (body); the container filesystem is read-only',
          'kb() { R=$(curl -sk -u "$AUTH" -H kbn-xsrf:true -H Content-Type:application/json -w "\\n%{http_code}" "$@"); C=$(printf "%s" "$R" | tail -n1); B=$(printf "%s" "$R" | sed \'$d\'); }',
          'es() { curl -sk -u "$AUTH" -H Content-Type:application/json -o /dev/null -w "%{http_code}" "$@"; }',
          f'echo "index {INDEX}: $(es -X PUT "$ES/{INDEX}" -d {sq(INDEX_BODY)}) (400 = exists)"',
          f'kb -X POST "$KB/api/actions/connector/{CONNECTOR_ID}" -d {sq(CONNECTOR_BODY)}',
          f'[ "$C" = 409 ] && kb -X PUT "$KB/api/actions/connector/{CONNECTOR_ID}" -d '
          f'{sq({k: v for k, v in CONNECTOR_BODY.items() if k != "connector_type_id"})}',
          'echo "connector: $C"; [ "$C" -ge 300 ] && echo "$B" | head -c 600 && echo']
    for r in RULES:
        i = rid(r["key"])
        sh += [f'kb -X POST "$KB/api/alerting/rule/{i}" -d {sq(rule_body(r))}',
               f'[ "$C" = 409 ] && kb -X PUT "$KB/api/alerting/rule/{i}" -d {sq(rule_body(r, False))}',
               f'echo "rule {r["key"]} ({i}): $C"; [ "$C" -ge 300 ] && echo "$B" | head -c 600 && echo']
    sh.append("true")
    out = Path(__file__).with_name("install-alert-rules.sh")
    out.write_text("\n".join(sh) + "\n")
    print(f"wrote {out}: {len(RULES)} rules")


if __name__ == "__main__":
    main()
