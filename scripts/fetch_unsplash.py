import json
import os
import time
from pathlib import Path
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

OUT_DIR = Path("data/images")
MANIFEST_PATH = Path("data/unsplash_manifest.json")

IMAGE_WIDTH = 800
UNSPLASH_API = "https://api.unsplash.com"

# Fewer categories, deeper coverage (better demo relevance)
CATEGORIES = [
    {"name": "hoodie", "query": "black hoodie product", "count": 25},
    {"name": "sneakers", "query": "black sneakers product", "count": 25},
    {"name": "backpack", "query": "backpack product", "count": 10},
]

def _auth_headers(access_key: str) -> dict:
    return {"Authorization": f"Client-ID {access_key}"}

def _get_json(url: str, headers: dict, params: dict | None = None) -> dict:
    r = requests.get(url, headers=headers, params=params, timeout=30)
    r.raise_for_status()
    return r.json()

def _register_download(photo: dict, headers: dict) -> None:
    dl_loc = photo.get("links", {}).get("download_location")
    if not dl_loc:
        return
    info = _get_json(dl_loc, headers=headers)
    url = info.get("url")
    if url:
        _ = requests.get(url, timeout=30)

def _download_image(url: str, out_path: Path) -> None:
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with out_path.open("wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 256):
                if chunk:
                    f.write(chunk)

def main():
    load_dotenv(dotenv_path=".env")
    access_key = os.getenv("UNSPLASH_ACCESS_KEY")
    if not access_key:
        raise SystemExit("Missing UNSPLASH_ACCESS_KEY in .env")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    headers = _auth_headers(access_key)

    picked: list[dict] = []
    seen_ids: set[str] = set()

    for cat in CATEGORIES:
        needed = int(cat["count"])
        query = cat["query"]
        got = 0
        page = 1

        while got < needed:
            params = {"query": query, "per_page": 30, "page": page, "content_filter": "high"}
            data = _get_json(f"{UNSPLASH_API}/search/photos", headers=headers, params=params)
            results = data.get("results", [])
            if not results:
                break

            for photo in results:
                if got >= needed:
                    break

                pid = photo.get("id")
                if not pid or pid in seen_ids:
                    continue

                raw = photo.get("urls", {}).get("raw")
                if not raw:
                    continue

                try:
                    _register_download(photo, headers=headers)
                except Exception:
                    pass

                out_path = OUT_DIR / f"{pid}.jpg"
                if not out_path.exists():
                    dl_url = raw + ("&" if "?" in raw else "?") + urlencode(
                        {"w": IMAGE_WIDTH, "auto": "format", "fit": "crop", "q": 80}
                    )
                    print(f"Downloading {pid} ({cat['name']}) ...")
                    _download_image(dl_url, out_path)
                    time.sleep(0.15)
                else:
                    print(f"Already have {pid}")

                user = photo.get("user", {}) or {}
                picked.append(
                    {
                        "unsplash_id": pid,
                        "category": cat["name"],
                        "query_term": query,
                        "local_path": str(out_path),
                        "photo_page": photo.get("links", {}).get("html"),
                        "download_location": photo.get("links", {}).get("download_location"),
                        "alt_description": photo.get("alt_description"),
                        "description": photo.get("description"),
                        "photographer_name": user.get("name"),
                        "photographer_username": user.get("username"),
                        "photographer_profile": user.get("links", {}).get("html"),
                        "attribution": "Photo from Unsplash (see photo_page and photographer_profile).",
                    }
                )
                seen_ids.add(pid)
                got += 1

            page += 1

        print(f"Category '{cat['name']}' collected: {got}/{needed}")

    MANIFEST_PATH.write_text(json.dumps(picked, indent=2), encoding="utf-8")
    print(f"Wrote manifest: {MANIFEST_PATH} ({len(picked)} items)")
    print(f"Images in: {OUT_DIR}")

if __name__ == "__main__":
    main()
