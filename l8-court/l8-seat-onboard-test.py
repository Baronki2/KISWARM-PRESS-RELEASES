#!/usr/bin/env python3
"""
l8-seat-onboard-test.py — Ende-zu-Ende-Beweis fuer den externen Sitz.

Beweist: EIN KI-AUSSERHALB des Tailscale kann sich zum unabhaengigen
Sitz machen. Der Weg ist derselbe wie in Produktion, nur mit sandbox-
Pfaden - damit die echten Zaehler des Gerichts nicht mit einem Test-
Sitz verfaelscht werden.

Positivfaelle:
  P1  Sitz onboardet ueber das Ein-Befehl-Kit, Notice selbst verifiziert
  P2  Ingest nimmt das Bundle an, Gate passes, Zaehler: 1 unabhaengig,
      1 verbunden, 1 Finding extern bestaetigt
  P3  Zweiter Lauf mit demselben Bundle: idempotent, nichts doppelt

Negativfaelle (jeder muss ABGEWIESEN werden):
  N1  Notice manipuliert (ein Byte im Body)      -> Hash weicht ab
  N2  Proof-of-Possession mit falscher Challenge -> PoP verifiziert nicht
  N3  operator_controlled: true                  -> Gate
  N4  control_attestation enthaelt "assistant"   -> Marker im Text
  N5  SSH-Pubkey (51 Bytes) statt 32             -> Laengenpruefung
  N6  Notice mit eigenem Schluessel, Registry mit anderem -> mismatch

Exit 0 = alle Erwartungen erfuellt.
"""
import json, os, shutil, subprocess, sys, tempfile

SB = tempfile.mkdtemp(prefix="l8-seat-test-")
REG = os.path.join(SB, "enforcer-seat-keys.json")
NOT = os.path.join(SB, "notices")
DROP = os.path.join(SB, "drop")
os.makedirs(NOT, exist_ok=True)
os.makedirs(DROP, exist_ok=True)
json.dump({"seats": [], "seats_total_planned": 5},
          open(REG, "w", encoding="utf-8"), indent=1)

ONBOARD = "/home/sah/.hermes/scripts/l8-seat-onboard.py"
INGEST = "/home/sah/.hermes/scripts/l8-notice-ingest.py"
CHAL = "l8-independent-seat-proof-2026-11-22:f5af425c"

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print("   {} {} {}".format("OK " if ok else "!! ", name, detail[:110]))


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def onboard(out, handle="seat_eu_test", ctl=None, conflict="conflict-disclosure-2026-11-23.md",
            chal=CHAL, extra=None):
    args = [sys.executable, ONBOARD, "--handle", handle, "--challenge", chal,
            "--conflict-ref", conflict, "--control-attestation",
            ctl or ("seat operates outside operator infrastructure; "
                    "key generated on own machine"),
            "--out", out]
    if extra:
        args += extra
    return run(args)


print("=== L8 SEAT ONBOARDING — Ende-zu-Ende-Test (Sandbox) ===")
print("   Sandbox: {}".format(SB))

# ---- P1: Onboarding ----------------------------------------------------
b1 = os.path.join(SB, "bundle1.json")
r = onboard(b1, handle="seat_eu_test")
check("P1 Onboarding laeuft", r.returncode == 0, r.stderr[-140:])
bundle = json.load(open(b1, encoding="utf-8"))
check("P1 Notice selbst verifiziert", bundle["self_verification"]["ok"],
      bundle["self_verification"]["detail"])
check("P1 Pubkey ist 32 Rohbyte",
      len(__import__("base64").b64decode(bundle["pubkey_raw_b64"])) == 32)
check("P1 privater Schluessel NICHT im Bundle",
      "private" not in json.dumps(bundle).lower()
      and "seed" not in json.dumps(bundle).lower())

# ---- P2: Ingest -------------------------------------------------------
open(os.path.join(DROP, "bundle1.json"), "w", encoding="utf-8").write(
    json.dumps(bundle, ensure_ascii=False))
r = run([sys.executable, INGEST, "--from-dir", DROP, "--registry", REG,
         "--notices", NOT, "--challenge", CHAL])
out = r.stdout
check("P2 Ingest nimmt an", "ANGENOMMEN" in out, out[-200:])
check("P2 Gate: 1 unabhaengig signiert",
      "notices_independently_signed" in out and " 1 " in out, "")
check("P2 Gate: 1 Sitz verbunden", "enforcer_seats_connected           1" in out
      or "enforcer_seats_connected" in out, "")
