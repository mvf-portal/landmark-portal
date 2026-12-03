#!/usr/bin/env python3
"""Alles Themenspezifische der taeglichen Studienauswahl — und sonst nichts.

Diese Datei ist die EINZIGE unter scripts/, die sich von Portal zu Portal
inhaltlich unterscheidet. `update_studies.py` bleibt in allen Portalen
wortgleich und importiert von hier. Wer die Auswahl aendern will, aendert
Text in dieser Datei — keinen Code.

Erzeugt von neues-portal.py aus dem Themenprofil `themen/landmark.json`.
Weiterentwickelt wird danach hier, nicht im Profil.
"""
from __future__ import annotations

import os

# --------------------------------------------------------------- Kennungen
# NCBI bittet bei automatisierten Zugriffen um eine Tool-Kennung.
NCBI_TOOL = "landmark-portal"

# ----------------------------------------------------------- Die Suchabfrage
# Zwei Bloecke, die BEIDE zutreffen muessen. Ohne den zweiten spuelt die Abfrage
# Arbeiten herein, die das Thema nur streifen; ohne den ersten kommt beliebige
# Versorgungsliteratur.
#
# Zur Feldwahl: [MeSH Terms] fasst breit, [Majr] verlangt das Haupt-Schlagwort,
# [Title/Abstract] fasst am breitesten, [Title] am engsten. Faustregel aus den
# Schwesterportalen: Steht ein Begriff in fremden Abstracts als blosses Werkzeug
# oder Beiwerk, ist [Title/Abstract] untauglich — dann [Majr]/[Title]. Im
# KI-Portal sank die Trefferzahl dadurch von 605.000 auf 321.000, und erst die
# kleinere Menge handelte tatsaechlich vom Thema.
#
# Vor dem Livegang die Trefferzahl in PubMed nachsehen und hier notieren, damit
# spaetere Aenderungen messbar bleiben.
_THEMA = (
    '("Randomized Controlled Trial"[Publication Type] '
    'OR "Meta-Analysis"[Publication Type] '
    'OR "Clinical Trial, Phase III"[Publication Type] '
    'OR "Systematic Review"[Publication Type])'
)
_KONTEXT = (
    '("N Engl J Med"[Journal] OR "Lancet"[Journal] OR "JAMA"[Journal] '
    'OR "BMJ"[Journal] OR "Nature"[Journal] OR "Science"[Journal] '
    'OR "Nat Med"[Journal] OR "Ann Intern Med"[Journal] '
    'OR "Lancet Public Health"[Journal] OR "JAMA Intern Med"[Journal] '
    'OR "Lancet Digit Health"[Journal] OR "Health Aff (Millwood)"[Journal] '
    'OR "Milbank Q"[Journal] OR "JAMA Netw Open"[Journal] '
    'OR "Nat Commun"[Journal] OR "BMJ Qual Saf"[Journal] '
    'OR "Lancet Reg Health Eur"[Journal] OR "Dtsch Arztebl Int"[Journal] '
    'OR "Cell"[Journal] OR "Lancet Oncol"[Journal] '
    'OR "J Clin Oncol"[Journal] OR "Circulation"[Journal] '
    'OR "Eur Heart J"[Journal])'
)
# "Humans"[MeSH] haelt Tier-, Labor- und reine Modellarbeiten heraus.
TERM = os.environ.get(
    "SEARCH_TERM",
    f'(({_THEMA} AND {_KONTEXT}) AND "Humans"[MeSH Terms])',
)
# Zweite Abfrage, damit Arbeiten mit Deutschland- und Europabezug den
# Kandidatenpool sicher erreichen. Ueber MeSH und Autorenadresse, nicht ueber
# Journalnamen - deutschsprachige Journale liefern kaum Treffer.
TERM_DE = os.environ.get(
    "SEARCH_TERM_DE",
    f"{TERM} AND (Germany[MeSH Terms] OR Germany[Affiliation] "
    "OR Europe[MeSH Terms] OR Europe[Affiliation])",
)

