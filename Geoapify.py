#%%
import os, csv, json, time
from pathlib import Path
import requests
#%%

API_KEY = '067a5ca583954f8ab492fe5237a65857'

GEOCODE_URL = "https://api.geoapify.com/v1/geocode/search"
PLACES_URL = "https://api.geoapify.com/v2/places"

#%%
try:
    OUT_DIR = Path(__file__).parent.resolve()
except NameError:
    OUT_DIR = Path.cwd().resolve()

print(f"[i] Files will be saved in: {OUT_DIR}")
#%%

def geocode_place_id(query: str) -> str:
    params = {"text": query, "limit": 1, "apiKey": API_KEY, "format": "json"}
    r = requests.get(GEOCODE_URL, params=params, timeout=30)
    r.raise_for_status()
    data = r.json()
    if not data or not data.get("results"):
        raise ValueError(f"Nenhum resultado para: {query}")
    return data["results"][0]["place_id"]

def fetch_schools_in_place(place_id: str, limit_per_page=200, max_pages=10):
    all_rows, offset, pages = [], 0, 0
    while pages < max_pages:
        params = {
            "categories": "education.school",
            "filter": f"place:{place_id}",
            "limit": limit_per_page,
            "offset": offset,
            "lang": "en",
            "apiKey": API_KEY,
        }
        r = requests.get(PLACES_URL, params=params, timeout=60)
        r.raise_for_status()
        data = r.json()
        feats = data.get("features", [])
        if not feats:
            break
        for f in feats:
            props = f.get("properties", {})
            geom = f.get("geometry", {})
            coords = (geom.get("coordinates") or [None, None])
            all_rows.append({
                "name": props.get("name"),
                "street": props.get("street"),
                "housenumber": props.get("housenumber"),
                "postcode": props.get("postcode"),
                "city": props.get("city"),
                "state": props.get("state"),
                "country": props.get("country"),
                "lat": coords[1],
                "lon": coords[0],
                "place_id": props.get("place_id"),
                "datasource": (props.get("datasource") or {}).get("raw", {}),
                "website": props.get("website"),
                "phone": (props.get("contact") or {}).get("phone"),
            })
        got = len(feats)
        offset += got
        pages  += 1
        if got < limit_per_page:
            break
        time.sleep(0.2)
    return all_rows

def to_csv(rows, filename="starkville_schools.csv"):
    path = OUT_DIR / filename
    if not rows:
        print("[warn] Nenhuma linha para salvar no CSV.")
        return path
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        import csv
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"[ok] CSV salvo em: {path}")
    return path

def to_geojson(rows, filename="starkville_schools.geojson"):
    path = OUT_DIR / filename
    feats = []
    for r in rows:
        if r.get("lat") is None or r.get("lon") is None:
            continue
        props = r.copy()
        lat, lon = props.pop("lat"), props.pop("lon")
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": props
        })
    fc = {"type": "FeatureCollection", "features": feats}
    with open(path, "w", encoding="utf-8") as f:
        import json
        json.dump(fc, f, ensure_ascii=False, indent=2)
    print(f"[ok] GeoJSON salvo em: {path}")
    return path

#%%
if __name__ == "__main__":
    place_id = geocode_place_id("Starkville, MS, USA")
    rows = fetch_schools_in_place(place_id, limit_per_page=200, max_pages=10)
    print(f"Encontradas {len(rows)} escolas.")
    csv_path = to_csv(rows)
    gj_path  = to_geojson(rows)

# %%
