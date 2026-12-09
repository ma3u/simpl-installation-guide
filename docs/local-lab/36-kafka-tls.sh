#!/usr/bin/env bash
# Kafka clients over TLS, roadmap step B2 (security/PQC-ROADMAP.md). Idempotent.
#
# Simpl's clients log in with SASL/PLAIN on the listener `intplain` (9092, no TLS): user names, passwords and all
# messages cross the cluster network in clear text. This adds a listener with the same SASL/PLAIN login and TLS:
#   intsasltls  9095  tls: true  authentication: custom SASL PLAIN (the same JAAS users as 9092)
# and switches the clients to it, in the ConfigMaps of authority, provider and consumer:
#   - Spring Boot YAML with `security.protocol: SASL_PLAINTEXT`: port 9092 -> 9095, SASL_PLAINTEXT -> SASL_SSL, and
#       spring.kafka.ssl.trust-store-type: PEM
#       spring.kafka.ssl.trust-store-certificates: <Strimzi cluster CA, common/kafka-cluster-ca-cert>
#   - tier-2 proxy `application.properties` (`kafka.consumer.*` goes to the Kafka consumer as is): port 9092 -> 9095,
#       kafka.consumer.security.protocol=SASL_SSL, kafka.consumer.ssl.truststore.type=PEM and .certificates=<CA>
# No keystore, no volume. The Deployments and StatefulSets that mount a changed ConfigMap are restarted.
#
# Not changed:
#   - SKIP (default authority/authentication-provider-be): left alone in the lab, so it stays on 9092 as control.
#   - Clients configured through environment variables (contract, EDC adapter, schema sync, Dagster) and the asset
#     orchestrator: paused in the lab; they need their own settings (see security/PQC-B2-KAFKA.md).
#   - Listener 9092 stays open while any client uses it.
# Argo CD keeps the changes (automated sync without selfHeal) until a chart change re-renders the ConfigMaps or the
# Kafka CR: run this again after that. Run it again after Strimzi renews its cluster CA, too (the CA is inlined).
#
#   local-lab/36-kafka-tls.sh                      # apply
#   CHECK=1 local-lab/36-kafka-tls.sh              # only show what would change
#   ONLY=provider/users-roles-be-spring-configmap local-lab/36-kafka-tls.sh   # one ConfigMap
set -euo pipefail
CTX=${CTX:-kind-simpl}
k() { kubectl --context "$CTX" "$@"; }
CHECK=${CHECK:-0}

echo "== Kafka listener intsasltls (9095, SASL_SSL)"
if k -n common get kafka kafka -o jsonpath='{.spec.kafka.listeners[*].name}' | grep -qw intsasltls; then
  echo "   present"
elif [ "$CHECK" = 1 ]; then
  echo "   missing"
else
  k -n common patch kafka kafka --type=json -p '[{"op":"add","path":"/spec/kafka/listeners/-","value":
    {"name":"intsasltls","port":9095,"type":"internal","tls":true,
     "authentication":{"type":"custom","sasl":true,"listenerConfig":{"sasl.enabled.mechanisms":"PLAIN"}}}}]' >/dev/null
  echo "   added; waiting for the broker roll"
  until k -n common get kafka kafka -o jsonpath='{.status.listeners[*].name}' | grep -qw intsasltls &&
        [ "$(k -n common get kafka kafka -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')" = True ]; do sleep 10; done
  echo "   ready"
fi

echo "== Kafka clients"
CTX=$CTX CHECK=$CHECK SKIP=${SKIP:-authority/authentication-provider-be} ONLY=${ONLY:-} python3 - <<'PY'
import base64, json, os, re, subprocess
ctx, check = os.environ["CTX"], os.environ["CHECK"] == "1"
skip = set(os.environ["SKIP"].split()); only = os.environ["ONLY"]
def k(*a):
    return subprocess.run(["kubectl", "--context", ctx, *a], capture_output=True, text=True, check=True).stdout
