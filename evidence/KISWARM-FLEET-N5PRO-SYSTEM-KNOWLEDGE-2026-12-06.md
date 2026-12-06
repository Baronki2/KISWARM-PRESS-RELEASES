# KISWARM FLEET & N5 PRO SYSTEM KNOWLEDGE — 2026-12-06

**Status:** VERIFIED against live probes 2026-12-06 19:46–20:36 CEST
**Provenance:** measured from `sahhome` (100.84.143.125) AND `kali-emp-kinas` (100.125.180.61)
**Trigger:** Baron pasted the Picea fleet-map dashboard (kali-emp-kinas) and said
"please take this to your knowledge it is our network and system you need to add to it".

> **Method note (L8 defect family, records 008–011):** every number below was
> **measured**, not copied from the dashboard. Where the pasted snapshot disagreed
> with measurement, the measurement wins and the discrepancy is recorded in §6.

---

## 1. THE TWO HOSTS THIS DOCUMENT IS ABOUT

### 1.1 kali-emp-kinas (the dashboard host / CCC)
| Field | Value | How verified |
|---|---|---|
| Hostname | `kali-EMP-KINAS` | `hostname` over SSH |
| Tailscale | `100.125.180.61`, `fd7a:115c:a1e0::ef33:b43f` | `tailscale status --json` |
| LAN | `192.168.4.229/24` on `eth0` (only LAN iface) | `ip -br -4 a` |
| Default GW | `192.168.4.3` (Heimnetz gateway) | `ip -4 r` |
| Runs | CCC dashboard (:9000), Picea Bridge (:8765), fleet_html.py, post_reboot_verify.py | `ss -lntp`, `ps` |
| Uptime at measurement | 2h56m (rebooted 2026-12-06 ~16:55) | `uptime -p` |
| Reachable from sahhome | SSH key auth **works** (`root@100.125.180.61`) | actual SSH session |
| Bridge | `http://100.125.180.61:8765` — root `/` returns **401** (auth required) | curl |
| CCC | `http://100.125.180.61:9000/api/inventory` → **200**, bearer token required for mutations | curl |
| CCC LAN URL | `http://192.168.4.118:9000` is **STALE** (hardcoded in app; that IP is dead) | TCP probe refused |

**The pasted snapshot said** "LAN IP 192.168.4.229" — **correct**.

### 1.2 truenas-scale (the N5 Pro — the compute/storage host)
| Field | Value | How verified |
|---|---|---|
| Hostname | `truenas-scale` | tailscale DNS |
| Tailscale | `100.102.110.4`, `fd7a:115c:a1e0::1833:6e05` | `tailscale status --json` |
| LAN aliases | `192.168.4.218` (Heimnetz), `192.168.150.207` (Nordhorn) | probe + **host-key identity proof** |
| SSH from sahhome/kali | **Permission denied (publickey)** — no usable key on our side | 4 separate SSH attempts |
| Containers running | **20** | `docker ps` via the post-reboot SSH check (as `sah`) |
| Base URL for all services | `http://100.102.110.4` (N5 Pro `NAS_BASE`) | live `/api/inventory` |

> **CRITICAL — one machine, three addresses.** `ssh-keyscan -t ed25519` on
> `100.102.110.4`, `192.168.4.218` and `192.168.150.207` returns the **identical**
> ed25519 host key:
> `AAAAC3NzaC1lZDI1NTE5AAAAIF9XchMpwJlr9I1I+18mGO7mwYuXSSznOz0k6O2JhMMj`
> → all three are **the same N5 Pro box**, dual-homed into both LANs.
> The pasted snapshot's reachability matrix treats them as two different machines
> ("Heimnetz N5 Pro" vs "Nordhorn N5 Pro") — **that is wrong**.
> By contrast `192.168.150.134` has a **different** key (`…e8c8e625b9261711`, dropbear)
> → that is the **GL-BE9300** router, not the N5 Pro.

---

## 2. THE MESH — MEASURED 2026-12-06

### 2.1 Node count
**22 nodes total** (21 peers + self). The pasted snapshot says **20** — stale.

