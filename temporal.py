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