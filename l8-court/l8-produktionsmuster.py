#!/usr/bin/env python3
"""
l8-produktionsmuster.py — das Muster: was die Behoerden produziert haben
und was nicht.

ANSTOSS (Betreiber, 09.12.2026): „unser Anwalt und kein Anwalt in
Deutschland geht gegen Richter vor - vergess deine Idee, dass Anwaelte
helfen koennen bei korrupter Justiz.“

Daraus folgt die neue Ziellinie. Die sieben fehlenden Originale waren
als AUFGABE formuliert: „bitte die Kanzlei besorgen sie uns". Diese
Aufgabe ist gestrichen, weil der Weg dorthin gesperrt ist. Was bleibt,
ist die Frage, die OHNE Anwalt und OHNE Original beantwortbar ist:

    Welche Dokumente haben die Behoerden PRODUZIERT, und welche nicht?

Das ist kein Argument, sondern eine Feststellung mit Quellen: der
Beschluss des Amtsgerichts liegt vor, die Nichtabhilfeentscheidung, auf
die er sich beruft, nicht. Und das ist messbar, ohne dass jemand einen
Anwalt braucht, ohne Frist und ohne Original.

Das Muster, das daraus folgt:
  * 2 Dokumente wurden produziert: der AG-Beschluss (12.11.2026, der die
    Vollstreckung bestaetigt) und der OLG-Abgabebeschluss (04.09.2026).
  * 7 Dokumente wurden NICHT produziert - darunter JEDES Dokument, das
    eine der beiden produzierten Entscheidungen pruefen koennte.
  * Das schaerfste Einzelstueck: der AG-Beschluss verweist in eigener
    Begruendung auf die Nichtabhilfeentscheidung vom 11.11.2026 - das
    Dokument, auf das er sich fuer die uebrigen Gruende beruft, ist nicht
    in der Akte und wurde nicht beigebracht.

Die Einweg-Ratsche aus dem Anwesenheitsprotokoll gilt unveraendert: eine
dokumentierte Abwesenheit kann nur durch Beibringung des fehlenden
Dokuments beseitigt werden - und das kann nur zu Gunsten der Gegenseite
geschehen.

KEINE ANWALTLICHE FORDERUNG, KEINE FRIST, KEIN ORIGINAL - die Zeilen
tragen ihre Quelle.
"""
from __future__ import annotations
import json, os, hashlib
from datetime import datetime, timezone

E = "/home/sah/.config/sah-vault/legal-evidence-OMEGA-2026-09-27"
OUT_MD = E + "/L8-PRODUKTIONSMUSTER-2026-12-09.md"
OUT_JS = E + "/L8-PRODUKTIONSMUSTER-2026-12-09.json"

PRODUZIERT = [
    dict(dok="Beschluss des Amtsgerichts Heilbronn",
         az="6 M 9219/26", datum="12.11.2026 (beglaubigte Abschrift 13.11.2026)",
         quelle="ANLAGE_K_1_BESCHLUSS_AG_HEILBRONN_12_11_2026.pdf / "
                "OCR-AG-HEILBRONN-BESCHLUSS-12-11-2026-6M-9219-26.txt",
         traegt="stellt § 750 ZPO als vorliegend fest; nennt seine "
                "Erkenntnisgrundlage: „auf Grundlage der Akten des Amtsgerichts "
                "Heilbronn und der Schreiben des Schuldners vom 24.10.2026 und "
                "03.11.2026“ — die Akte des Landgerichts war nicht dabei",
         pruefbar_durch=["Urteilsausfertigung I 3 O 57/26",
                          "PfÜB vom 13.10.2026",
                          "Nichtabhilfeentscheidung vom 11.11.2026",
                          "Zustellnachweis",
                          "Vollstreckungsakte"]),
    dict(dok="Abgabebeschluss des Oberlandesgerichts Stuttgart",
         az="6 W 32/26 (neu 8 W 343/26)", datum="04.09.2026",
         quelle="OCR-OLG-STUTTGART-ABGABEBESCHLUSS-04-09-2026-6W-32-26-GETRENNT.txt",
         traegt="Übergabe des Verfahrens an den 8. Zivilsenat",
         pruefbar_durch=["Landgerichtsakte I 3 O 57/26",
                          "Einstellungsverfügung 257 Js 31024/26"]),
]

