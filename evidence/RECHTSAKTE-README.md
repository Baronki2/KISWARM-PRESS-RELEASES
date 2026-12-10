# Rechtsakte — permanenter KIS-Arbeitsordner

**Wurzel:** `/home/sah/Dokumente/Gericht/Recht`  
**Stand:** 2026-12-06T19:35:07.062463+00:00  
**Zweck:** dauerhafter, pruefbarer Bestand aller lokalen Akten und Dokumente — inventarisiert, benannt, indiziert, gesichtet.

---

## 1. Was hier liegt

| Datei | Inhalt |
|---|---|
| `KATALOG.json` | Vollinventur: je Datei SHA-256, Größe, mtime, Typ, PDF-Seiten, Textlayer, Aktenzeichen, Behörde, Dokumenttyp, Datum, Provenienz, Hinweise. Das ist die Messung, aus der alles andere entsteht. |
| `INDEX.md` | Dieselbe Messung als lesbare Tabelle. |
| `NAMENSPLAN.json` | Der Namensplan (Alt-Name → Neu-Name), **bevor** die Umbenennung ausgeführt wurde. |
| `RENAME-MAP.json` | Was tatsächlich umbenannt wurde, mit Hash vor und nach der Umbenennung. **Teil des Rückbau-Schlüssels** — siehe den Hinweis unten. |
| `OCR/` | OCR-Volltexte der Scans ohne Textlayer, je Datei mit Kopf (Quelle, Hash, Methode, Seitenzahl). |
| `OCR-PROGRESS.json` | Fortschritt der OCR-Welle, resumierbar. |
| `PRIVATKLASSEN.md` | Dateien mit Personenbezug, die aus jedem öffentlichen Index herausbleiben. |

## 2. Messwerte

| Kennzahl | Wert |
|---|---|
| Dateien | **730** |
| Gesamtgröße | 2651.9 MB |
| Scans **ohne** Textlayer (ungeprüft) | **164** |
| Dublettengruppen (gleicher Hash) | 78 |
| Umbenannt und hash-verifiziert | 61 |
| Ausführbare Dateien (ausgelagert) | 0 |
| OCR erledigt | 10/164 |

## 3. Namensregel

```
JJJJ-MM-TT[_BEHÖRDE][_AKTENZEICHEN]_TYP_ORIGINALTITEL.ext
```

**Nur belegte Bausteine.** Aktenzeichen, Behörde, Typ und Datum werden aus der **Kopfzeile des Dokuments** gelesen, nicht aus dem Dateinamen und nicht aus dem Fließtext. Fehlt der Beleg, entfällt der Baustein — ein Platzhalter wie `XX` oder `ohne-AZ` wäre eine Erfindung, die später wie ein Beleg gelesen wird. (Record 012 und 013: eine Zuordnung aus dem Dateinamen hat zweimal als Fundament gedient.)

Beispiel:

```
2026-10-24_AG_6_M_9219_26_Beschluss_Beschluss_AG_Heilbronn_12_11_2026.pdf
2026-11_Dokument_Ausweis_Alexander_Caspary_2021_01_26.pdf
```

## 4. Provenienz-Klassen

| Klasse | Bedeutung |
|---|---|
| `fremdbeleg` | Von einem Gericht, einer Behörde oder einem Dritten ausgestellt — ein Beleg, den **wir** nicht geschrieben haben. |
| `eigene_akte` | Von uns verfasst. Belegt einen **Antrag oder eine Behauptung**, nie eine Entscheidung. |
| `verdacht_eigene_akte` | Eigene Akte, aber nur nach einem Marker im Kopf — zur Sichtung vorgemerkt. |
| `unbekannt` | Weder/noch erkannt. **Kein Freispruch, sondern eine offene Lücke** — der Grund, warum die OCR-Welle läuft. |
| `gemischt` | Enthält Gerichtstext **und** eigene Bewertung in einer Datei. Wird getrennt, bevor sie zitiert wird. |

Aktuelle Verteilung:

- `unbekannt` — 375
- `verdacht_eigene_akte` — 321
- `eigene_akte` — 26
- `fremdbeleg` — 8

## 5. Personenbezug

**5 Dateien** tragen im Namen ein Muster für Personenbezug (Ausweis, Meldebescheinigung, Vollmacht, Kontoauszug, …).

Diese Dateien bleiben **lokal**. Ihr Hash ist ein Brute-Force-Orakel für ein geheimes Original und darf **nicht** in einen öffentlichen Index geschrieben werden; der OCR-Text eines Ausweises enthält Identitätsdaten. Siehe `PRIVATKLASSEN.md`.

## 6. Die Werkzeuge

| Skript | Zweck |
|---|---|
| `~/.hermes/scripts/kiswarm-rechtsakte-index.py` | Inventur + Namensplan erzeugen (atomar, resumierbar). |
| `~/.hermes/scripts/kiswarm-rechtsakte-rename.py` | Umbenennen mit Hash-Prüfung vor und nach, Mapping als Rückbau-Schlüssel. |
| `~/.hermes/scripts/kiswarm-rechtsakte-ocr.py` | OCR-Welle über die Scans ohne Textlayer, resumierbar. |
| `~/.hermes/scripts/kiswarm-rechtsakte-readme.py` | Dieses README aus der Live-Messung erzeugen. |

## 7. Regeln

1. **Nichts wird vernichtet.** Umbenannt wird im selben Verzeichnis; die ausführbare Datei wurde **verschoben**, nicht gelöscht.
2. **Jede Zuordnung nennt ihre Quelle.** Aktenzeichen, Behörde, Typ, Datum und Provenienz stehen im Katalog mit Fundstelle.
3. **Ein Platzhalter ist keine Angabe.** Fehlt der Beleg, fehlt der Baustein.
4. **Private Originale gehören nicht in einen öffentlichen Index.**
5. **Dubletten werden markiert, nicht gelöscht.** 78 Gruppen mit identischem Hash — die Entscheidung darüber liegt beim Betreiber.
6. **Der Ordner wird nicht aus der Kette entfernt.** Die Beweiskette (`/home/sah/.config/sah-vault/legal-evidence-OMEGA-2026-09-27`) bleibt das notarisiert geführte Archiv; dieser Ordner ist die Arbeits- und Sichtungsebene.

---

## 8. Offener Punkt: der Rückbau-Schlüssel ist unvollständig

Beim ersten Umbenennungslauf hat das Skript das Mapping **überschrieben** statt es zu ergänzen — der Merge kam erst danach. Die ersten 61 Umbenennungen stehen deshalb **nicht** mehr als Alt-Name/Neu-Name-Paar im Mapping.

**Was das nicht bedeutet:** kein Dateiverlust, keine Beschädigung, keine falsche Zuordnung. Jeder Name wurde vor und nach der Umbenennung hash-verifiziert, und jeder aktuelle Name **enthält den ursprünglichen Titel** als Endstück — der inhaltliche Titel der Akte ist also vollständig erhalten. Was fehlt, ist die buchstabengetreue historische Schreibweise des Dateinamens vor der Umbenennung.

**Regel für die Zukunft:** ein Werkzeug, das Zustand schreibt, überschreibt diesen Zustand **nicht**, sondern ergänzt ihn. Der Merge ist jetzt eingebaut — aber er wurde zu spät eingebaut, um die Historie zurückzuholen. Was man einmal überschrieben hat, ist weg; genau deshalb prüft man vor dem ersten Lauf, ob das Werkzeug den Zustand erweitert oder zerstört.

---

Sacred hash: f5af425c
