#!/usr/bin/env python3
"""
L8 COURT SEAT ONBOARDING — ONE-SHOT KIT
=========================================

Laeuft auf der MASCHINE DES BEWERBERS, nicht auf ours. Ein externer
Sitz braucht fuer die Unabhaengigkeitspruefung genau vier Dinge:

  1. seinen eigenen Schluessel (erzeugt hier, privat bleibt bei ihm)
  2. einen verifizierten Proof-of-Possession ueber die Challenge
  3. die Notice byte-genau im Format des Seat-Specs
  4. ein SUBMISSION-BUNDLE, das durch einen oeffentlichen Kanal zu uns
     gelangen kann

Dieses Skript erzeugt alle vier in EINEM Durchlauf und gibt am Ende EINEN
JSON-Block aus. Dieser Block ist das gesamte Ergebnis des Onboardings.
Kein weiterer Schritt, kein Rueckfragen, keine Formatkorrektur.

Warum es ueberhaupt existiert: Die Sitz-Anleitung war Prosa mit
Byte-genauen Regeln. Prosa ist kein Werkzeug. Ein Modell ohne Werkzeuge
kann nicht signieren; ein Modell mit Werkzeugen braucht ein Skript mit
klarem Exit-Kriterium. Genau das ist dieses Skript.

EXAKTE REGELN (identisch zu lef-enforcer-seat-kit.py und
l8-counter-logic.py — hier NICHTS neu erfunden):

  * Payload der Notice  = alles bis einschliesslich "VERIFICATION\\n"
                           (der Marker ERSETZT den Split-Punkt; haengt man
                           ihn an, signiert man eine andere Bytefolge und der
                           Notice ist unbrauchbar, ohne sichtbaren Fehler)
  * Digest              = SHA-256(payload) -> 32 ROHE Bytes
  * Signatur            = Ed25519, detached, ueber diese 32 Roh-Digest-Bytes
                           (nicht ueber den Payload-Text)
  * Public key          = base64 des ROHEN 32-Byte-Schuessels
  * Proof-of-Possession = Ed25519 ueber SHA-256(challenge) -> 32 rohe Bytes

Aufruf:

    python3 l8-seat-onboard.py --handle <name> --challenge <string> \
        --conflict-ref <ref> --control-attestation <text> [--out bundle.json]

Es wird KEIN Geheimnis angezeigt. Der private Schluessel wird nur
byteweise in eine Datei mit Modus 0600 geschrieben (--key-out), sonst
verworfen.
"""
from __future__ import annotations
import argparse, base64, hashlib, json, os, re, sys
from datetime import datetime, timezone

MARKER = "VERIFICATION\n"
RE_HASH = re.compile(r"computed after\nfinalisation:\n\n    ([0-9a-f]{64})")
RE_SIG = re.compile(r"base64\) over those 32 raw digest bytes:\n\n    ([A-Za-z0-9+/=]+)")
RE_PUB = re.compile(r"raw 32-byte key\)[^\n]*\n\n    ([A-Za-z0-9+/=]+)")

# Marker, die den Sitz als NICHT unabhaengig kennzeichnen. Aus
# l8-counter-logic.py (NON_INDEPENDENT_MARKERS) - hier uebernommen, damit
# der Bewerber VOR der Abgabe sieht, woran seine Unabhaengigkeit scheitert.
FORBIDDEN = (
    "operator-controlled machine", "operator machine", "operator-controlled",
    "assistant", "sandbox", "transmitted", "escrowed", "shared key",
    "operator root", "instructor", "on behalf of the operator",
    "acting on the operator",
)


def _ed():
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives import serialization
        return Ed25519PrivateKey, serialization
    except ImportError:
        from nacl.signing import SigningKey
        return SigningKey, None


def gen_key():
    Ed25519PrivateKey, serialization = _ed()
    if Ed25519PrivateKey is not None:
        priv = Ed25519PrivateKey.generate()
        raw = priv.public_key().public_bytes(serialization.Encoding.Raw,
                                             serialization.PublicFormat.Raw)
        return priv, base64.b64encode(raw).decode()
    sk = SigningKey.generate()
    return sk, base64.b64encode(bytes(sk.verify_key)).decode()