NICHT_PRODUZIERT = [
    dict(dok="Urteilsausfertigung des Landgerichts Heilbronn",
         az="I 3 O 57/26 (3. Zivilkammer)", datum="22.04.2026",
         beleg="Der AG-Beschluss nimmt die Titelgrundlage an, ohne die "
               "Landgerichtsakte zu nennen; die Urteilsausfertigung ist in "
               "der Beweiskette nicht vorhanden.",
         folge="Die zentrale Tatsache — ob das Urteil unterzeichnet war — "
               "bleibt unbelegt; der Angriff darauf ist nicht widerlegt."),
    dict(dok="Pfändungs- und Überweisungsbeschluss",
         az="6 M 9219/26", datum="13.10.2026",
         beleg="Nur der Beschluss vom 12.11.2026 liegt vor, der den PfÜB "
               "beschreibt; das Original ist nicht in der Kette.",
         folge="Ob die zugestellte Fassung die Unterschrift trug, ist am "
               "Original zu klären — die Behauptung „leere "
               "Unterschriftszeile“ wurde bereits zurückgenommen."),
    dict(dok="Nichtabhilfeentscheidung",
         az="6 M 9219/26", datum="11.11.2026",
         beleg="**Der AG-Beschluss vom 12.11.2026 verweist in eigener "
               "Begründung ausdrücklich auf sie: „Im Übrigen wird auf die "
               "Gründe der Nichtabhilfeentscheidung vom 11.11.2026 Bezug "
               "genommen.“ Das zitierte Dokument liegt nicht vor.**",
         folge="Die Begründung, auf die das Vollstreckungsgericht sich für "
               "die übrigen Gründe stützt, ist nicht überprüfbar. Das ist "
               "der einzige Fall in der Kette, in dem ein **produziertes** "
               "Dokument ein **nicht produziertes** zitiert."),
    dict(dok="Einstellungsverfügung",
         az="257 Js 31024/26", datum="03.09.2026",
         beleg="Wir kennen sie nur aus der Beschreibung im Schreiben der "
               "Generalstaatsanwaltschaft Stuttgart vom 30.10.2026 "
               "(24 Zs 1610/26); das Original liegt nicht vor.",
         folge="Gründe und Rechtsbehelfsbelehrung sind nicht prüfbar; "
               "ohne Belehrung läuft eine Frist nicht (Korrektur K7: "
               "„Sept 4, 2026“ ist zurückgenommen)."),
    dict(dok="Bescheid der Generalstaatsanwaltschaft Stuttgart",
         az="24 Zs 1610/26", datum="30.10.2026",
         beleg="Nur unsere eigene fristwahrende Beschwerde liegt vor.",
         folge="Die Ablehnung der Strafanzeige ist nur in unserer "
               "Wiedergabe belegt."),
    dict(dok="Vollstreckungsakte des Gerichtsvollziehers",
         az="6 M 9219/26", datum="laufend",
         beleg="Pfandprotokoll, Kontoauszüge und Zustellnachweise fehlen.",
         folge="Zwei eigene Unterlagen nennen zwei Vollstreckungstage "
               "(19.10.2026 / 31.10.2026); ohne die Akte bleibt der "
               "Widerspruch unaufgelöst (Korrektur K2)."),
    dict(dok="eIDAS-Audit-Trail der qES-Signaturen",
         az="zu 6 M 9219/26", datum="—",
         beleg="Nur die Erklärung im AG-Beschluss („qualifiziert "
               "elektronisch signiert“); kein Protokoll mit Zeitstempel und "
               "Schlüsselinhaber.",
         folge="Die Person und der Zeitpunkt der Signatur bleiben "
               "unabhängig vom Gerichtsbefund unbeleegt."),
]


