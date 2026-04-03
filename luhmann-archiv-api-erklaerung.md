# Zugriff auf die JSON-API des Niklas-Luhmann-Archivs

Der sauberste Weg, Suchergebnisse aus dem Zettelkasten des Niklas-Luhmann-Archivs maschinell abzurufen, ist nicht die HTML-Suchseite, sondern direkt der JSON-Endpunkt `https://v0.api.niklas-luhmann-archiv.de/ZK/search` mit demselben `q`-Parameter.[web:1][page:1] Eine externe Anleitung beschreibt genau dieses Vorgehen: Man ersetzt in der Such-URL den Pfad der Weboberfläche `https://niklas-luhmann-archiv.de/bestand/zettelkasten/suche` durch `https://v0.api.niklas-luhmann-archiv.de/ZK/search`, während der inhaltliche Query-Parameter gleich bleibt.[page:1]

## Grundprinzip

Die Suchseite des Archivs dient in erster Linie als Oberfläche für Nutzerinnen und Nutzer, während der API-Endpunkt strukturierte JSON-Daten zurückliefert.[page:1] Das ist besonders hilfreich, wenn Suchergebnisse automatisiert gespeichert, weiterverarbeitet oder in eigene Forschungsworkflows integriert werden sollen.[page:1]

Der `q`-Parameter enthält eine JSON-Struktur mit Suchfeldern wie `page`, `rows`, `fulltext`, `fuzzy`, `FTSearchMode`, `zettelnummer`, `areas`, `ref` und `zks`.[page:1] Diese Struktur wird URL-kodiert an den Endpunkt übergeben.[page:1]

## Beispiel für einen einzelnen Abruf

Das folgende Python-Skript sendet eine Suchanfrage für den Begriff `temporal`, ruft die JSON-Antwort vom API-Endpunkt ab und speichert das Ergebnis lokal als Datei.[page:1]

```python
import json
from pathlib import Path
from urllib.parse import quote

import requests

query = {
    "page": 1,
    "rows": 10,
    "fulltext": "temporal",
    "fuzzy": False,
    "FTSearchMode": "and",
    "zettelnummer": "",
    "zettelnummerSearchMode": "starts-with",
    "areas": [],
    "ref": "",
    "zks": []
}

base_url = "https://v0.api.niklas-luhmann-archiv.de/ZK/search"
q = json.dumps(query, ensure_ascii=False, separators=(",", ":"))
url = f"{base_url}?q={quote(q, safe='')}"

response = requests.get(url, timeout=30)
response.raise_for_status()

data = response.json()

output_path = Path("luhmann_temporal_results.json")
output_path.write_text(
    json.dumps(data, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print(f"Gespeichert nach: {output_path.resolve()}")
print(f"Trefferzahl im Response: {len(data) if isinstance(data, list) else 'unbekannt'}")
```

## Mehrere Seiten abrufen

Wenn mehr Treffer vorliegen, als auf eine Seite passen, muss das Feld `page` schrittweise erhöht werden, weil die API paginiert arbeitet.[page:1] Die externe Beschreibung berichtet zudem, dass größere Abrufe in Blöcken praktikabel sind und verweist auf erfolgreiche Abrufe in mehreren Requests mit jeweils 10.000 Einträgen.[page:1]

Praktisch bedeutet das: Zuerst wird Seite 1 geladen, danach werden weitere Seiten abgefragt, bis keine Treffer mehr zurückkommen oder die letzte Seite erreicht ist.[page:1] Für stabile Abrufe ist eine moderate Seitengröße mit kurzen Pausen zwischen den Requests oft robuster als ein einziger sehr großer Abruf.[page:1]

## Beispiel für den vollständigen paginierten Abruf

Das folgende Skript lädt alle Treffer für `temporal` seitenweise und schreibt sie anschließend in eine gemeinsame JSON-Datei.[page:1]

```python
import json
import time
from pathlib import Path
from urllib.parse import quote

import requests

BASE_URL = "https://v0.api.niklas-luhmann-archiv.de/ZK/search"
OUTPUT_FILE = "luhmann_temporal_all_results.json"

ROWS_PER_PAGE = 500
SLEEP_SECONDS = 0.2

query_template = {
    "page": 1,
    "rows": ROWS_PER_PAGE,
    "fulltext": "temporal",
    "fuzzy": False,
    "FTSearchMode": "and",
    "zettelnummer": "",
    "zettelnummerSearchMode": "starts-with",
    "areas": [],
    "ref": "",
    "zks": []
}


def build_url(query_dict):
    q = json.dumps(query_dict, ensure_ascii=False, separators=(",", ":"))
    return f"{BASE_URL}?q={quote(q, safe='')}"


def fetch_page(session, page):
    query = query_template.copy()
    query["page"] = page
    url = build_url(query)

    response = session.get(url, timeout=60)
    response.raise_for_status()
    return response.json()


def main():
    all_results = []
    page = 1

    with requests.Session() as session:
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (compatible; LuhmannArchiveDownloader/1.0)"
        })

        while True:
            print(f"Lade Seite {page} ...")
            data = fetch_page(session, page)

            if not data:
                print("Keine weiteren Treffer gefunden.")
                break

            if isinstance(data, dict):
                page_results = data.get("results") or data.get("items") or []
            elif isinstance(data, list):
                page_results = data
            else:
                raise ValueError(f"Unerwartetes Antwortformat auf Seite {page}: {type(data)}")

            if not page_results:
                print("Leere Trefferliste erreicht.")
                break

            all_results.extend(page_results)
            print(f"  -> {len(page_results)} Treffer auf Seite {page}")

            if len(page_results) < ROWS_PER_PAGE:
                print("Letzte Seite erreicht.")
                break

            page += 1
            time.sleep(SLEEP_SECONDS)

    output = {
        "query": query_template,
        "total_downloaded": len(all_results),
        "results": all_results
    }

    Path(OUTPUT_FILE).write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"\nGespeichert: {Path(OUTPUT_FILE).resolve()}")
    print(f"Insgesamt heruntergeladen: {len(all_results)} Treffer")


if __name__ == "__main__":
    main()
```

## Hinweise zur Verwendung

Die Suchoberfläche unter `.../bestand/zettelkasten/suche?...` liefert nicht selbst die gewünschte strukturierte Datenausgabe, sondern bildet den Einstiegspunkt für die Recherche im Browser.[page:1] Der direkte Austausch des Pfads gegen den API-Endpunkt führt dagegen zu JSON-Suchergebnissen, sofern derselbe `q`-Parameter verwendet wird.[page:1]

Wenn statt eines Wrappers mit Metadaten nur das reine Trefferarray gespeichert werden soll, kann im zweiten Skript der Ausgabeblock entsprechend angepasst werden. Diese Anpassung betrifft nur die lokale Speicherung und nicht die Logik des API-Abrufs selbst.[page:1]

## APA7-Quellenverzeichnis

Niklas Luhmann-Archiv. (o. J.). *Datenmodelle*. https://niklas-luhmann-archiv.de/projekt/dokumentation [web:1]

zettelkasten.de Forum. (2026, 8. März). *How to download Zettels and JSON files from the Luhmann Archive*. https://forum.zettelkasten.de/discussion/3435/how-to-download-zettels-and-json-files-from-the-luhmann-archive [page:1]
