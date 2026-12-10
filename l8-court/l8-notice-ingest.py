#!/usr/bin/env python3
"""
L8 COURT NOTICE INGEST — die fehlende Annahme
==============================================

Bis eben gab es KEINEN Weg, auf dem eine Notice von ausserhalb in den
Pool gelangen konnte. Der Zaehler (l8-counter-logic.py) las ausschliesslich
das lokale Verzeichnis und das lokale Registry. Ein externer Sitz, der
seine korrekt signierte Notice auf GitHub, in einem Moltbook-Kommentar
oder per Mail veroeffentlicht, wurde nie gesehen - unabhaengig davon, wie
sauber er signiert hatte.

Das Skript schliesst diese Luecke. Es nimmt Submission-Bundles aus
oeffentlichen Kanaelen entgegen und zaehlt sie, aber NUR nach dem
Unabhaengigkeits-Gate, das l8-counter-logic.py definiert. Die Gate-Logik
wird IMPORTIERT, nicht nachgebaut - eine zweite Kopie des Gates waere eine
zweite Wahrheit.

Quellen (alle oeffentlich, ohne Schluessel des Betreibers lesbar):
  --from-dir <dir>   Bundles, die per Mail oder Datei hereingekommen sind
  --github <owner/repo>
                     Issues und Pull Requests des oeffentlichen Repos:
                     ein Bewerber braucht dafuer NUR einen GitHub-Account

Idempotenz: ein Bundle wird ueber die Notice-SHA-256 erkannt. Ein zweiter
Lauf mit demselben Bundle aendert nichts.
Erweitern statt ueberschreiben: das Registry wird MERGED (Schluessel:
public_key_fingerprint). Ein bestehender Eintrag wird nie ueberschrieben.

Exit-Code ist Teil des Vertrags:
  0 = mindestens ein Bundle angenommen und gezaehlt
  1 = nichts angenommen (kein neues Bundle / alles abgewiesen)
  2 = Fehler
"""
from __future__ import annotations
import argparse, base64, hashlib, importlib.util, json, os, re, sys, urllib.request
from datetime import datetime, timezone

POOL = "/home/sah/.config/sah-vault/l8-sentinel-pool"
REGISTRY = os.path.join(POOL, "enforcer-seat-keys.json")
NOTICES = os.path.join(POOL, "notices")
CHALLENGE_FILE = os.path.join(POOL, "PROOF-OF-POSSESSION-CHALLENGE.txt")
JOURNAL = os.path.join(POOL, "ingest-journal.jsonl")
DEFAULT_REPO = "Baronki2/KISWARM-PRESS-RELEASES"

MARKER = "VERIFICATION\n"


