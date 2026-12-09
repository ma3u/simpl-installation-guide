# Simpl Hackathon: how to reach your group's OVH sandbox

Each group gets one OVH Managed Kubernetes cluster, **dev0{N}**, where `{N}` is your group number. Replace `{N}`, `{jump-host}` and `{event-domain}` with the values from the organisers' slide "Technical information". You work in two ways:

- **Terminal:** SSH to the jump host. `kubectl`, `helm`, `git`, `jq`, `ansible-playbook`, `tmux`, `vim` and `nano` are installed there, and `kubectl` is already connected to dev0{N}.
- **Browser:** every portal (Argo CD and the Simpl UIs) is public on `*.dev0{N}.{event-domain}`. No VPN or tunnel is needed (checked on 9 Dec 2026).

## 1. Terminal

### 1.1 Save your SSH key (once)

The organisers email the private key as an attachment (in 2026 its file name did not match the group number; the key's comment shows the user it belongs to: `ssh-keygen -y -f {file}`). Save it:

macOS / Linux:

```bash
mv ~/Downloads/{key-attachment} ~/.ssh/simpl-hackathon-user0{N}
chmod 600 ~/.ssh/simpl-hackathon-user0{N}
```

Windows (PowerShell):

```powershell
Move-Item $HOME\Downloads\{key-attachment} $HOME\.ssh\simpl-hackathon-user0{N}
icacls $HOME\.ssh\simpl-hackathon-user0{N} /inheritance:r /grant:r "$($env:USERNAME):R"
```

Never send the key on in chat or by email.

### 1.2 Add a shortcut (once)

Add this to `~/.ssh/config` (Windows: `C:\Users\{you}\.ssh\config`):

```
Host simpl-jump
  HostName {jump-host}.{event-domain}
  User user0{N}
  IdentityFile ~/.ssh/simpl-hackathon-user0{N}
  IdentitiesOnly yes
  ServerAliveInterval 30
```

### 1.3 Log in

```bash
ssh simpl-jump
```

The first time, answer `yes` to the host-key question. Then check:

```bash
kubectl config current-context      # kubernetes-admin@dev0{N}
kubectl get nodes                   # all Ready
kubectl -n argocd get applications
```

### 1.4 Rules for sharing the jump host

Everyone in a group logs in as the **same user** (`user0{N}`), and everyone deploys into the **same cluster and namespaces**: `common0{N}`, `authority0{N}`, `consumer0{N}`, `dataprovider0{N}`.

- **Work in your own folder.** Don't edit `~/team/installation-guide` without telling the group: it's shared by everyone in the group. Make your own copy:

  ```bash
  git clone -b release-4.0.x https://code.europa.eu/simpl/simpl-open/cross-cutting/documentation/installation-guide.git ~/{yourname}
  cd ~/{yourname}/simpl-ansible
  sed -i 's/^expected_context: dev0{N}$/expected_context: kubernetes-admin@dev0{N}/' hackathon/environment.yml
  ```

  The last line fixes a bug in the shipped file (2026): the kubeconfig context is called `kubernetes-admin@dev0{N}`, not `dev0{N}`. Check yours with `kubectl config current-context`.

- **Use tmux** so a dropped Wi-Fi connection doesn't kill a running stage: `tmux new -s {yourname}`, and later `tmux attach -t {yourname}`.
- **Read-only stages and checks can run in parallel** (Stages 0, 1, 3, 5, 7, 13, and any `kubectl get`).
- **Only one person at a time runs a stage that changes the cluster** (4, 6, 8, 9). Say it out loud before you start, or split ownership: one person per agent.

### 1.5 Run a stage

```bash
cd ~/{yourname}/simpl-ansible
ansible-playbook -i localhost, install.yml -e @hackathon/environment.yml -e stage=0
```

Every stage ends with a prompt. Check the evidence above it, then type `done`. Continue with `stage=1`, `stage=2` and so on. The guide for each stage is [SIMPL_Open_Installation_Guide_Ansible.md](https://code.europa.eu/simpl/simpl-open/cross-cutting/documentation/installation-guide/-/blob/release-4.0.x/SIMPL_Open_Installation_Guide_Ansible.md). The same steps without Ansible are in `SIMPL_Open_Installation_Guide_Manual.md`.

## 2. Browser portals

### 2.1 Argo CD

| | |
|---|---|
| URL | `https://argocd.dev0{N}.{event-domain}/` |
| User | `user{N}` |
| Password | on the jump host: `cat ~/team/argo-password.txt` |

### 2.2 Common Components (`common0{N}`)

| Portal | URL | Login |
|---|---|---|
| Redpanda Console (Kafka brokers, Stage 5) | `https://redpanda.common0{N}.dev0{N}.{event-domain}/` | Basic auth, from the secret `redpanda-secret` (see 2.5) |
| OpenBao (secrets) | `https://secrets.common0{N}.dev0{N}.{event-domain}/` | Token, from the secret `secrets-root-token` (see 2.5) |
| Kibana (logs and monitoring, Stage 11) | `https://kibana.common0{N}.dev0{N}.{event-domain}/` | User `elastic`, see 2.5 |
| Mailpit (test mailbox, Stage 12) | `https://mailpit.common0{N}.dev0{N}.{event-domain}/` | Basic auth, from the secret `mailpit-secrets` |
| pgAdmin | `https://pgadmin.common0{N}.dev0{N}.{event-domain}/` | |

### 2.3 Governance Authority (`authority0{N}`)

| Portal | URL |
|---|---|
| Landing page | `https://simpl.authority0{N}.dev0{N}.{event-domain}/` |
| Authority front ends (onboarding, identity provider, users and roles, security attributes) | `https://authority.fe.authority0{N}.dev0{N}.{event-domain}/` |
| Schema manager UI | `https://schema-manager-fe.authority0{N}.dev0{N}.{event-domain}/` |
| Back end / Keycloak | `https://authority.be.authority0{N}.dev0{N}.{event-domain}/` |

### 2.4 Participants (`consumer0{N}`, `dataprovider0{N}`)

| Portal | Consumer | Data Provider |
|---|---|---|
| Landing page | `https://simpl.consumer0{N}.dev0{N}.{event-domain}/` | `https://simpl.dataprovider0{N}.dev0{N}.{event-domain}/` |
| Participant front ends (Participant Utility, users and roles, Echo) | `https://participant.fe.consumer0{N}.dev0{N}.{event-domain}/` | `https://participant.fe.dataprovider0{N}.dev0{N}.{event-domain}/` |
| Catalogue | `https://catalogue-ui.consumer0{N}.dev0{N}.{event-domain}/` | `https://catalogue-ui.dataprovider0{N}.dev0{N}.{event-domain}/` |
| SD wizard | | `https://sd-ui.dataprovider0{N}.dev0{N}.{event-domain}/` |
| Gitea, Dagster, Superset, infrastructure UI | | `gitea.`, `dagster-internal.`, `superset.`, `infrastructure-fe.` + `dataprovider0{N}.dev0{N}.{event-domain}` |

Shared S3 (Garage): API `https://s3.dev0{N}.{event-domain}`, UI `https://garage-ui.dev0{N}.{event-domain}/`

### 2.5 Reading a password from a Kubernetes secret

On the jump host. This prints the value only on your own screen:

```bash
kubectl -n common0{N} get secret redpanda-secret -o jsonpath='{.data}' | jq -r 'to_entries[] | "\(.key)=\(.value|@base64d)"'
kubectl -n common0{N} get secret secrets-root-token -o jsonpath='{.data}' | jq -r 'to_entries[] | "\(.key)=\(.value|@base64d)"'
kubectl -n common0{N} get secret elastic-elasticsearch-es-elastic-user -o jsonpath='{.data.elastic}' | base64 -d; echo
```

## 3. Logging what you find

Log each unclear step **when you hit it**, not at the end of the day:

1. Open https://code.europa.eu/simpl/simpl-open/cross-cutting/documentation/installation-guide/-/issues and choose **New issue**. You need EU Login.
2. Describe the step, what you expected, what happened, and your proposed fix.
3. Add the label **Hackathon**.

---

Written during the Simpl Hackathon on 9 Dec 2026 (R4.0, `release-4.0.x` guide with Ansible). What Team 1 found during the install: [ovh-r4.0-findings.md](ovh-r4.0-findings.md). The sandboxes are deleted after each event; host names and user names follow the pattern the organisers used then and may change.
