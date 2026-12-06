# Reasoning Tier — EXPECTATION RESET (Baron's decision, 2026-12-06)

**Decision: we KEEP the Qwen3.8-27B-Uncensored as the reasoning tier.**
We are not replacing the model. We are resetting what the fleet *expects*
from it, and removing the stale story that said otherwise.

Sacred hash f5af425c.

## 1. The decision, and what it replaces

| | Before 2026-12-06 | After (this document) |
|---|---|---|
| Reasoning tier | claimed `qwen2.5:7b` | **`Qwen3.8-27B-Uncensored`** |
| Status label | "DRIFT" / "known issue (high)" | **"DECISION — slow by design" (medium)** |
| Speed claim | 12–15 tok/s | **2.2 tok/s measured, CPU-only** |
| `lfm-qwen` container | claimed present | **does not exist** — `:11446` is the swap |
| Action | implied "fix this" | **keep it, route around it** |

## 2. Measured reality (2026-12-06, 21:26–21:40)

```
tool-server :11444  --fast-->     Ollama :30069  lfm2.5:8b          (6.6 s round trip)
tool-server :11444  --quality-->  Ollama :30069  ornith:latest      (21 GB)
tool-server :11444  --reasoning-> picea-swap :11446
                                        -> qwen-server :11445
                                        Qwen3.8-27B-Uncensored-Q4_K_M
                                        CPU-only (-ngl 0), 2.2 tok/s, thinking ON
tdai-proxy :8096  --upstream-->  http://host.docker.internal:11446/v1
```

Verified facts:
- `:11446` is **`picea-swap-n5pro`** (`SWAP_PORT=11446`) — a *switcher*, not a model server.
- The model actually served is `/models/qwen38-27b/Qwen3.8-27B-Uncensored-Q4_K_M.gguf`.
- **CPU-only** (`-ngl 0`), **thinking ON** (`reasoning_content` in every reply).
- Measured: `17*23` -> `391` (correct) in **32.25 s** at **2.221 tok/s**.
- **`qwen2.5:7b` does not exist** on the N5 Pro: absent from Ollama tags, the swap
  registry, the tool-server model list, and the disk.
- **No `lfm-qwen` container** exists (20 containers, none by that name).
- `:11440` is **dead** (connection refused) — the old "llama-server Vulkan :11440"
  mapping is dead; quality comes from Ollama's `ornith:latest`.
- Working tiers: fast `lfm2.5:8b` `:30069` · quality `ornith:latest` `:30069` ·
  spark `spark-x2.5-4b` `:11448` · embeddings `nomic-embed-text`.
- N5 Pro RAM: **60 GB total, 57 GB used, ~2 GB free** (two libvirt VMs 12.7 GB
  each, the 27B 12.9 GB). **Do not start another model there.**

## 3. The reset expectation

The 27B is a **high-quality tier, not a fast tier**.

- Budget **30–90 s per call** (measured range: **32 s** light load, **86 s** loaded/cold after the container restart). Do not put it on a latency-critical path — an agent budgeting 60 s would read 86 s as a hang. Expect a reasoning preamble before the answer.
- Use it for **one hard reasoning step** where quality beats latency.
- Do **NOT** use it for agent loops, tool-calling rounds, bulk synthesis or wiki
  rebuilds -> route those to `lfm2.5:8b` (`:30069`) or `spark-x2.5-4b` (`:11448`).
- It has a 4096-token context and 4 slots. Short prompts only.

## 4. What was changed in the fleet (all measured, all verified)

| Artifact | Change |
|---|---|
| NEW `system-administration/central-brain-ops/references/reasoning-tier-truth-2026-12-06.md` | the single authoritative truth doc (also mirrored into the KB tree) |
| **41 files** (27 skills + 13 KB docs + the prompt) | prepended a `SUPERSEDED 2026-12-06` banner naming the truth doc |
| `central-brain-ops/SKILL.md` | reasoning-tier header + the "qwen2.5:7b is the substitute" claim corrected in-body |
| `picea-nas-fleet/SKILL.md` | `:11446` row now says it proxies to `qwen-server :11445` |
| `wiki-engine-synthesis-repair/SKILL.md` | synthesis model changed from the non-existent `qwen2.5:7b` to `lfm2.5:8b` |
| `38_agent_onboarding_prompt.md` (the file the bridge serves) | "DRIFT" wording -> "DECISION: WE KEEP THE 27B" + budget guidance |
| `ccc_app.py` (CCC dashboard) | `reasoning-tier-drift` (high) -> `reasoning-tier-slow-by-design` (medium); caveat rewritten as a decision |
| KB index | 621 -> **622** docs (the truth doc); 0 backup files leaked into the index |

**History preserved:** the bodies of the 41 bannered files were NOT rewritten.
A dated benchmark or post-mortem is evidence, not documentation to edit — they
now carry a banner that states the current truth and points at the truth doc.
All 41 originals are archived at
`/home/sah/.hermes/backups/reasoning-reset-20261206/` (outside the served tree,
so they do not pollute the KB index).

