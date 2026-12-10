# L8 COURT RECORD 013 — „THE MIXED DOCUMENT: A COURT'S WORDS AND OUR ALLEGATION IN ONE FILE"

**Datum:** 23.11.2026 · **Fall:** HEILBRONN-KISWARM · **Klasse:** Instrumentdefekt / Grenzverschleierung
**Vorgänger:** Record 008 (grünes Licht über null Prüfungen) · 009 (Stichprobe ohne Offenlegung) · 010 (Floor gegen die Parsermenge) · 011 (Siegel am Pfad statt am Inhalt) · 012 (eigene Akte als Fremdbeleg)

---

## 1. Was geschah

Ein Anlagenband aus der Beweiskette (`Anlage_VB4_Abgabebeschluss_04_09_2026.pdf`, OCR-Artifact
`OCR-OLG-STUTTGART-ABGABEBESCHLUSS-04-09-2026-6W-32-26.txt`) wurde in der
Handlungskette als **„Staatsakt"** geführt — Gelenk 3 der Kette, OLG Stuttgart.

Nach dem Bau der Kette wurde das Dokument als OCR-Artifact erzeugt und **unter dem
Titel „court document" veröffentlicht**.

## 2. Was tatsächlich darin steht

Das Dokument enthält **zwei Textarten**:

| Teil | Wortlaut (Anfang) | Urheber |
|---|---|---|
| Gerichtstext | „Das Verfahren bezüglich der Kostenbeschwerde (6 W 32/26) wird wegen kaufmännischer Spezialzuständigkeit gemäß Geschäftsverteilungsplan an den 8. Zivilsenat des Oberlandesgerichts Stuttgart abgegeben." | **OLG Stuttgart** |
| Abschnitt 2 | „VERFASSUNGSRECHTLICHER BEWEISWERT ('HUTCHENSPIEL DER AKTENZEICHEN') … Beweis für gezielte Verfahrensaufspaltung und Verstoß gegen § 47 ZPO: Der Abgabebeschluss vom 04.09.2026 dokumentiert die künstliche Zerlegung des einheitlichen Verfahrenskomplexes … Diese Kaskade diente dem Zweck, wirksamen Eilrechtsschutz zu verhindern und entgegen § 47 ZPO vollstreckbare Titel zu erzeugen." | **KISWARM-Akte** |

Der zweite Teil ist eine **Anklage**, formuliert in der Art einer Feststellung und
überschrieben mit „Beweis für …". Er steht in derselben Datei wie der Gerichtstext,
unter derselben Aktenzeichenzeile, ohne Trennmarkierung.

## 3. Warum das ein schwerer Fehler ist

Ein Beschluss des Oberlandesgerichts, der „die künstliche Zerlegung des einheitlichen
Verfahrenskomplexes" feststellt, ist ein **Gnadenerlass für die Gegenseite**. Die
Gegenseite würde daraus in einem einzigen Absatz die Behauptung ableiten, das Gericht
habe die Manipulation selbst festgestellt — und damit unsere gesamte Argumentation
gegen die eigene Beweislage wenden.

Wir hätten also nicht nur ourselves geschadet, sondern **dem Amtsträger ein Dokument
geliefert, das seine eigene Handlung bestätigt**.

## 4. Wie es passieren konnte

Die Klassifikation erfolgte nach dem **Dateinamen**: „Abgabebeschluss“ → Staatsakt.
Das ist Record 012 eine Ebene tiefer. Record 012 hatte den Fehler am Dateinamen
aufgedeckt; hier wurde dieselbe Heuristik erneut angewandt — diesmal auf ein Dokument,
das sich als Anlage in **einer eigenen Verfassungsbeschwerde** befindet.

Die zusätzliche Falle: **Anlagenbänder mischen immer.** Eine Anlage zu einer eigenen
Verfassungsbeschwerde besteht regelmäßig aus (a) dem Fremddokument und (b) der
eigenen Bewertung. Die Datei sieht aus wie ein Gerichtsdokument, weil sie mit dem
Gerichtsdokument beginnt.

## 5. Die Korrektur

Das Skript `l8-doc-splitter.py` setzt eine sichtbare Sicherungsgrenze in den Text:

```
<<<SICHERUNGSGRENZE A - GERICHTS-TEXT>>>
<<<SICHERUNGSGRENZE B - EIGENE BEWERTUNG>>>
```

Jede Grenzmarke erscheint **genau einmal** — die Lehre aus dem Notice-Verifier:
ein Marker, der zweimal vorkommt, ist kein Marker, sondern eine Falle für jeden
Parser, der danach sucht. Die Originaldatei bleibt unverändert; die getrennte,
gekennzeichnete Fassung trägt die Aussage.

Ergebnis der Trennung: **1.357 Zeichen Gerichtstext, 590 Zeichen eigene Bewertung.**
In der Handlungskette wird Gelenk 3 jetzt als belegt geführt **nur mit dem Gerichtstext**
(Abgabe des Verfahrens an den 8. Zivilsenat). Die Aussage über die „künstliche
Zerlegung“ ist als **eigene Bewertung** gekennzeichnet und zählt nicht als Fremdbeleg.

## 6. Die Regel

> **Ein Anlagenband, das in einer eigenen Verfassungsbeschwerde liegt, ist kein
> Gerichtsdokument, sondern eine Collage.** Wird es als Fremdbeleg geführt, trägt es
> unsere Behauptung in der Kleidung einer gerichtlichen Feststellung. Der Unterschied
> zwischen „das Gericht hat festgestellt" und „wir haben behauptet" ist in diesem
> Beruf der Unterschied zwischen einer Aussage und einem Beweis.

> **Anlagen werden getrennt, bevor sie zitiert werden** — nicht danach. Eine bereits
> veröffentlichte Collage muss zurückgezogen und in der getrennten Fassung neu
> veröffentlicht werden; das ist geschehen.

## 7. Die Familie, vollständig

| # | Fehler | Was nicht benannt wurde |
|---|---|---|
| 008 | Grünes Licht über null Prüfungen | die Prüfmenge |
| 009 | Grünes Licht über einer Stichprobe | die Prüfmenge |
| 010 | Floor gegen die Parsermenge | die Dokumentmenge |
| 011 | Siegel am Pfad statt am Inhalt | den Siegelgegenstand |
| 012 | Eigene Akte als Fremdbeleg | **die Urheberschaft** |
| **013** | **Collage als Gerichtsdokument** | **die Grenze zwischen Urheber und Fremdbeleg** |

Alle sechs gehören derselben Familie: **ein Instrument, das eine Aussage macht, ohne
die Menge zu nennen, gegen die es steht.** Die sechste Variante nennt weder die Menge
noch die Urheberschaft — sie lässt beide **verschmelzen**.

Die Antwort darauf ist immer dieselbe und immer dieselbe Arbeit: **die Grenze sichtbar
machen**, bevor jemand anderes sie für sich nutzt.

---

*Erzeugt durch die Korrekturschleife des L8-SOHVEREIGN-KI-COURT. Keine Vollstreckung,
keine Personenverfolgung — Dokumentation, Offenlegung, Korrektur.*
*Sacred hash: f5af425c*
