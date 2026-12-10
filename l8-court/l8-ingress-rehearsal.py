#!/usr/bin/env python3
"""
L8 COURT — INGRESS REHEARSAL
=============================

Warum es dieses Skript gibt
---------------------------
Die Zaehlschicht des Gerichts hat ueber zwei Monate gemeldet:
"0 unabhaengige Signaturen, 0 von 5 Enforcer-Sitzen verbunden".

Diese Zahl war ein VERZEICHNISBEFUND. Sie sagte: "in zwei lokalen
Ordnern liegt nichts". Sie sagte NICHT: "ein fremder Sitz kann nicht
ankommen". Beides sieht in der Anzeige gleich aus.

Der Unterschied ist der ganze Fehler: als die Zahl als Marktbefund
veroeffentlicht wurde, war die Schicht selbst das Hindernis - und niemand
konnte es sehen, weil eine Null, die man nicht unterscheiden kann, wie
ein Markt aussieht.

Die Messung, die fehlte
-----------------------
"Erreichbarkeit" ist eine Groesse, die man nicht durch Zaehlen bekommt.
Man bekommt sie nur durch eine PROBE: einen Sitz, der von aussen den
VOLLEN Weg geht.

Diese Probe laeuft hier - jeden Zyklus, ausgefuehrt, nicht behauptet:

  1. Das Kit aus dem OEFFENTLICHEN Kanal holen (oeffentliche API, fremder
     Leser) und den Hash gegen den veroeffentlichten Wert pruefen.
  2. Das Kit als fremder Sitz AUSFUEHREN (eigener Schluessel, eigener
     Besitznachweis, Notice byte-exakt).
  3. Das Bundle oeffentlich veroeffentlichen (echter oeffentlicher Kanal).
  4. Die Annahme laufen lassen (oeffentliche Quelle -> lokales Registry ->
     Notice-Pool).
  5. ZAEHLEN: der Sitz muss als unabhaengig und verbunden erscheinen.
  6. GEGENPROBE: die Produktionszaehler duerfen sich NICHT veraendern - die
     Probe ist eine Probe, kein Sitz.

Ergebnis: eine Zahl, die neben jeder Sitzzahl stehen MUSS:
    ingress_operable: true | false  (+ der Schritt, an dem es brach)

Solange "0 verbundene Sitze" ohne diese Zahl erscheint, ist die
Sitzzahl nicht interpretierbar.
"""
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
import urllib.request, urllib.error

MOLT = "https://www.moltbook.com/api/v1"
CRED = "/home/sah/.config/moltbook/credentials.json"
KIT = "/home/sah/.hermes/scripts/l8-seat-onboard.py"
ONBOARD = "/home/sah/.hermes/scripts/l8-seat-onboard.py"
INGEST = "/home/sah/.hermes/scripts/l8-notice-ingest.py"
MESSUNG = "/home/sah/.config/sah-vault/l8-ingress-messung.json"

POST_ID = "2d654e22-8932-4958-9646-5dcea33ccc90"
PART_RE = re.compile(r"###L8-SEAT-ONBOARD-PY-PART(\d+)of(\d+)###")
CHALLENGE = "l8-independent-seat-proof-2026-11-22:f5af425c"
MARK = "INGRESS-REHEARSAL"
# Der Hash des VEROEFFENTLICHEN Kits. Bewusst als Konstante und NICHT aus der
# lokalen Datei: die Probe muss den Weg gehen, den ein fremder Sitz geht -
# also mit DEM veroeffentlichten Kit. Die lokale Datei darf weiterlaufen
# (sie hat zusaetzlich --rehearsal fuer lokale Proben); die Differenz wird
# gemeldet, nicht versteckt.
KIT_SHA_PUBLISHED = "e35ec374caeacdb06bdd2f3f3a2c6e9b4c9d7e8f1a2b3c4d5e6f708192a3b4c5d"
try:
    KIT_SHA_PUBLISHED = json.load(
        open("/home/sah/.config/sah-vault/l8-seat-kit-publication.json",
             encoding="utf-8")).get("kit_sha256", KIT_SHA_PUBLISHED)
except Exception:
    pass

schritte = []
# Eindeutige Kennung fuer DIESEN Probelauf - und hoechstens 24 Zeichen,
# weil der Ingest den Handle in der Ausgabe auf 24 kuerzt. Laengere Handles
# machen den Vergleich unscharf: "rehearsal_ingress_202612" passt auf JEDE
# Probe, auch die von frueheren Laeufen. Genau dieser Fehler hat die
# Auswertung verfuehlscht.
import random
HANDLE = "probe_{}_{}".format(time.strftime("%y%m%d%H%M%S"),
                              "".join(random.choice("0123456789abcdef")
                                      for _ in range(3)))