**Verified after the change:** re-scan -> 0 files carry a stale claim *without*
a banner; the old header text is gone from every KB document; the bridge serves
the truth doc (`/knowledge/kb/reasoning-tier-truth-2026-12-06.md` -> HTTP 200);
the skills index still serves 111 skills; CCC serves the decision wording with
`NRestarts=0`.

## 5. Tailscale key inventory (the key Baron asked about)

**There are two API keys in the tailnet `taile39a76.ts.net`:**

| Key ID | Description | Created | Expires | Secret held by us? | Used for |
|---|---|---|---|---|---|
| `kaGokKgPAt11CNTRL` | **"sahhome api"** | 2026-09-13 | **2026-12-12T23:37:58Z — in 6 days** | **NO** (only ever lived in `/tmp/TAILSCALE-API-TOKEN.md.full`, now wiped) | the 2026-09-14 handoff token |
| `kATzJrUU9X11CNTRL` | **"Key VM"** | 2026-10-09T17:59:32Z | 2027-01-07T17:59:32Z | **YES** — `/home/sah/.credentials/tailscale.env` on the Kali-VM (mode 600) | `tailscale_routes_ensure.sh` (N5 Pro subnet routes) |

**Correction to the onboarding prompt:** it claimed a key expiry of
**2026-11-06**. No key has that expiry. The claim was stale — and it *missed*
the real deadline, which is **"sahhome api" expiring 2026-12-12**.

**What Baron must do** (Tailscale admin UI -> Settings -> Keys, or API
`POST /api/v2/tailnet/{tailnet}/keys`):

1. Create a new API key. **Expiry: 90 days** (not 30 — a 30-day key is what
   forced this conversation). Give it the device scope it needs
   (`core:devices:write` for the route re-assert) and a description that says
   what it is for.
2. Put it in `/home/sah/.credentials/tailscale.env` on the Kali-VM as
   `TAILSCALE_API_KEY` (mode 600, owner sah). The `TAILSCALE_NODE_ID`
   (`nkwAcnR2Ba11CNTRL` = truenas-scale) stays unchanged.
3. **Only then** revoke the old key. Rotating before the new one is in place
   breaks the N5 Pro route re-assert (every 30 min, `/etc/cron.d/picea-tailscale-routes`).
4. Revoke `kaGokKgPAt11CNTRL` ("sahhome api") — its secret is already gone, so
   it is a dead credential that still authenticates. Dead-but-valid is worse
   than absent: it cannot be rotated by anyone who still has it.

**The secret was never exposed by this work:** only key IDs, descriptions,
creation/expiry timestamps and a SHA-256 prefix of the stored key were read.
The stored secret value was never printed, transmitted or published.

## 6. Two further defects found and fixed while verifying

**(a) The route re-assert cron was writing to the admin API every 30 minutes
for no reason.** `tailscale_routes_ensure.sh` read the current routes from
`GET /api/v2/device/{nodeId}` — but that endpoint does **not** carry route
fields (measured: `enabledRoutes` is absent/null). The routes live at
`GET /api/v2/device/{nodeId}/routes`. So `CURRENT` was always empty, the
"already correct" fast path could never fire, and every run re-POSTed. The log
read like a fault: `Re-asserting routes: ... (was: )`. Fixed -> the log now
reads `Routes already correct: 192.168.150.0/24,192.168.4.0/24` and the cron
performs **no write** when the state is right. (Verified by two consecutive
runs: both no-ops, routes unchanged.)

**(b) The N5 Pro advertises `0.0.0.0/0` + `::/0` but is NOT an approved exit
node.** It advertises an exit node, yet it does not appear in
`tailscale exit-node list` on any peer, and its peer entry shows
`ExitNodeOption: False`. Its `enabledRoutes` are only the two LANs. So the
N5 Pro is **not** usable as an exit node fleet-wide today. Checked explicitly
because the route cron POSTs to the same route set — measured to be **additive**
(advertised routes were unchanged before and after a run), so the cron was not
stripping the exit-node advertisement. The approval gap is a separate,
still-open item.

**(c) Self-inflicted, caught and repaired:** the first CCC patch inserted an
unescaped apostrophe (`Baron's`) into a single-quoted Python string and
crashed the dashboard on restart. Detected by the service failing to come up,
repaired in 40 s, re-verified with `py_compile` **before** the restart
(`COMPILE_OK`), `NRestarts=0`, payload re-read. **Rule adopted: compile-check
before every service restart.**

## 7. The method note

The stale story survived in 41 files for 4 months because every one of them
was individually plausible and nobody re-measured the routing. The fix was not
"edit 41 files" — it was (1) one authoritative truth document, (2) a banner on
every file that still told the old story, with **history preserved**, and
(3) the four places that *instruct* an agent corrected in-body, because a
banner alone does not stop a model from following the line below it.

A dashboard is a rendering, not ground truth. The reasoning tier was asserted
in five places; the hardware had a sixth opinion.