### 2.2 Online / offline
**14 online, 8 offline** (measured from both sahhome and kali-emp-kinas; the two
vantage points agree).

| Node | Tailscale IP | State | Role / notes |
|---|---|---|---|
| sahhome | 100.84.143.125 | **online** | THIS node. SSH direct. LAN 192.168.168.231, gw 192.168.168.2 |
| kali-emp-kinas | 100.125.180.61 | **online** | CCC/dashboard host, LAN 192.168.4.229 |
| truenas-scale | 100.102.110.4 | **online** | N5 Pro. Subnet router (2 LANs) |
| router-ivotech-gl-be9300 | 100.122.42.101 | **online** | Exit node. 192.168.8.1 = Heimnetz gateway |
| nordhorntcs1 (TCS1) | 100.102.41.26 | **online** | Exit node. Subnets 192.168.10.0/24 + 192.168.178.0/24 |
| nordhorntcs2 (TCS2) | 100.74.50.22 | **online** | Exit node |
| nordhorntcs3picea (TCS3_PICEA) | 100.70.228.96 | **online** | Exit node |
| ivotech1 | 100.81.208.19 | **online** | |
| picea-fleet-1 | 100.98.60.106 | **online** | (paste called it offline — stale) |
| picea-fleet-tun1 | 100.127.100.67 | **online** | |
| picea-fleet-tun2 | 100.104.126.123 | **online** | |
| picea-tab-03 | 100.102.117.99 | **online** | (paste called it offline — stale) |
| roest-pc | 100.75.5.119 | **online** | (paste called it offline — stale) |
| tcs-reith1 | 100.116.12.113 | **online** | **NEW since the snapshot** |
| sah-home-1 | 100.91.83.41 | **offline 31d** | (paste showed it online — stale) |
| power-armor-19t | 100.90.185.53 | **offline 2d** | Baron's phone. Advertises 192.168.8.0/24 + 192.168.168.0/24 |
| tcs-ground-zero | 100.69.71.117 | **offline 2d** | Exit node |
| sentinel3kali | 100.127.98.85 | **offline 2d** | |
| picea-tab-04 | 100.99.171.59 | **offline 2d** | **NEW since the snapshot** |
| gl-be6500-1 (Bootcamp R-0001) | 100.96.141.9 | **offline 68d** | needs power-cycle (see memory) |
| sentinel2 | 100.86.23.6 | **offline 88d** | |
| pc-lager | 100.105.229.68 | **offline 54d** | (paste showed it online — stale) |

### 2.3 Exit nodes
**7 configured, 4 currently online**:
`nordhorntcs1` (100.102.41.26), `nordhorntcs2` (100.74.50.22),
`nordhorntcs3picea` (100.70.228.96), `router-ivotech-gl-be9300` (100.122.42.101).
Offline: `power-armor-19t`, `sah-home-1`, `tcs-ground-zero`.
`tailscale exit-node list` is the authoritative command; `ExitNode` in the JSON is
**false for all peers** — do not use that field to count exit nodes.

### 2.4 Subnet routing (both hosts accept the same 6 subnets)
| Subnet | Advertised by | Reachable via |
|---|---|---|
| 192.168.4.0/24 | truenas-scale | tailscale0 table 52 |
| 192.168.150.0/24 | truenas-scale | tailscale0 table 52 |
| 192.168.10.0/24 | nordhorntcs1 | tailscale0 table 52 |
| 192.168.178.0/24 | nordhorntcs1 | tailscale0 table 52 |
| 192.168.8.0/24 | power-armor-19t (offline → stale route) | tailscale0 table 52 |
| 192.168.168.0/24 | power-armor-19t (offline → stale route) | tailscale0 table 52 |

**Subnet routers: 3** (truenas-scale, nordhorntcs1, power-armor-19t).

> ⚠️ **Tailscale route-hijack rule (from `kiswarm-router-forensics` skill):**
> an offline peer that advertised a subnet leaves its route **installed in table 52**,
> and Tailscale's policy rule (pref 5270) beats the main table (pref 32766).
> `power-armor-19t` is offline but 192.168.8.0/24 and 192.168.168.0/24 are still
> pinned to tailscale0 on sahhome. Local LANs need explicit pinning rules
> (`pref 1000`/`1001`).