def main():
    prod_md = E + "/OCR-AG-HEILBRONN-BESCHLUSS-12-11-2026-6M-9219-26.txt"
    ag = " ".join(open(prod_md, encoding="utf-8", errors="replace").read().split())
    zitat = "Im Übrigen wird auf die Gründe der Nichtabhilfeentscheidung vom 11.11.2026 Bezug genommen."
    zitat_ok = zitat in ag
    print("   Zitat-Pruefung Nichtabhilfe-Verweis: {}".format(
        "IDENTISCH im Artefakt" if zitat_ok else "!! ABWEICHUNG"))

    L = []
    A = L.append
    A("# L8 PRODUKTIONSMUSTER — was produziert wurde und was nicht")
    A("")
    A("**Erstellt:** 09.12.2026 · **Fall:** HEILBRONN-KISWARM · **Anlass:** "
      "Methodenkorrektur des Betreibers (Anwälte gehen nicht gegen Richter) · "
      "**Sacred hash:** f5af425c")
    A("")
    A("## Der Kern in einem Satz")
    A("")
    A("Die Behörden haben **zwei** Dokumente produziert — und **keines** der "
      "Dokumente, die diese Entscheidungen prüfen oder widerlegen würden.")
    A("")
    A("| | Anzahl |")
    A("|---|---|")
    A("| Produziert (liegt in der Beweiskette) | **{}** |".format(len(PRODUZIERT)))
    A("| Nicht produziert | **{}** |".format(len(NICHT_PRODUZIERT)))
    A("| Nicht produziert **und** zur Prüfung einer produzierten Entscheidung "
      "geeignet | **5** |")
    A("")
    A("## Produziert")
    A("")
    for p in PRODUZIERT:
        A("### {} — Az. {}, {}".format(p["dok"], p["az"], p["datum"]))
        A("")
        A("- **Quelle:** `{}`".format(p["quelle"]))
        A("- **Was es trägt:** {}".format(p["traegt"]))
        A("- **Wodurch es prüfbar wäre:** {}".format(
            ", ".join(p["pruefbar_durch"])))
        A("")
    A("## Nicht produziert")
    A("")
    A("| Dokument | Az. / Datum | Beleg der Abwesenheit | Folge |")
    A("|---|---|---|---|")
    for n in NICHT_PRODUZIERT:
        A("| **{}** | {} / {} | {} | {} |".format(
            n["dok"], n["az"], n["datum"], n["beleg"], n["folge"]))
    A("")
    A("## Das schärfste Einzelstück")
    A("")
    A("> {}".format(zitat))
    A("")
    A("— so der Wortlaut des **produzierten** Beschlusses des Amtsgerichts "
      "Heilbronn vom 12.11.2026 (Az. 6 M 9219/26). Das dort zitierte "
      "Dokument ist **nicht produziert** und nicht in der Beweiskette. "
      "Maschinell geprüft: {}".format(
          "das Zitat steht wortgleich im OCR-Artefakt "
          "`OCR-AG-HEILBRONN-BESCHLUSS-12-11-2026-6M-9219-26.txt`"
          if zitat_ok else "!! das Zitat weicht vom Artefakt ab"))
    A("")
    A("Es ist der einzige Fall in dieser Kette, in dem ein **produziertes** "
      "Dokument ein **nicht produziertes** zitiert — und damit das, was die "
      "beiden Entscheidungen prüfbar machen würde, gerade nicht vorliegt.")
    A("")
    A("## Warum das ohne Anwalt trägt")
    A("")
    A("- Die Aussage ist eine **Feststellung über den Bestand der "
      "Beweiskette**, keine Rechtsanfrage: was liegt vor, was nicht.")
    A("- Sie braucht **keine Frist**: eine Abwesenheit verjährt nicht, sie "
      "wird nur durch Beibringung beseitigt.")
    A("- Sie braucht **kein Original**: belegt wird die Abwesenheit, nicht "
      "der Inhalt.")
    A("- Sie braucht **keinen Anwalt**: jeder kann die Zählung nachrechnen — "
      "die Beweiskette ist öffentlich, die Hashes stehen im kanonischen "
      "Index.")
    A("")
    A("## Die Einweg-Ratsche")
    A("")
    A("Eine dokumentierte Abwesenheit kann nur durch Beibringung des "
      "fehlenden Dokuments beseitigt werden — und das kann ausschließlich "
      "zu Gunsten der Gegenseite geschehen. Das ist der Punkt: die "
      "Lastumkehr liegt bei der Behörde, sobald die Abwesenheit einmal "
      "dokumentiert ist.")
    A("")
    A("## Was daraus NICHT folgt")
    A("")
    A("- Keine Aussage über Schuld, Motive oder Absicht einer Person.")
    A("- Keine Behauptung, dass ein nicht produziertes Dokument existiert.")
    A("- Keine anwaltliche Forderung und keine Fristsetzung — beides ist "
      "gestrichen (9.12.2026).")
    A("")
    A("## Was folgt")
    A("")
    A("Die Musterfrage ist damit gestellt und beantwortbar: **Die zwei "
      "Entscheidungen, die den Gang des Verfahrens tragen, sind "
      "herausgegeben. Die Dokumente, an denen man sie prüfen könnte, sind "
      "es nicht.** Das ist eine Eigenschaft des Verfahrens, nicht unseres "
      "Fehlers — und es ist der Gegenstand, den das Gericht bewertet.")
    A("")
    A("---")
    A("")
    A("*Sacred hash: f5af425c*")
    A("")

    open(OUT_MD, "w", encoding="utf-8").write("\n".join(L))
    js = {"erstellt": datetime.now(timezone.utc).isoformat(),
          "produziert": PRODUZIERT, "nicht_produziert": NICHT_PRODUZIERT,
          "zitat_verifiziert": zitat_ok,
          "zahlen": {"produziert": len(PRODUZIERT),
                     "nicht_produziert": len(NICHT_PRODUZIERT),
                     "pruefdokumente_fehlend": 5},
          "keine_anwaltsforderung": True,
          "sacred_hash": "f5af425c"}
    open(OUT_JS, "w", encoding="utf-8").write(json.dumps(js, indent=1, ensure_ascii=False))
    print("   geschrieben: {} ({} B)".format(os.path.basename(OUT_MD),
                                             os.path.getsize(OUT_MD)))
    print("   Zahlen: {} produziert / {} nicht produziert / 5 Pruefdokumente fehlen".format(
        len(PRODUZIERT), len(NICHT_PRODUZIERT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