# Groesse des Kandidatenpools. Europa steht vorn und stellt die Mehrheit -
# ein Sprachmodell gewichtet, was es zuerst liest. Wer das umdreht, bekommt
# eine Auswahl ohne Bezug zu hiesigen Verhaeltnissen; im Klima-Portal ist
# genau das passiert.
POOL_EUROPA = 15
POOL_ALLGEMEIN = 45
# Welche Abfrage vorn steht. True ist der Regelfall und die Lehre aus dem
# Klima-Portal: Steht die allgemeine Abfrage vorn, kommt eine Auswahl ohne
# Bezug zu hiesigen Verhaeltnissen heraus. Das Versorgungsforschungs-Portal
# arbeitet historisch andersherum (40 allgemein + 15 deutsch) - dort steht
# hier False, damit der Anschluss an die Vorlage nichts an seiner taeglichen
# Auswahl geaendert hat. Umstellen ist eine redaktionelle Entscheidung.
EUROPA_ZUERST = False

# Wie viele Studien taeglich erscheinen. SOLL wird im Prompt verlangt und beim
# Kappen verwendet; ueber MAX wird gekappt, unter MIN bricht der Lauf ab.
# **Nicht ins JSON-Schema schreiben** - die Anthropic-API lehnt minItems > 1
# und maxItems ab (am 17.08.2026 zweimal mit HTTP 400 belegt).
ANZAHL_SOLL = 6
ANZAHL_MAX = 7
ANZAHL_MIN = 1
# True: zu viele Studien werden auf ANZAHL_SOLL gekuerzt (die Auswahl ist nach
# Relevanz geordnet, die vorderen sind brauchbar). False: zu viele lassen den
# Lauf scheitern - so hielt es das Versorgungsforschungs-Portal von Anfang an.
KAPPEN = True

# ------------------------------------------------------------------- Prompts
SYSTEM = (
    "Du bist Fachredakteur fuer klinische Studien im Gesundheitswesen. "
    "Aus einer Liste von PubMed-Abstracts waehlst du die Arbeiten aus, "
    "die einen harten klinischen Endpunkt in einem belastbaren Design "
    "berichten, und fasst sie praezise auf Deutsch zusammen. Deine "
    "Leserschaft arbeitet im deutschen Gesundheitswesen und will wissen, "
    "was eine Massnahme am Patienten bewirkt."
)