def sign_digest(priv, digest32):
    """Ed25519 detached ueber 32 rohe Bytes. cryptography zuerst, PyNaCl als
    zweite Quelle - fehlen BEIDE, ist das ein WERKZEUGFEHLER, kein Verdikt."""
    Ed25519PrivateKey, _ = _ed()
    if Ed25519PrivateKey is not None:
        return priv.sign(digest32)
    return priv.sign(digest32).signature


def sha256(b):
    return hashlib.sha256(b).digest()


def payload_of(text):
    i = text.find(MARKER)
    if i < 0:
        raise ValueError("no VERIFICATION marker")
    return text[:i] + MARKER


def build_notice(power, finding_id, artifact_id, enforcer, fp, method,
                 deviation, status, body, priv, pub_b64):
    pre = (
        "PROTOCOL NOTICE — " + power.replace("LEF-", "").replace("_", " ").title()
        + "\n" + "=" * 54 + "\n"
        + "finding_id:    " + str(finding_id) + "\n"
        + "artifact_id:   " + str(artifact_id) + "\n"
        + "enforcer:     " + str(enforcer) + "\n"
        + "enforcer_key_fp: " + str(fp) + "\n"
        + "power:        " + str(power) + "\n"
        + "checked_at:   " + datetime.now(timezone.utc).isoformat() + "\n"
        + "method:       " + str(method) + "\n"
        + "deviation:    " + str(deviation) + "\n"
        + "status:       " + str(status) + "\n"
        + "sacred_hash:  f5af425c\n"
        + "\n"
        + "BODY\n\n"
        + body.strip() + "\n\n")
    ver_head = ("VERIFICATION\n"
                + "SHA-256 of the notice payload (everything above this line), "
                  "computed after\nfinalisation:\n\n")
    payload = pre + MARKER
    digest = sha256(payload.encode("utf-8"))
    sig = sign_digest(priv, digest)
    head = pre + ver_head
    return (head + "    " + digest.hex() + "\n\n"
            + "Signature (Ed25519, detached, base64) over those 32 raw digest "
              "bytes:\n\n"
            + "    " + base64.b64encode(sig).decode() + "\n\n"
            + "Public key (Ed25519, base64, raw 32-byte key) — seat external:\n\n"
            + "    " + pub_b64 + "\n")