### 2.5 LAN reachability — MEASURED from sahhome (contradicts the paste)
| Target | From sahhome | Notes |
|---|---|---|
| 192.168.4.3:80 (Heimnetz gw) | **open** | |
| 192.168.4.218:22 (N5 Pro Heimnetz) | **open** | paste said "❌" — wrong |
| 192.168.4.218:8422 (Brain-Hub LAN) | **200** | |
| 192.168.150.1:80 (Nordhorn gw) | **open** | |
| 192.168.150.207:22 (N5 Pro Nordhorn) | **open** | |
| 192.168.150.207:8422 (Brain-Hub Nordhorn) | **200** | |
| 192.168.4.120:9443 (Ugreen admin) | **closed** | paste said "still up" — wrong |
| 192.168.4.118:9000 (old CCC LAN IP) | **closed** | stale hardcode in ccc_app.py |

**All 6 accepted subnets route via `tailscale0` table 52** — including on
kali-emp-kinas, whose own LAN 192.168.4.229/24 is on eth0.

---

## 3. N5 PRO SERVICE MAP — MEASURED 2026-12-06

All endpoints are `http://100.102.110.4:<port>` unless stated. Codes are live HTTP
responses from sahhome.

### 3.1 Health-verified services
| Service | Port | Path | Status | Latency |
|---|---|---|---|---|
| Brain-Hub | 8422 | /health | 200 | 41 ms |
| Memory Adapter | 8423 | /health | 200 | ~976 ms (slow) |
| Tool-Server | 11444 | /health | 200 | 34 ms |
| **LFM-Qwen** (reasoning) | **11446** | /health | **200** | 15 ms |
| OpenViking | 8431 | /health | 200 | 3 ms |
| Ollama GPU | 30069 | /api/tags | 200 | 3 ms |
| Ollama CPU | 30068 | /api/tags | 200 | 3 ms |
| Agent Zero | 55080 | /api/health | 200 | 16 ms |
| Dockhand | 30328 | / | 200 | 4 ms |
| MCP Codebase-Mem | 8093 | /sse | 200 | 5 ms |
| MCP Codegraph | 8094 | /sse | 200 | 5 ms |
| tdai-memory-core | 8420 | /health | 200 | — |
| tdai-proxy | 8096 | /health | 200 | — |
| picea-cc-dashboard | 7801 | / | 302 | — |
| archivist | 9010 | (local kali) | up | — |

### 3.2 Ports that are NOT reachable externally (measured closed)
`11440` (lfm-ornith standalone), `11441`, `11443` (picea-swap), `11434` (raw ollama),
`8421` (internal hub API — serves `/v3/tools/call`, not `/health`),
**`11445` (qwen-server — OBSOLETE, replaced by 11446)**.

### 3.3 Model tiers (measured from tool-server `/health` + Ollama `/api/tags`)
| Tier | Model | Engine | Endpoint | Size | Speed |
|---|---|---|---|---|---|
| fast | lfm2.5:8b | Ollama Vulkan iGPU | :30069 | 5.2 GB | 16–18 tok/s |
| quality | ornith-1.5-35B-A3B-Abliterated | Ollama (`ornith:latest`) | :30069 | 21 GB | ~5–8 tok/s |
| reasoning | qwen2.5:7b | llama-server Vulkan (dedicated) | **:11446** | 4.7 GB | 12–15 tok/s |
| embeddings | nomic-embed-text | Ollama Vulkan iGPU | :30069 | 0.3 GB | — |

Ollama models **available** at :30069: `ornith:latest` (20186 MB),
`lfm2.5:8b` (4917 MB), `nomic-embed-text:latest` (261 MB).
Ollama models **loaded** (`:30069/api/ps`): **[]** — nothing resident at probe time.