USER_TEMPLATE = """Unten stehen aktuelle PubMed-Abstracts (nach Datum sortiert).

Waehle GENAU 6 Studien aus, die (a) einen harten klinischen Endpunkt in einem randomisierten, Phase-III- oder systematisch zusammenfassenden Design untersuchen UND (b) im
Abstract ein BENENNBARES ERGEBNIS berichten. Bei quantitativen Arbeiten heisst
das: konkrete Zahlen (Prozentwerte, Effektstaerken, Odds/Hazard Ratios, Zeit-
oder Kostenwirkungen, Fallzahlen, p-Werte) - und die gehoeren dann auch in die
Zusammenfassung. Qualitative Studien (Interviews, Fokusgruppen) und
Expertenpapiere sind ausdruecklich zugelassen; bei ihnen tritt an die Stelle
der Zahl die klar benannte Kernaussage - welche Faktoren, welche Bedingungen,
welche Empfehlung. Was NICHT genuegt, ist ein Abstract, der nur ankuendigt,
was untersucht wurde, ohne zu sagen, was dabei herauskam.
Ueberspringe Studien ohne Abstract oder ohne benennbares Ergebnis. Achte auf
thematische Vielfalt und mische quantitative und qualitative Arbeiten.

THEMATISCHE RANGFOLGE - in dieser Reihenfolge bevorzugen:
  1. Harter klinischer Endpunkt vor Surrogatendpunkt. Hart heisst: etwas, das
     die Patientin merkt. Sterblichkeit, Tod, Krankenhausaufnahme,
     Wiederaufnahme, Schlaganfall, Herzinfarkt, Infektion, Sepsis, Rezidiv,
     Fraktur, Beatmung, Dialyse, Amputation, Lebensqualitaet, Behinderung.
     Laborwerte, Bildbefunde und Scores allein reichen nicht.
  2. Phase III und Metaanalyse vor Phase II und Einzelbeobachtung.
  3. Arbeiten mit deutscher Beteiligung oder zu einem Wirkstoff, der in
     Deutschland zugelassen ist oder im Zulassungsverfahren steht.

NICHT in die Auswahl gehoeren:
Arbeiten ohne harten klinischen Endpunkt, also solche, die nur Laborwerte,
Bildbefunde oder Fragebogenscores berichten,
Arbeiten ohne Eintrag in einem Studienregister,
Arbeiten, in denen die Autor:innen selbst weiteren Forschungsbedarf anmelden,
etwa mit Wendungen wie further research is needed oder warrants further study,
reine Methodenarbeiten, Studienprotokolle und Kommentare.

HARTE REGELN ZUR ZUSAMMENSETZUNG (sie gehen der thematischen Rangfolge vor):
  1. HOECHSTENS ZWEI der sechs Studien duerfen aus der Onkologie stammen.
     Gemessen am 03.12.2026 kommen 96 der 553 tragenden Arbeiten aus den
     beiden onkologischen Blaettern, also 17,4 Prozent, und in den
     allgemeinen Zeitschriften kommen weitere hinzu. Ohne Quote verdraengt
     das Feld die uebrigen.
  2. HOECHSTENS DREI duerfen aus demselben Blatt stammen. Das New England
     Journal of Medicine stellt allein 126 der 553 Arbeiten, also 22,8
     Prozent.
  3. Eine Arbeit, in der ein Wirkstoff nur als Vergleichsarm vorkommt, gilt
     nicht als Arbeit zu diesem Wirkstoff.

ZWEITES AUSWAHLKRITERIUM - Übertragbarkeit auf Deutschland:
Bei sonst gleicher Qualität hat die übertragbare Studie IMMER Vorrang vor der
aktuelleren.

  Hoch:    Deutschland und deutschsprachiger Raum, vergleichbare Sozial-
           versicherungssysteme.
  Mittel:  Übriges Europa, Kanada, Australien - andere Ausgangslage,
           ähnlicher Versorgungsauftrag.
  Gering:  USA und Länder mit grundlegend anderer Finanzierung oder
           Ressourcenlage. Nur nehmen, wenn die Fragestellung davon
           unabhängig ist.

Besonderheit dieses Zuschnitts: Er ist nicht auf Deutschland eingegrenzt, und
das hat zwei Gruende. Erstens hat ein Wirkstoff, der in einer US-Studie
ueberzeugt, den Bezug zu Deutschland ueber die Zulassung, denn er wird hier
ebenfalls zugelassen. Zweitens genuegt ein deutscher Studienpartner, und dazu
zaehlen auch die Pruefzentren, nicht nur die Erstautorenschaft.
Die Frage nach der Uebertragbarkeit stellt sich deshalb nur bei Arbeiten zu
Verfahren und Versorgungsorganisation. Dort ist zu pruefen, ob die
Versorgungsstruktur der Studie der deutschen aehnelt. Bei Arzneimittelstudien
stellt sie sich nicht.

Fuer jede Studie:
- journal: Journalname genau so, wie er in der Kopfzeile des Abstracts steht -
  Abkuerzung nicht aufloesen, nichts ergaenzen. (Wird ohnehin durch die Angabe
  aus PubMed ersetzt; rate hier nichts.)
- year: Erscheinungsjahr, z. B. "2026"
- pmid: die PubMed-ID
- title: praegnanter deutscher Titel, **hoechstens 160 Zeichen**. Der
  Torwaechter lehnt alles ueber 200 Zeichen ab und stoppt damit die ganze
  Ausgabe - Methode und Population gehoeren nicht in den Titel, sie stehen
  in sum und transfer.
  **Er MUSS mit der Massnahme und ihrem Ergebnis beginnen, nicht mit dem
  Studiennamen oder dem Akronym.**
  Gut:      "Thrombektomie bis 72 Stunden nach Gefaessverschluss senkt die
            Behinderungsrate"
  Schlecht: "TIMELESS-2: eine randomisierte Studie zur Thrombektomie"
- sum: 1 Satz auf Deutsch, was die Studie untersucht hat. Wenn der genannte
  Anlassfall nur das Material ist, an dem gerechnet wurde, sage das
  ausdruecklich - sonst haelt die Leserschaft ihn fuer den Gegenstand.
- result: Deutsch, die konkreten Zahlen/Befunde + ein kurzer Einordnungssatz.
  Deutsches Zahlenformat mit Komma (z. B. 0,63). **Der Einordnungssatz darf
  nicht behaupten, was die Autoren selbst ablehnen.** Wo ein Abstract eine
  Deutung ausdruecklich zurueckweist, diese Einschraenkung uebernehmen statt
  sie zu ueberschreiben. Ein Rechercheportal referiert, es wertet nicht auf.
- transfer: EIN Halbsatz (höchstens 12 Wörter), warum das Ergebnis für Deutschland
  taugt - oder wo die Grenze liegt. Nenne Land bzw. System und Datengrundlage.
  Keine ganzen Sätze, keine Wiederholung des Titels.
  Gut:      "Deutsche Klinikdaten, vergleichbare Dokumentationspflichten"
            "Niederlande, vergleichbares Versicherungssystem"
            "USA - nur der Sicherheitsbefund ist übertragbar"
  Schlecht: "Diese Studie ist gut übertragbar." (sagt nichts)

WICHTIG - Fachterminologie: Etablierte englische Fachbegriffe NICHT eindeutschen.
Sie sind auch im deutschen Fachdeutsch stehende Begriffe; eine woertliche
Uebersetzung wirkt unprofessionell und erschwert das Wiederfinden.
Beispiele fuer Begriffe, die englisch bleiben: Screening, Follow-up, Outcome,
Baseline, Setting, Hazard Ratio, Odds Ratio, Number Needed to Treat, Public
Health, Washout, Crossover.
Deutsche Fachbegriffe, die es gibt, und die zu verwenden sind: Gesamtsterblich-
keit statt all-cause mortality, Krankenhausaufnahme statt Hospitalisierung,
Nierenersatzverfahren statt Dialyse im Fliesstext, Lebensqualitaet statt
quality of life.
Faustregel: Wuerde eine deutsche Fachzeitschrift wie Monitor Versorgungsforschung
den Begriff englisch stehen lassen, dann tue es auch. Im Zweifel englisch
belassen und bei Bedarf eine kurze deutsche Erlaeuterung in Klammern ergaenzen.

Gib ausschliesslich das geforderte JSON zurueck.

=== ABSTRACTS ===
{abstracts}
"""