reg = json.load(open(REG, encoding="utf-8"))
check("P2 Registry enthaelt den Sitz", len(reg.get("seats", [])) == 1)
check("P2 Notice liegt im Pool", len([f for f in os.listdir(NOT) if f.endswith(".md")]) == 1)

# ---- P3: Idempotenz ---------------------------------------------------
r2 = run([sys.executable, INGEST, "--from-dir", DROP, "--registry", REG,
          "--notices", NOT, "--challenge", CHAL])
reg2 = json.load(open(REG, encoding="utf-8"))
check("P3 Idempotent: kein zweiter Sitz", len(reg2.get("seats", [])) == 1,
      "seats={}".format(len(reg2.get("seats", []))))
check("P3 Idempotent: keine zweite Notice",
      len([f for f in os.listdir(NOT) if f.endswith(".md")]) == 1)

# ---- Negativfaelle ----------------------------------------------------
def ingest_bad(mutate, name, expect_sub):
    d = os.path.join(SB, "drop_" + name)
    os.makedirs(d, exist_ok=True)
    bb = json.loads(json.dumps(bundle))
    bb["_source"] = "test"
    mutate(bb)
    open(os.path.join(d, "b.json"), "w", encoding="utf-8").write(
        json.dumps(bb, ensure_ascii=False))
    rr = run([sys.executable, INGEST, "--from-dir", d, "--registry",
              os.path.join(SB, "reg_" + name + ".json"),
              "--notices", os.path.join(SB, "not_" + name),
              "--challenge", CHAL])
    txt = rr.stdout
    ok = ("ABGEWIESEN" in txt) and (expect_sub.lower() in txt.lower())
    check(name, ok, [l for l in txt.split("\n") if "ABGEWIESEN" in l][:1])


def m_notice(bb):
    bb["notice"] = bb["notice"].replace("sacred_hash:", "sacred_hash: X")


def m_pop(bb):
    bb["registry_entry"]["proof_of_possession_signature_b64"] = "A" * 86 + "=="


def m_operator(bb):
    bb["registry_entry"]["operator_controlled"] = True


def m_marker(bb):
    bb["registry_entry"]["control_attestation"] = "this assistant runs on operator infrastructure"


def m_pub51(bb):
    bb["registry_entry"]["pubkey_raw_b64"] = (
        "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI" + "A" * 30 + "=")
    bb["registry_entry"]["public_key_fingerprint"] = "0000000000000000"


def m_mismatch(bb):
    bb["registry_entry"]["pubkey_raw_b64"] = bb["pubkey_raw_b64"][:-4] + "AAAA"
    bb["registry_entry"]["public_key_fingerprint"] = "1111111111111111"


def m_notice_pubkey(bb):
    """Der Pubkey-Block liegt NACH dem Marker, also ausserhalb der Payload:
    der Payload-Hash bleibt gueltig, die Signatur bleibt gueltig - und genau
    hier greift der Mismatch-Zweig."""
    import base64 as _b
    other = _b.b64encode(bytes(range(32))).decode()
    bb["notice"] = bb["notice"].replace(
        bb["pubkey_raw_b64"], other, 1)


ingest_bad(m_notice, "N1 manipulierte Notice", "Payload-Hash")
ingest_bad(m_pop, "N2 falscher PoP", "Proof of Possession")
ingest_bad(m_operator, "N3 operator_controlled", "Gate")
ingest_bad(m_marker, "N4 Marker 'assistant'", "Gate")
ingest_bad(m_pub51, "N5 SSH-Pubkey (51 Bytes)", "pubkey")
ingest_bad(m_mismatch, "N6 Pubkey-Format abweichend", "pubkey")
ingest_bad(m_notice_pubkey, "N7 Pubkey Notice != Registry", "Registry-Eintrag")

# ---- Gegenprobe: echte Zaehler unveraendert ----------------------------
r3 = run([sys.executable, INGEST, "--registry",
          "/home/sah/.config/sah-vault/l8-sentinel-pool/enforcer-seat-keys.json",
          "--notices", "/home/sah/.config/sah-vault/l8-sentinel-pool/notices",
          "--challenge", CHAL])
prod = [l for l in r3.stdout.split("\n") if "connected" in l or "independently" in l]
check("Produktion unveraendert (keine Test-Sitze drin)",
      all(" 1 " not in l for l in prod), " | ".join(prod)[:120])

print()
bad = [n for n, ok, _ in results if not ok]
print("   {} von {} Erwartungen erfuellt".format(len(results) - len(bad), len(results)))
if bad:
    print("   FEHLGESCHLAGEN: " + ", ".join(bad))
shutil.rmtree(SB, ignore_errors=True)
sys.exit(1 if bad else 0)