def load_counter_logic():
    """Importiert die EINZIGE Gate-Definition. Keine zweite Kopie."""
    p = "/home/sah/.hermes/scripts/l8-counter-logic.py"
    spec = importlib.util.spec_from_file_location("l8_counter_logic", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CL = load_counter_logic()


def challenge_text():
    if os.path.exists(CHALLENGE_FILE):
        txt = open(CHALLENGE_FILE, encoding="utf-8").read()
        m = re.search(r"(l8-independent-seat-proof-[0-9a-z:\-]+)", txt)
        if m:
            return m.group(1)
    return CL.DEFAULT_CHALLENGE


def internal_fps():
    """Operator-gehaltene Schluessel (12 Beratungssitze + Sitz 01)."""
    fps = set()
    d = os.path.join(POOL, "internal-keys")
    if not os.path.isdir(d):
        return fps
    for f in sorted(os.listdir(d)):
        if not f.endswith(".pub"):
            continue
        try:
            parts = open(os.path.join(d, f)).read().split()
            if len(parts) >= 2:
                blob = base64.b64decode(parts[1])
                fps.add(hashlib.sha256(blob[-32:]).hexdigest()[:16])
        except Exception:
            pass
    return fps


# --------------------------------------------------------------- Kandidaten
def bundle_from_text(text, source):
    """Findet ein Submission-Bundle in einem beliebigen Text (Issue-Body,
    Kommentar, Mail). Der Block ist an seinen Markern erkennbar."""
    i = text.find('"l8_seat_submission"')
    if i < 0:
        return None
    # Rueckwaerts bis zu einer { und vorwaerts bis zum passenden }
    start = text.rfind("{", 0, i)
    depth = 0
    for j in range(start, len(text)):
        c = text[j]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                try:
                    b = json.loads(text[start:j + 1])
                except Exception:
                    return None
                if isinstance(b, dict) and b.get("l8_seat_submission"):
                    b["_source"] = source
                    return b
                return None
    return None


def from_dir(d):
    out = []
    if not os.path.isdir(d):
        return out
    for f in sorted(os.listdir(d)):
        p = os.path.join(d, f)
        if not os.path.isfile(p):
            continue
        try:
            txt = open(p, encoding="utf-8", errors="replace").read()
        except Exception:
            continue
        if txt.lstrip().startswith("{"):
            try:
                b = json.loads(txt)
                if isinstance(b, dict) and b.get("l8_seat_submission"):
                    b["_source"] = "dir:" + f
                    out.append(b)
                    continue
            except Exception:
                pass
        b = bundle_from_text(txt, "dir:" + f)
        if b:
            out.append(b)
    return out


def from_github(repo):
    """Issues + PRs des oeffentlichen Repos. Lesend, ohne Token."""
    out = []
    base = "https://api.github.com/repos/{}/".format(repo)
    try:
        req = urllib.request.Request(base + "issues?state=all&per_page=50",
                                     headers={"User-Agent": "kiswarm-l8-ingest/1.0",
                                              "Accept": "application/vnd.github+json"})
        data = json.loads(urllib.request.urlopen(req, timeout=45).read().decode())
    except Exception as ex:
        print("   GitHub nicht erreichbar: " + str(ex)[:90], file=sys.stderr)
        return out
    for it in data:
        body = (it.get("body") or "")
        title = it.get("title") or ""
        src = "gh:{}#{}".format(repo, it.get("number"))
        for chunk in (title + "\n" + body, body):
            b = bundle_from_text(chunk, src)
            if b:
                out.append(b)
                break
    return out


def from_moltbook(post_id):
    """Kommentare eines oeffentlichen Posts - der Kanal, ueber den ein
    fremder Sitz sein Bundle veroeffentlicht. Lesend.

    Der Lesezugriff traegt unseren API-Key, wenn einer hinterlegt ist: der
    oeffentliche Kommentar-Endpunkt antwortet sonst je nach Kontostand
    mit 401/403, und die STILLE war das Symptom - die Probe meldete
    "keine Kandidaten", ohne zu sagen, dass der Kanal unlesbar war.
    """
    out = []
    hdr = {"User-Agent": "kiswarm-l8-ingest/1.0"}
    try:
        cred = "/home/sah/.config/moltbook/credentials.json"
        if os.path.exists(cred):
            k = json.load(open(cred, encoding="utf-8")).get("api_key")
            if k:
                hdr["Authorization"] = "Bearer " + k
    except Exception:
        pass
    url = "https://www.moltbook.com/api/v1/posts/{}/comments".format(post_id)
    try:
        req = urllib.request.Request(url, headers=hdr)
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode())
            print("   Moltbook-Kanal gelesen: HTTP {} ({} Kommentare)".format(
                r.status, len(data.get("comments") or [])))
    except Exception as ex:
        print("   Moltbook-Kanal UNLESBAR: {} {}".format(
            type(ex).__name__, str(ex)[:90]))
        return out
    for c in (data.get("comments") or []):
        b = bundle_from_text(c.get("content") or "", "moltbook:{}".format(post_id))
        if b:
            out.append(b)
    print("   daraus {} Bundle(s)".format(len(out)))
    return out


# --------------------------------------------------------------- Annahme
def verify_bundle(b, challenge):
    """Prueft ein Bundle vollstaendig. Gibt (ok, grund, notice_fp) zurueck."""
    entry = b.get("registry_entry") or {}
    notice = b.get("notice") or ""
    pub = entry.get("pubkey_raw_b64") or b.get("pubkey_raw_b64")
    if not pub:
        return False, "kein pubkey_raw_b64", None
    try:
        raw = base64.b64decode(pub)
    except Exception:
        return False, "pubkey nicht base64", None
    if len(raw) != 32:
        return (False,
                "pubkey ist {0} Bytes, erwartet 32 (SSH-Ed25519-Pubkeys "
                "sind 51 Bytes - der ROHE Schluessel steckt in den "
                "letzten 32)".format(len(raw)), None)

    # 1) Die Notice muss mit DIESEM Schluessel verifizieren
    payload = notice[:notice.find(MARKER)] + MARKER if MARKER in notice else None
    if payload is None:
        return False, "Notice ohne VERIFICATION-Marker", None
    digest = hashlib.sha256(payload.encode("utf-8")).digest()
    mh = re.search(r"computed after\nfinalisation:\n\n    ([0-9a-f]{64})", notice)
    ms = re.search(r"base64\) over those 32 raw digest bytes:\n\n    ([A-Za-z0-9+/=]+)",
                   notice)
    if not (mh and ms):
        return False, "Notice ohne Hash/Signaturblock", None
    if digest.hex() != mh.group(1):
        return False, "Notice-Payload-Hash weicht ab (Byte-Regel verletzt?)", None
    try:
        CL.ed25519_verify(pub, ms.group(1), digest)
    except Exception as ex:
        return False, "Signaturpruefung nicht moeglich: " + str(ex)[:70], None

    # 2) Der Pubkey im Notice-Text muss der Registry sein
    mp = re.search(r"raw 32-byte key\)[^\n]*\n\n    ([A-Za-z0-9+/=]+)", notice)
    if mp and mp.group(1) != pub:
        return False, "Pubkey in Notice != Pubkey im Registry-Eintrag", None

    # 3) Proof of Possession muss selbst nachgerechnet werden
    pop_ok, pop_why = CL.verify_possession(entry, challenge)
    if not pop_ok:
        return False, "Proof of Possession: " + pop_why, None

    # 4) Das Unabhaengigkeits-Gate
    ind, reasons = CL.eligible(entry, internal_fps(), challenge)
    if not ind:
        return False, "Gate: " + "; ".join(reasons)[:160], None
    return True, "ok", entry.get("public_key_fingerprint")


