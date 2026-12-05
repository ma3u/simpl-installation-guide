# Settings for the STACKIT install. Source it: . ./env.sh
export STACKIT_PROJECT_ID=${STACKIT_PROJECT_ID:?set your STACKIT project id}
export CLUSTER=${CLUSTER:-simplhack}                         # SKE cluster name (max 11 characters)
export DOMAIN=${DOMAIN:-simplhack.runs.onstackit.cloud}      # STACKIT DNS zone, free subdomain of runs.onstackit.cloud
export KCTX=${KCTX:-stackit-$CLUSTER}                        # kubectl context name used by all scripts
export ISSUER=${ISSUER:-letsencrypt}                         # letsencrypt | letsencrypt-staging (dry runs)
export NFS_BACKING_SC=${NFS_BACKING_SC:-premium-perf2-stackit}
export S3_ENDPOINT=https://object.storage.eu01.onstackit.cloud
export KCFG=${KCFG:-$HOME/.kube/stackit-$CLUSTER.yaml}            # separate kubeconfig, your ~/.kube/config stays untouched
case ":${KUBECONFIG:-$HOME/.kube/config}:" in *":$KCFG:"*) ;; *) export KUBECONFIG="${KUBECONFIG:-$HOME/.kube/config}:$KCFG" ;; esac