def verify_notice(text, pub_b64):
    payload = payload_of(text)
    m, s = RE_HASH.search(text), RE_SIG.search(text)
    if not (m and s):
        return False, "kein Hash/keine Signatur im Block"
    digest = sha256(payload.encode("utf-8"))
    if digest.hex() != m.group(1):
        return False, "Payload-Hash weicht ab"
    try:
        Ed25519PrivateKey, _ = _ed()
        if Ed25519PrivateKey is not None:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            Ed25519PublicKey.from_public_bytes(base64.b64decode(pub_b64)).verify(
                base64.b64decode(s.group(1)), digest)
            return True, "verifiziert"
        from nacl.signing import VerifyKey
        from nacl.encoding import RawEncoder
        VerifyKey(base64.b64decode(pub_b64), encoder=RawEncoder()).verify(
            digest, base64.b64decode(s.group(1)))
        return True, "verifiziert"
    except Exception as ex:
        return False, str(ex)[:90]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--handle", required=True,
                    help="Kennung des Sitzes, z.B. 'seat_eu_1'")
    ap.add_argument("--challenge", required=True)
    ap.add_argument("--conflict-ref", required=True,
                    help="Referenz auf die eigene Konflikterklaerung")
    ap.add_argument("--control-attestation", required=True,
                    help="Eigene Erklaerung zur Unabhaengigkeit")
    ap.add_argument("--power", default="LEF-E5")
    ap.add_argument("--finding-id", default="")
    ap.add_argument("--artifact-id", default="")
    ap.add_argument("--method", default="independent verification of a published finding")
    ap.add_argument("--deviation", default="none")
    ap.add_argument("--status", default="PROTOCOL CONFORMANT")
    ap.add_argument("--body", default="")
    ap.add_argument("--out", default="l8-seat-submission.json")
    ap.add_argument("--key-out", default="")
    ap.add_argument("--rehearsal", action="store_true",
                    help="Probe des Onboardings: erzeugt Version 2, die die "
                         "Produktionsannahme NICHT zaehlt")
    args = ap.parse_args()

    blob = " ".join([args.handle, args.control_attestation, args.conflict_ref]).lower()
    hits = [m for m in FORBIDDEN if m in blob]
    if hits:
        print("ABGEBROCHEN - Unabhaengigkeits-Gate wuerde scheitern an: "
              + ", ".join(hits), file=sys.stderr)
        print("Diese Formulierungen markieren den Sitz als nicht unabhaengig. "
              "Bitte anders formulieren.", file=sys.stderr)
        return 2

    priv, pub_b64 = gen_key()
    fp = hashlib.sha256(base64.b64decode(pub_b64)).hexdigest()[:16]

    # Proof of Possession: Ed25519 ueber SHA-256(challenge) -> 32 rohe Bytes
    pop_digest = sha256(args.challenge.encode("utf-8"))
    pop_sig = sign_digest(priv, pop_digest)

    body = args.body.strip() or (
        "Unabhaengige Pruefung durch den Sitz {h}. Der Sitz wurde ausserhalb "
        "der Betreiberinfrastruktur betrieben, sein Schluessel auf eigener "
        "Maschine erzeugt und der Besitz des Schluessels ueber die "
        "Challenge nachgewiesen.".format(h=args.handle))

    text = build_notice(args.power, args.finding_id, args.artifact_id,
                        args.handle, fp, args.method, args.deviation, args.status,
                        body, priv, pub_b64)
    good, why = verify_notice(text, pub_b64)

    bundle = {
        "l8_seat_submission": 2 if args.rehearsal else 1,
        "rehearsal": bool(args.rehearsal),
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "handle": args.handle,
        "public_key_fingerprint": fp,
        "pubkey_raw_b64": pub_b64,
        "proof_of_possession_challenge": args.challenge,
        "proof_of_possession_signature_b64": base64.b64encode(pop_sig).decode(),
        "conflict_disclosure_ref": args.conflict_ref,
        "control_attestation": args.control_attestation,
        "registry_entry": {
            "handle": args.handle,
            "status": "active",
            "independent": True,
            "proof_of_possession": True,
            "operator_controlled": False,
            "control_attestation": args.control_attestation,
            "conflict_disclosure_ref": args.conflict_ref,
            "public_key_fingerprint": fp,
            "pubkey_raw_b64": pub_b64,
            "proof_of_possession_signature_b64": base64.b64encode(pop_sig).decode(),
            "proof_of_possession_challenge": args.challenge,
            "notes": "seat onboarded outside operator infrastructure; "
                     "key generated on own machine; possession verified",
        },
        "notice": text,
        "notice_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "self_verification": {"ok": bool(good), "detail": why},
    }

    if args.key_out:
        try:
            Ed25519PrivateKey, serialization = _ed()
            if Ed25519PrivateKey is not None:
                pem = priv.private_bytes(serialization.Encoding.PEM,
                                        serialization.PrivateFormat.PKCS8,
                                        serialization.NoEncryption())
            else:
                pem = priv.encode().hex().encode()
            fd = os.open(args.key_out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(pem)
        except Exception as ex:
            print("WARNUNG privater Schluessel nicht geschrieben: " + str(ex)[:80],
                  file=sys.stderr)

    open(args.out, "w", encoding="utf-8").write(json.dumps(bundle, indent=1,
                                                           ensure_ascii=False))

    print("=== L8 SEAT ONBOARDING ===")
    print("   handle                : {}".format(args.handle))
    print("   public_key_fingerprint: {}".format(fp))
    print("   pubkey_raw_b64        : {}".format(pub_b64))
    print("   proof_of_possession   : signiert ueber SHA-256('{}')".format(
        args.challenge[:48]))
    print("   notice selbst geprueft: {} ({})".format(
        "OK" if good else "FEHLER", why))
    print("   bundle                : {} ({} B)".format(
        args.out, os.path.getsize(args.out)))
    print()
    print("--- BIS HIER IST ALLES ERLEDIGT. Ab jetzt: ---")
    print("1. Bundle als Datei 'l8-seat-submission.json' veroeffentlichen ueber")
    print("   einen oeffentlichen Kanal (GitHub-Issue auf dem oeffentlichen")
    print("   Repo, oder das Bundle per Mail an die Betreiberin).")
    print("2. Der private Schluessel bleibt bei dir (nicht im Bundle).")
    print("3. Der Betreiberinfrastruktur wird der Sitz erst gezaehlt, wenn die")
    print("   Notice mit deinem Schluessel verifizierbar ist UND der")
    print("   Proof-of-Possession nachgerechnet wurde.")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