ca = base64.b64decode(json.loads(k("-n", "common", "get", "secret", "kafka-cluster-ca-cert", "-o", "json"))["data"]["ca.crt"]).decode().strip()
deploys = [d for ns in ("authority", "provider", "consumer") for d in json.loads(k("get", "deploy,sts", "-n", ns, "-o", "json"))["items"]]
def ref(d): return ("sts/" if d["kind"] == "StatefulSet" else "deploy/") + d["metadata"]["name"]
restart = set()
for ns in ("authority", "provider", "consumer"):
    for cm in json.loads(k("-n", ns, "get", "cm", "-o", "json"))["items"]:
        name = cm["metadata"]["name"]
        if only and only != f"{ns}/{name}":
            continue
        data = cm.get("data") or {}
        users = [ref(d) for d in deploys
                 if d["metadata"]["namespace"] == ns and f'"{name}"' in json.dumps(d["spec"]["template"])]
        changed = {}
        for key, v in data.items():
            if key.endswith(".properties") and re.search(r"^kafka\.consumer\.bootstrap\.servers=\S+:9092$", v, re.M):
                if any(f"{ns}/{u.split('/')[1]}" in skip for u in users):
                    print(f"   {ns}/{name} {key}: skipped (in SKIP)"); continue
                nv = re.sub(r"^(kafka\.consumer\.bootstrap\.servers=\S+):9092$", r"\1:9095", v, flags=re.M).rstrip("\n") + "\n"
                nv = re.sub(r"^kafka\.consumer\.(security\.protocol|ssl\.truststore\.\w+)=.*\n", "", nv, flags=re.M)
                nv += ("kafka.consumer.security.protocol=SASL_SSL\nkafka.consumer.ssl.truststore.type=PEM\n"
                       "kafka.consumer.ssl.truststore.certificates=" + ca.replace("\n", "\\n") + "\n")
                changed[key] = nv
                print(f"   {ns}/{name} {key}: kafka.consumer 9092 -> SASL_SSL:9095{' (would change)' if check else ''}  [{', '.join(users) or 'nothing mounts it'}]")
                continue
            if key.endswith(".properties") and "kafka.consumer.security.protocol=SASL_SSL" in v:
                print(f"   {ns}/{name} {key}: SASL_SSL on 9095 already"); continue
            if not key.endswith((".yml", ".yaml")) or "kafka" not in v:
                continue
            if "security.protocol: SASL_SSL" in v and ":9095" in v:
                print(f"   {ns}/{name} {key}: SASL_SSL on 9095 already"); continue
            if "security.protocol: SASL_PLAINTEXT" not in v or ":9092" not in v:
                continue
            if any(f"{ns}/{u.split('/')[1]}" in skip for u in users):
                print(f"   {ns}/{name} {key}: skipped (used by {', '.join(users)}, in SKIP)"); continue
            nv = v.replace("security.protocol: SASL_PLAINTEXT", "security.protocol: SASL_SSL")
            nv = re.sub(r"(kafka-kafka-(?:bootstrap|brokers)[a-z0-9.-]*):9092", r"\1:9095", nv)
            m = re.search(r"^( *)bootstrap-servers: \S+:9095\n", nv, re.M)
            if not m:
                print(f"   {ns}/{name} {key}: no bootstrap-servers line, not changed"); continue
            ind = m.group(1)
            block = (f"{ind}ssl:\n{ind}  trust-store-type: PEM\n{ind}  trust-store-certificates: |\n"
                     + "".join(f"{ind}    {l}\n" for l in ca.splitlines()))
            changed[key] = nv[:m.end()] + block + nv[m.end():]
            print(f"   {ns}/{name} {key}: SASL_PLAINTEXT:9092 -> SASL_SSL:9095{' (would change)' if check else ''}"
                  f"  [{', '.join(users) or 'no Deployment'}]")
        if changed and not check:
            k("-n", ns, "patch", "cm", name, "--type", "merge", "-p", json.dumps({"data": changed}))
            restart.update(f"{ns} {u}" for u in users)
for r in sorted(restart):
    ns, d = r.split()
    k("-n", ns, "rollout", "restart", d)
    print(f"   restarted {ns}/{d}")
PY