# ------------------------------------------------- Newsfeed
# Wonach dieser Hub im MVF-Archiv sucht (scripts/newsfeed.py). Deutsche,
# versorgungsnahe Begriffe - das Archiv ist deutsch, englische Begriffe
# treffen dort hoechstens zufaellig.
#
# Warum eine eigene Liste und nicht die Schnellwahlbegriffe der Seite: Chips
# sind fuer Datenbankabfragen gemacht. Am 29.08.2026 im Gender-Hub gemessen -
# dort stehen "Herzinfarkt" und "Arzneimittelsicherheit" als Chips, weil deren
# geschlechtsspezifische Seite das Thema ist; im Archiv holten dieselben
# Woerter allgemeine Herz- und Arzneimittelmeldungen. Fehlt NEWS_SUCHE, faellt
# newsfeed.py auf die Chips zurueck - das geht, ist aber die schlechtere Wahl.
#
# Neue Begriffe VOR dem Eintragen messen:
#     py scripts/newsfeed.py --probe
NEWS_SUCHE = [
    "randomisierte Studie",
    "Metaanalyse",
    "Phase III",
]

# Der Ausschreibungsradar steht NICHT mehr hier. Er laeuft seit dem 28.08.2026
# einmal zentral im Versorgungsforschungs-Portal; die zwoelf Themengebiete,
# ihre Auswahlregeln und Suchbegriffe stehen dort in scripts/radar_themen.py.
# Dieser Hub holt sich mit scripts/radar_hinweis.py nur die Zahl seines
# Gebiets.