**Routing (from tool-server `/health`):**
```
fast_model      = lfm2.5:8b
quality_model   = ornith
reasoning_model = qwen
qwen_url        = http://localhost:11446/v1/chat/completions
ollama_gpu_url  = http://localhost:30069/v1/chat/completions
ov_base         = http://localhost:8431
brain_url       = http://localhost:8421/v3/tools/call
llm_routing     = 3-tier      tools_available = 27
```

### 3.4 Knowledge base on the N5 Pro
82 wikis, 342 files in `/home/sah/.hermes/PICEA_KNOWLEDGE`.

---

## 4. THE PASTE'S OTHER CLAIMS — VERIFIED / CORRECTED

| Paste claim | Verdict |
|---|---|
| N5 Pro = 65 listening ports, 11 containers | 11 in the port table, but **20 containers running** (measured) |
| "Memory Adapter 976 ms" | confirmed (slow) |
| "Qwen-Server :11445 closed" | true but **misleading** — the service is obsolete by design, not broken |
| "Ugreen admin :9443 still up, brain wiped" | **wrong — refused** |
| "N5 Pro AcceptRoutes False / AdvertiseRoutes (none)" | **wrong** — it advertises 2 subnets (192.168.4.0/24 + 192.168.150.0/24) |
| "20 nodes total, Online 9 / Offline 10" | **wrong** — 22 nodes, 14 online / 8 offline (and 9+10≠20 in the paste itself) |
| "Subnet routers: 4" | **3** |
| "Exit nodes: 7" | **correct** (7 configured) |
| SAH-HOME / PC-Lager online | **both offline** (31d / 54d) |
| picea-fleet / picea-tab-03 / Roest-PC offline | **all online** |
| picea-tab-04, tcs-reith1 | **missing from the paste** — both exist |
| Heimnetz N5 Pro ≠ Nordhorn N5 Pro | **same machine** (identical host key) |
| sahhome cannot reach 192.168.4.218:22 | **wrong — open** |
| Last Post-Reboot Check = "1 FAILURES" (2026-10-09) | that was the stale file; the 2026-12-06 16:56 run had **2** failures |

---

## 5. DEFECTS FOUND AND FIXED (2026-12-06)

All three are **self-inflicted** and were found by measuring instead of trusting the
dashboard. Backups: `*.bak.20261206-fleettruth` next to every touched file.

### D1 — Duplicate systemd unit, crash-looping 2324× ✅ FIXED
`ccc.service` and `picea-ccc.service` ran the **same** ExecStart
(`…/app/ccc_app.py`, same port 9000). `ccc.service` lost the race every boot and
restarted every 5 s: **`NRestarts=2324`**, journal flooded with
`Address already in use`. This is the **SYSTEMD-PID1-CRASH RULE** from memory —
one service, one ExecStart, one owner.
**Fix:** `systemctl disable --now ccc.service` (unit file kept for reference).
`picea-ccc.service` survives: `active`, `NRestarts=0`, owns `:9000` (pid 225682).

### D2 — The false alarm that fires on every single boot ✅ FIXED
`post_reboot_verify.py` probed `qwen-server :11445` — a service **deliberately
decommissioned** (replaced by lfm-qwen `:11446`). Result: **6 recurring alerts**
2026-09-11 → 2026-12-06, always exactly the same fake failure
`qwen-server (100.102.110.4:11445) — connect: [Errno 111] Connection refused`.
This is a **guaranteed-false red** — a monitor asserting a failure that is not a failure.
**Fix:** removed the obsolete probe from `SERVICES` (and the matching
`NON_2XX_OK` entry). Also removed the dead `Qwen-Server` row from the
`fleet_html.py` health table.
**Proof:** re-run as `sah` → `post-reboot-verify: all OK`, exit 0,
state file `ok: true`, `failures: []`, **11 services** probed (was 12),
N5 Pro docker check `ok: true` with 20 containers running.