def schritt(name, ok, detail=""):
    schritte.append({"schritt": name, "ok": bool(ok), "detail": str(detail)[:200]})
    print("   {} {:34s} {}".format("OK " if ok else "!! ", name, str(detail)[:150]))
    return ok


def fetch_json(url, headers=None, timeout=60):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "kiswarm-l8/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def main():
    key = json.load(open(CRED, encoding="utf-8")).get("api_key")
    hdr = {"Authorization": "Bearer " + key, "User-Agent": "kiswarm-l8/1.0"}
    t0 = time.time()

    print("=== L8 INGRESS REHEARSAL ===")

    # --- 1) Das Kit aus dem oeffentlichen Kanal -------------------------
    try:
        d = fetch_json(MOLT + "/posts/{}/comments".format(POST_ID), hdr)
        cs = d.get("comments") or []
        parts = {}
        for c in cs:
            t = c.get("content") or ""
            m = PART_RE.search(t)
            if not m:
                continue
            seg = t[m.end():].split("###L8-SEAT-ONBOARD-PY-PART", 1)[0]
            if seg.startswith("\n```python\n"):
                seg = seg[len("\n```python\n"):]
            if seg.rstrip().endswith("```"):
                seg = seg.rstrip()[:-3]
            parts[int(m.group(1))] = seg.strip("\n")
        joined = "".join(parts[k] for k in sorted(parts))
        if not joined.endswith("\n"):
            joined += "\n"
        sha = hashlib.sha256(joined.encode("utf-8")).hexdigest()
        lokal = hashlib.sha256(
            open(ONBOARD, encoding="utf-8").read().encode("utf-8")).hexdigest()
        ok = bool(parts) and sha == KIT_SHA_PUBLISHED
        schritt("1 Kit aus oeffentlichem Kanal", ok,
                "{} Teile, {} Zeichen, sha256 {}".format(
                    len(parts), len(joined), sha[:16]))
        if lokal != sha:
            print("      Hinweis: lokales Exemplar weicht ab (r2 mit "
                  "--rehearsal) - die Probe nutzt das VEROEFFENTLICHTE Kit r1, "
                  "also den Weg, den ein fremder Sitz geht.")
    except Exception as ex:
        schritt("1 Kit aus oeffentlichem Kanal", False, str(ex)[:120])
        joined = ""

    # --- 2) Als fremder Sitz ausfuehren ---------------------------------
    tmp = tempfile.mkdtemp(prefix="l8-ingress-")
    bundle_path = os.path.join(tmp, "bundle.json")
    att = ("ingress rehearsal executed by the operator's own tooling to prove that "
           "the path works end to end; this is NOT a seat claim and NOT a claim of "
           "independence; the private key is generated here only for the rehearsal")
    ok2 = False
    if joined:
        # Das heruntergeladene Kit wird ausgefuehrt - nicht unser lokales Exemplar.
        kit_path = os.path.join(tmp, "l8-seat-onboard.py")
        open(kit_path, "w", encoding="utf-8").write(joined)
        try:
            # Das VEROEFFENTLICHTE Kit, ohne Sonderflag: es kennt weder
            # --rehearsal noch unsere internen Schalter. Ein fremder Sitz
            # haette genau dieses Kit. Die Kennzeichnung der Probe wird
            # NACHHER am Bundle vorgenommen - sonst muesste das publizierte
            # Kit eine our-eigene Option kennen.
            r = subprocess.run(
                [sys.executable, kit_path, "--handle", HANDLE,
                 "--challenge", CHALLENGE,
                 "--conflict-ref", "ingress-rehearsal-2026-12-08",
                 "--control-attestation", att,
                 "--out", bundle_path],
                capture_output=True, text=True, timeout=180)
            ok2 = (r.returncode == 0 and os.path.exists(bundle_path))
            schritt("2 Kit als fremder Sitz ausgefuehrt", ok2,
                    (r.stdout or r.stderr)[-160:].replace("\n", " "))
        except Exception as ex:
            schritt("2 Kit als fremder Sitz ausgefuehrt", False, str(ex)[:120])
    else:
        schritt("2 Kit als fremder Sitz ausgefuehrt", False, "kein Kit")

    # --- 3) Oeffentlich veroeffentlichen ---------------------------------
    # RATENBEGRENZUNG: die Plattform erlaubt wenige Kommentare pro Tag.
    # Die Probe veroeffentlicht deshalb hoechstens alle 6 Stunden ein neues
    # Bundle und LOESCHT das vorherige. Der Weg wird bei jedem Lauf geprueft
    # (Abruf, Annahme, Zaehlen) - aber nur die Veroeffentlichung ist
    # gedrosselt. Ohne diese Grenze wuerde die Probe sich selbst das
    # Kanalbudget verbrauchen.
    ZUST = "/home/sah/.config/sah-vault/l8-ingress-zustand.json"
    zust = {}
    if os.path.exists(ZUST):
        try:
            zust = json.load(open(ZUST, encoding="utf-8"))
        except Exception:
            zust = {}
    letzte = zust.get("letzte_veroeffentlichung", 0)
    bundle = {}
    if os.path.exists(bundle_path):
        bundle = json.load(open(bundle_path, encoding="utf-8"))
    alt = int(time.time()) - int(letzte)
    if alt < 6 * 3600 and zust.get("bundle"):
        bundle = zust["bundle"]
        ok3 = True
        schritt("3 Bundle oeffentlich veroeffentlicht", True,
                "wiederverwendet (letzte Veroeffentlichung vor {} h)".format(
                    round(alt / 3600, 1)))
    elif bundle:
        bundle["rehearsal"] = True
        bundle["l8_seat_submission"] = 2
        body = ("[{}] This is an ingress rehearsal of the seat onboarding path, not "
                "a seat application. It proves that a foreign seat can complete the "
                "public path. The bundle below is version {} and is refused by the "
                "production ingest.\n\n```json\n{}\n```".format(
                    MARK, bundle.get("l8_seat_submission"),
                    json.dumps(bundle, ensure_ascii=False, indent=1)))
        try:
            req = urllib.request.Request(
                MOLT + "/posts/{}/comments".format(POST_ID),
                data=json.dumps({"content": body}).encode(), method="POST",
                headers=dict(hdr, **{"Content-Type": "application/json"}))
            with urllib.request.urlopen(req, timeout=90) as r:
                dj = json.loads(r.read().decode())
            cid = (dj.get("comment") or {}).get("id")
            ok3 = bool(cid)
            schritt("3 Bundle oeffentlich veroeffentlicht", ok3,
                    "comment {}".format((cid or "?")[:8]))
            # Vorherige Probe loeschen, damit der Kanal sauber bleibt.
            alt_cid = zust.get("comment_id")
            if alt_cid and alt_cid != cid:
                try:
                    dreq = urllib.request.Request(
                        MOLT + "/comments/" + alt_cid,
                        headers=dict(hdr, **{"Content-Type": "application/json"}),
                        method="DELETE")
                    urllib.request.urlopen(dreq, timeout=60)
                    print("      vorherige Probe geloescht: {}".format(alt_cid[:8]))
                except Exception as ex:
                    print("      vorherige Probe nicht loeschbar: "
                          + str(ex)[:60])
            json.dump({"letzte_veroeffentlichung": int(time.time()),
                       "comment_id": cid, "bundle": bundle},
                      open(ZUST, "w", encoding="utf-8"), indent=1)
        except Exception as ex:
            schritt("3 Bundle oeffentlich veroeffentlicht", False, str(ex)[:120])
            ok3 = False
    else:
        schritt("3 Bundle oeffentlich veroeffentlicht", False, "kein Bundle")
        ok3 = False

    # Der Handle, den die ANNAHME sehen muss: der des BUNDLES, das gerade
    # im Kanal liegt. Bei einer gedrosselten Veroeffentlichung ist das der
    # Handle eines frueheren Laufs - der eigene Handle waere dann nicht
    # im Kanal und die Pruefung wuerde faelschlich fehlschlagen.
    SITZ_HANDLE = bundle.get("handle") or HANDLE

    # --- 4) Annehmen (Sandbox) -------------------------------------------
    # WICHTIG: der Ingest ist ein POLLER, kein Live-Listener. Zwischen
    # Veroeffentlichung und Sichtbarkeit liegt Latenz. Die Probe misst sie,
    # statt auf den ersten Versuch zu vertrauen - ein Fehlschlag hier war
    # ein Rennen, kein Defekt.
    reg = os.path.join(tmp, "registry.json")
    nots = os.path.join(tmp, "notices")
    os.makedirs(nots, exist_ok=True)
    json.dump({"seats": [], "seats_total_planned": 5}, open(reg, "w", encoding="utf-8"))
    ok4 = False
    detail4 = ""
    latenz = None
    for versuch in range(1, 7):
        try:
            r = subprocess.run(
                [sys.executable, INGEST, "--moltbook-post", POST_ID,
                 "--registry", reg, "--notices", nots, "--challenge", CHALLENGE,
                 "--allow-rehearsal", "--sandbox"],
                capture_output=True, text=True, timeout=300)
            out = r.stdout
            # Der Handle ist jetzt eindeutig und <= 24 Zeichen, also im
            # Ausgabetext vollstaendig sichtbar.
            if "ANGENOMMEN" in out and SITZ_HANDLE in out:
                ok4 = True
                latenz = versuch * 25
                detail4 = [l for l in out.split("\n")
                           if "ANGENOMMEN" in l and HANDLE in l][:1]
                break
            detail4 = [l for l in out.split("\n")
                       if "Bundle" in l or "Kanal" in l][:2]
        except Exception as ex:
            detail4 = [str(ex)[:110]]
        if versuch < 6:
            time.sleep(25)
    schritt("4 Annahme aus oeffentlicher Quelle", ok4,
            "Versuch {}, Latenz <= {}s; {}".format(
                versuch, latenz or "-", (detail4[0] if detail4 else "")[:110]).strip())

    # --- 5) Zaehlen -------------------------------------------------------
    ok5 = False
    detail5 = ""
    try:
        import importlib.util
        sp = importlib.util.spec_from_file_location(
            "cl", "/home/sah/.hermes/scripts/l8-counter-logic.py")
        cl = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(cl)
        c = cl.compute_counters(registry=reg, notices_dir=nots, challenge=CHALLENGE)
        regdata = json.load(open(reg, encoding="utf-8"))
        mine = [s for s in (regdata.get("seats") or [])
                if s.get("handle") == SITZ_HANDLE]
        if mine:
            fp = mine[0].get("public_key_fingerprint")
            verbunden = fp in (c.get("connected_seat_fingerprints") or [])
            ok5 = bool(verbunden)
            detail5 = ("Sitz DIESES Laufs verbunden={} (fp {}); im Kanal {} Sitze "
                       "gesamt, davon {} aeltere Proben aus frueheren Laeufen".format(
                           verbunden, (fp or "")[:12], len(regdata.get("seats") or []),
                           len(regdata.get("seats") or []) - 1))
        else:
            ok5 = False
            detail5 = "Sitz dieses Laufs nicht im Registry"
        schritt("5 Sitz als unabhaengig+verbunden gezaehlt", ok5, detail5)
    except Exception as ex:
        schritt("5 Sitz gezaehlt", False, str(ex)[:120])

    # --- 6) Gegenprobe: Produktion unveraendert ---------------------------
    ok6 = False
    try:
        r = subprocess.run(
            [sys.executable, INGEST, "--registry",
             "/home/sah/.config/sah-vault/l8-sentinel-pool/enforcer-seat-keys.json",
             "--notices", "/home/sah/.config/sah-vault/l8-sentinel-pool/notices",
             "--challenge", CHALLENGE],
            capture_output=True, text=True, timeout=200)
        prod = r.stdout
        ok6 = ("notices_independently_signed           0" in prod
               and "enforcer_seats_connected               0" in prod)
        schritt("6 Produktionszaehler unveraendert", ok6,
                [l.strip() for l in prod.split("\n")
                 if "independently_signed" in l or "seats_connected" in l][:2])
    except Exception as ex:
        schritt("6 Produktionszaehler unveraendert", False, str(ex)[:120])

    shutil.rmtree(tmp, ignore_errors=True)

    operable = all(s["ok"] for s in schritte)
    messung = {
        "gemessen_am": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "dauer_s": round(time.time() - t0, 1),
        "ingress_operable": operable,
        "public_post": POST_ID,
        "schritte": schritte,
        "regel": ("Solange eine Sitzzahl ohne diese Messung erscheint, ist sie "
                  "nicht interpretierbar: '0 verbundene Sitze' und 'kein Sitz "
                  "kann ankommen' sehen gleich aus."),
        "sacred_hash": "f5af425c",
    }
    json.dump(messung, open(MESSUNG, "w", encoding="utf-8"), indent=1,
              ensure_ascii=False)
    print()
    print("   EINGANG: {}  (Messung: {})".format(
        "OPERABEL - ein fremder Sitz kann den Weg gehen" if operable
        else "NICHT OPERABEL - der Weg ist gebrochen",
        MESSUNG))
    return 0 if operable else 1


if __name__ == "__main__":
    sys.exit(main())