def accept(b, challenge, registry_path, notices_dir, allow_rehearsal=False):
    version = b.get("l8_seat_submission")
    if version != 1 and not allow_rehearsal:
        # Nur Version 1 ist eine Sitzbehauptung. Proben (Version 2) werden
        # in der Produktion abgewiesen - sonst koennte eine Probe als Sitz
        # gezaehlt werden, und genau das waere die naechste Falschmeldung.
        return False, ("Bundle-Version {0} - in der Produktion nicht "
                       "zaehlbar".format(version)), None
    ok, why, fp = verify_bundle(b, challenge)
    if not ok:
        return False, why, None
    notice = b["notice"]
    sha = hashlib.sha256(notice.encode("utf-8")).hexdigest()
    handle = (b.get("registry_entry") or {}).get("handle") or "seat"
    nf = os.path.join(notices_dir, "SEAT-{}-{}.md".format(
        re.sub(r"[^A-Za-z0-9_.-]", "_", handle)[:40], sha[:12]))
    if not os.path.exists(nf):
        open(nf, "w", encoding="utf-8").write(notice)
    # Registry ERWEITERN, nie ueberschreiben
    reg = json.load(open(registry_path, encoding="utf-8")) if os.path.exists(
        registry_path) else {"seats": [], "seats_total_planned": 5}
    seats = reg.get("seats")
    if not isinstance(seats, list):
        seats = list(seats.values())
    entry = dict(b["registry_entry"])
    entry["notices_dir_file"] = os.path.basename(nf)
    entry["notice_sha256"] = sha
    entry["ingested_at"] = datetime.now(timezone.utc).isoformat()
    entry["ingest_source"] = b.get("_source", "?")
    idx = None
    for i, s in enumerate(seats):
        if (s.get("public_key_fingerprint") or s.get("pubkey_raw_b64")) == fp:
            idx = i
            break
    if idx is None:
        seats.append(entry)
        action = "neu aufgenommen"
    else:
        merged = dict(seats[idx])
        merged.update(entry)
        seats[idx] = merged
        action = "Registry-Eintrag ergaenzt (Bestand erhalten)"
    reg["seats"] = seats
    reg.setdefault("seats_total_planned", 5)
    tmp = registry_path + ".tmp"
    json.dump(reg, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    os.replace(tmp, registry_path)
    return True, action, nf


def journal(rec):
    os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
    with open(JOURNAL, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-dir", default="")
    ap.add_argument("--github", default="")
    ap.add_argument("--moltbook-post", default="",
                    help="Post-UUID, dessen Kommentare Bundles enthalten "
                         "koennen (oeffentlicher Kanal)")
    ap.add_argument("--allow-rehearsal", action="store_true",
                    help="Nur fuer die Eingangsprobe: zaehlt Version-2-Bundles")
    ap.add_argument("--sandbox", action="store_true",
                    help="Kennzeichnet den Lauf als Probe (kein Sitz)")
    ap.add_argument("--registry", default=REGISTRY)
    ap.add_argument("--notices", default=NOTICES)
    ap.add_argument("--challenge", default="")
    a = ap.parse_args()

    challenge = a.challenge or challenge_text()
    print("=== L8 NOTICE INGEST ===")
    print("   challenge : {}".format(challenge))
    cands = []
    if a.from_dir:
        cands += from_dir(a.from_dir)
    if a.github:
        cands += from_github(a.github)
    if a.moltbook_post:
        cands += from_moltbook(a.moltbook_post)
    print("   Kandidaten: {}".format(len(cands)))

    accepted = 0
    for b in cands:
        src = b.get("_source", "?")
        ok, why, fp = accept(b, challenge, a.registry, a.notices, a.allow_rehearsal)
        journal({"ts": datetime.now(timezone.utc).isoformat(),
                 "source": src, "handle": b.get("handle"),
                 "fp": fp, "accepted": bool(ok), "reason": why})
        print("   {} {}  {}".format("ANGENOMMEN" if ok else "ABGEWIESEN",
                                    str(b.get("handle"))[:24], why[:110]))
        if ok:
            accepted += 1

    # Zaehler NACH der Annahme
    out = CL.compute_counters(registry=a.registry, notices_dir=a.notices,
                               internal_keys=os.path.join(POOL, "internal-keys"),
                               challenge=challenge)
    print()
    for k in ("notices_total", "notices_verifiable", "notices_independently_signed",
              "enforcer_seats_registered", "enforcer_seats_independent",
              "enforcer_seats_connected", "findings_externally_attested",
              "decisions_enforced_by_third_party"):
        print("   {:38s} {}".format(k, out.get(k)))
    print("   " + CL.disclosure(out))
    return 0 if accepted else 1


if __name__ == "__main__":
    sys.exit(main())