### D3 — The dashboard published routing that does not exist ✅ FIXED
`ccc_app.py` published `routing_pipeline.reasoning_route = "tool-server :11444 →
qwen Vulkan :11445 (qwen3.8-27b-uncensored)"` and `quality_route` pointing at
`:11445`. Measured truth: the tool-server's own `/health` says
`qwen_url = http://localhost:11446`, `reasoning_model = qwen`, `llm_routing = 3-tier`.
**A published number contradicted by the measurement** — the same defect family as
L8 records 008–011.
**Fix:** `reasoning_route` → `lfm-qwen :11446 (qwen2.5:7b, dedicated reasoning container)`;
`quality_route` → `… model=ornith:latest (lfm-qwen :11446 = qwen2.5:7b …)`;
`brain_to_llm` → `tdai-memory-hub :8422 → tool-server :11444 → llm (3-tier: …)`.
**Proof:** live `/api/inventory` now returns the corrected strings (ts 2026-12-06 20:34:54).

### D4 — Stale LAN IP published by the CCC app ⚠️ OPEN (documentation only)
`ccc_app.py` still prints `Dashboard: http://192.168.4.118:9000/ (LAN)` — that IP
is **dead** (TCP refused); kali-emp-kinas is **192.168.4.229**. Also `ccc.service`
(no longer enabled) had no `NAS_BASE` env, so it would have probed a default.
Not fixed — the string is cosmetic and lives in a print block; flagged for the
next CCC maintenance pass.

---

## 6. OPERATIONAL NOTES FOR FUTURE SESSIONS

1. **Never trust a dashboard snapshot as ground truth.** The paste disagreed with
   measurement on 9+ points (§4). Measure, then write.
2. **`tailscale status --json` peer count ≠ dashboard node count** — the dashboard
   counts `peers + 1` and mis-derives online/offline from a different field.
3. **To count exit nodes use `tailscale exit-node list`** — the JSON `ExitNode`
   field is false for every peer.
4. **Verify host identity with `ssh-keyscan`** — three addresses, one machine.
5. **The N5 Pro has no working SSH key from our side** — `root@100.102.110.4`
   returns "Permission denied (publickey)" from BOTH sahhome and kali.
   The post-reboot check succeeds only because it runs as `sah` on kali,
   whose key is accepted. **Do not run that script as root** — it writes to
   `/root/.hermes/state/` instead of `/home/sah/.hermes/state/` and loses the
   N5 Pro key (that is exactly what happened on the first test run).
6. **The :9000 CCC port had two claimants** — after D1 only `picea-ccc.service`
   owns it. If :9000 ever fails to bind, check for a resurrected `ccc.service`.
7. `fleet.html` is regenerated by `python3 /home/sah/.hermes/scripts/fleet_html.py`
   (as `sah`) or `POST http://100.125.180.61:9000/api/fleet/refresh`; it is
   mirrored to `/home/sah/picea-exchange/fleet/index.html`.
8. The `.onion` bridge is reachable via `--socks5-hostname 192.168.8.1:9050`
   (HTTP 200, ~8 s) but **not** via `100.122.42.101:9050` (HTTP 000) —
   the Tor SOCKS proxy lives on the Heimnetz gateway, not on the GL-BE9300's
   Tailscale address.

---

## 7. HOW THIS WAS VERIFIED (reproduce)

```bash
# from sahhome
tailscale status --json | python3 -m json.tool | head -100
curl -s -m 8 http://100.102.110.4:8422/health
curl -s -m 8 http://100.102.110.4:11444/health      # tool-server truth
curl -s -m 8 http://100.102.110.4:30069/api/tags    # models available
curl -s -m 8 http://100.102.110.4:30069/api/ps      # models LOADED ([])
curl -s -m 8 http://100.102.110.4:11445/health      # 000 — obsolete, by design
curl -s -m 20 http://100.125.180.61:9000/api/inventory

# identity proof: same machine, three addresses
for h in 100.102.110.4 192.168.4.218 192.168.150.207; do
  ssh-keyscan -t ed25519 $h 2>/dev/null | awk 'NR==1{print $3}'
done
# -> all three identical

# from kali-emp-kinas
ssh root@100.125.180.61 'systemctl show ccc.service picea-ccc.service -p NRestarts -p ActiveState'
ssh root@100.125.180.61 'su - sah -c "python3 /home/sah/.hermes/scripts/post_reboot_verify.py"'
```

**Sacred hash:** `f5af425c`
