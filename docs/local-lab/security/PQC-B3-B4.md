# PostgreSQL ciphers and Keycloak realms hardened (roadmap B3 and B4)

Two quick fixes from [PQC-ROADMAP.md](PQC-ROADMAP.md), done in the local lab on 9 Dec 2026 and measured with a full test run. Neither is about quantum computers: both remove legacy options that are weak today. They were on the CBOM gate's allowlist with a target of 31 Jan 2027.

## What was changed

| Step | Change | Where |
|---|---|---|
| B3 | PostgreSQL `ssl_ciphers`: `HIGH:MEDIUM:+3DES:!aNULL` → `HIGH:!aNULL:!MEDIUM:!3DES` (`ALTER SYSTEM`, reload, no restart) | [`35-crypto-hardening.sh`](../35-crypto-hardening.sh) |
| B4 | RSA1_5 (RSAES-PKCS1-v1_5) key transport for encrypted tokens switched off: `KC_SPI_CEKMANAGEMENT__RSA1_5__ENABLED=false` | [`keycloak-optimized/Dockerfile`](../keycloak-optimized/Dockerfile) (build-time option), image rebuilt, the three Keycloak pods restarted |
| B4 | PKCE `S256` required (`pkce.code.challenge.method`) for every public client with the browser login flow: `account` and `frontend-cli` in each realm | `35-crypto-hardening.sh`, Keycloak admin API |
| B4 | Realm AES key (`aes-generated`) 256 bit instead of Keycloak's default 128 bit | `35-crypto-hardening.sh`, Keycloak admin API |

The changes cover all 7 realms in the authority, provider and consumer Keycloak instances, `master` included.

`35-crypto-hardening.sh` is idempotent. `CHECK=1 local-lab/35-crypto-hardening.sh` prints the current state and changes nothing.

**Side effect of the new AES key:** Keycloak generates it again, so open browser sessions may have to log in again.

## Result

**Full run** ([2026-12-09-cbom-b3b4](../../tests/reports/2026-12-09-cbom-b3b4/REPORT.md)):
- 111/111 requests and 225/225 tests pass;
- the endpoint check is unchanged;
- the CBOM gate passes.

| CBOM ([diff](../../tests/reports/2026-12-09-cbom-b3b4/cbom-diff.md)) | Before ([2026-12-09-cbom-b1](../../tests/reports/2026-12-09-cbom-b1/cbom-summary.md)) | After |
|---|---|---|
| Keycloak realms advertising RSA1_5 | 7 | **0** |
| Realm AES keys of 128 bit | 7 | **0** (all 256 bit) |
| Algorithms in use | 27 | **25** (3DES, AES-128 and RSA1_5 gone; AES-256 added) |
| of them quantum-vulnerable | 18 | **16** |

**PKCE, checked against `frontend-cli` in the authority realm:**

| Authorization request | Before | After |
|---|---|---|
| `code_challenge_method=S256` | login form | login form |
| `code_challenge_method=plain` | login form | refused: "code challenge method is not matching the configured one" |
| without PKCE | login form | refused: "Missing parameter: code_challenge_method" |

The front ends use keycloak-js, which sends S256 by default. The Bruno collection signs in with the password grant, which has no PKCE. Neither needed a change.

**Keycloak's discovery document still lists `plain`** in `code_challenge_methods_supported`. Keycloak has no setting for that list, so the CBOM measure "realms advertising PKCE plain" stays at 7 of 7. What protects the login is the per-client setting.

## The 3DES finding was a false positive

`openssl ciphers` in the PostgreSQL pod gives the same 128 suites for the old and the new setting. The image's OpenSSL 3.0.2 has no 3DES and no MEDIUM suites at all, so 3DES was never offered. The old setting only named it.

The CBOM had matched the text of `ssl_ciphers`. Since 9 Dec 2026:
- [`cbom-collect.py`](cbom-collect.py) records what OpenSSL expands the setting to (`ssl_cipher_suites`);
- [`cbom.py`](cbom.py) flags 3DES only when a suite in that list uses it.

The new setting is kept anyway: it is what the setting should say, and an older OpenSSL in a later image can't bring 3DES back.

## Upstream

All of this is lab configuration. For Simpl-Open:
- **PostgreSQL:** the `ssl_ciphers` value in the PostgreSQL chart.
- **Keycloak, RSA1_5:** the build option in the Keycloak image.
- **Keycloak, PKCE and AES key:** `pkce.code.challenge.method` on the browser clients and `secretSize: 32` on `aes-generated`, both in the IAA realm imports.

These belong in the upstream proposal for the IAA realm imports. None of them is filed yet.

The allowlist keeps its entries `3des` and `keycloak-rsa1_5`, so that the gate in CI still passes on the stock baseline [`cbom.cdx.json`](cbom.cdx.json). On the lab's own reports both now show as stale. Remove them once Simpl ships the change.
