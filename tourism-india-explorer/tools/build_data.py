#!/usr/bin/env python3
"""Build tool (run once, offline from the app) — NOT imported by the running
app. Produces app/app/data/cities.json: the curated city/attraction dataset,
enriched with real photo URLs resolved and verified against Wikipedia at
build time.

Descriptions and category tags below are hand-written by the app's curator
(not scraped) so the tone is consistent. Only the photo URL for each
attraction is looked up: we resolve the best-matching Wikipedia article via
the search API, pull its page-summary thumbnail via the REST API, and verify
the image actually resolves (HTTP 200) before baking the URL into the
dataset. Anything that fails resolution or verification gets image: null,
and the frontend renders a CSS placeholder instead of a broken <img> — see
docs/04-dev-notes.md for the count of each.

Usage:
    python3 tools/build_data.py
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OUT_PATH = Path(__file__).resolve().parent.parent / "app" / "app" / "data" / "cities.json"
UA = "india-city-explorer-build-script/0.1 (local demo project; contact: n/a)"

# ---------------------------------------------------------------------------
# Curated dataset. `query` is the Wikipedia search term used to resolve a
# photo — override it when the plain attraction name would be ambiguous.
# ---------------------------------------------------------------------------
CITIES_SEED = [
    {"slug": "delhi", "name": "Delhi", "region": "North India",
     "tagline": "Layers of Mughal, colonial, and modern capital in one city.",
     "attractions": [
        {"name": "Red Fort", "category": "fort", "query": "Red Fort",
         "description": "The Mughal emperors' red sandstone citadel, and the site of India's Independence Day flag-hoisting each year."},
        {"name": "Qutub Minar", "category": "monument", "query": "Qutub Minar",
         "description": "A 73-metre 12th-century victory tower and UNESCO World Heritage Site, the tallest brick minaret in the world."},
        {"name": "Humayun's Tomb", "category": "heritage", "query": "Humayun's Tomb",
         "description": "A garden tomb that inspired the Taj Mahal's design, built for the Mughal emperor Humayun."},
        {"name": "India Gate", "category": "monument", "query": "India Gate",
         "description": "A war memorial arch honoring Indian soldiers, and the city's favorite evening lawn-picnic spot."},
        {"name": "Lotus Temple", "category": "temple", "query": "Lotus Temple",
         "description": "A lotus-shaped Bahá'í House of Worship open to all faiths, known for its striking petal architecture."},
     ]},
    {"slug": "agra", "name": "Agra", "region": "North India",
     "tagline": "Home to India's most famous monument to love.",
     "attractions": [
        {"name": "Taj Mahal", "category": "monument", "query": "Taj Mahal",
         "description": "The white marble mausoleum Emperor Shah Jahan built for his wife Mumtaz Mahal — India's most iconic sight."},
        {"name": "Agra Fort", "category": "fort", "query": "Agra Fort",
         "description": "A red sandstone Mughal fortress-palace on the Yamuna, from where Shah Jahan could see the Taj he built."},
        {"name": "Fatehpur Sikri", "category": "heritage", "query": "Fatehpur Sikri",
         "description": "A perfectly preserved Mughal capital city, abandoned decades after it was built due to water shortage."},
        {"name": "Mehtab Bagh", "category": "nature", "query": "Mehtab Bagh",
         "description": "A moonlit garden across the river from the Taj Mahal, famous for the classic sunset postcard view."},
     ]},
    {"slug": "jaipur", "name": "Jaipur", "region": "North India",
     "tagline": "Rajasthan's Pink City of forts, palaces, and bazaars.",
     "attractions": [
        {"name": "Amber Fort", "category": "fort", "query": "Amer Fort",
         "description": "A hilltop fort of mirrored halls and courtyards overlooking Maota Lake, once the Rajput capital's seat."},
        {"name": "Hawa Mahal", "category": "palace", "query": "Hawa Mahal",
         "description": "The five-story 'Palace of Winds' with 953 latticed windows, built so royal women could watch street life unseen."},
        {"name": "City Palace", "category": "palace", "query": "City Palace, Jaipur",
         "description": "The former royal residence at Jaipur's heart, still home to the erstwhile royal family, now part museum."},
        {"name": "Jantar Mantar", "category": "monument", "query": "Jantar Mantar, Jaipur",
         "description": "An 18th-century astronomical observatory of giant stone instruments, still astonishingly accurate today."},
     ]},
    {"slug": "amritsar", "name": "Amritsar", "region": "North India",
     "tagline": "The spiritual heart of Sikhism and a border-town spectacle.",
     "attractions": [
        {"name": "Golden Temple", "category": "temple", "query": "Golden Temple",
         "description": "Sikhism's holiest shrine, a gold-plated gurdwara set in a sacred pool, feeding tens of thousands daily for free."},
        {"name": "Jallianwala Bagh", "category": "heritage", "query": "Jallianwala Bagh",
         "description": "A walled garden and memorial to the 1919 massacre, a pivotal and sobering moment in India's independence movement."},
        {"name": "Wagah Border", "category": "heritage", "query": "Wagah",
         "description": "The India-Pakistan border crossing famous for its high-energy daily flag-lowering ceremony."},
        {"name": "Durgiana Temple", "category": "temple", "query": "Durgiana Temple",
         "description": "A silver-doored Hindu temple on a water tank, often called the 'Silver Temple', echoing the Golden Temple's design."},
     ]},
    {"slug": "varanasi", "name": "Varanasi", "region": "North India",
     "tagline": "One of the world's oldest living cities, on the banks of the Ganges.",
     "attractions": [
        {"name": "Kashi Vishwanath Temple", "category": "temple", "query": "Kashi Vishwanath Temple",
         "description": "One of the twelve Jyotirlinga shrines to Shiva, and the spiritual center of the entire city."},
        {"name": "Dashashwamedh Ghat", "category": "heritage", "query": "Dashashwamedh Ghat",
         "description": "Varanasi's main riverfront ghat, where the nightly Ganga Aarti fire ceremony draws huge crowds."},
        {"name": "Sarnath", "category": "heritage", "query": "Sarnath",
         "description": "The deer park where the Buddha gave his first sermon after enlightenment, a major Buddhist pilgrimage site."},
        {"name": "Ramnagar Fort", "category": "fort", "query": "Ramnagar Fort",
         "description": "The Kashi Naresh's crumbling sandstone fort across the Ganges, still home to a quirky vintage-car museum."},
     ]},
    {"slug": "rishikesh", "name": "Rishikesh", "region": "North India",
     "tagline": "The Yoga Capital of the World, where the Ganges leaves the Himalayas.",
     "attractions": [
        {"name": "Laxman Jhula", "category": "heritage", "query": "Lakshman Jhula",
         "description": "An iron suspension bridge over the Ganges, a postcard image of Rishikesh since 1929."},
        {"name": "Ram Jhula", "category": "heritage", "query": "Ram Jhula",
         "description": "A newer suspension bridge linking the ashram-lined banks of the river, busy with pilgrims day and night."},
        {"name": "Triveni Ghat", "category": "heritage", "query": "Triveni Ghat",
         "description": "Rishikesh's principal bathing ghat, host to a nightly aarti ceremony on the banks of the Ganges."},
        {"name": "Rajaji National Park", "category": "nature", "query": "Rajaji National Park",
         "description": "A forested tiger and elephant reserve just outside town, popular for jeep safaris."},
     ]},
    {"slug": "shimla", "name": "Shimla", "region": "North India",
     "tagline": "The former summer capital of the British Raj, in the Himalayan foothills.",
     "attractions": [
        {"name": "The Ridge", "category": "hill-station", "query": "The Ridge, Shimla",
         "description": "A wide open promenade at the town's center with sweeping Himalayan views and colonial-era buildings."},
        {"name": "Christ Church", "category": "heritage", "query": "Christ Church, Shimla",
         "description": "North India's second-oldest church, a neo-Gothic landmark overlooking The Ridge."},
        {"name": "Jakhu Temple", "category": "temple", "query": "Jakhu Temple",
         "description": "A hilltop Hanuman temple with a giant statue, reached by a scenic (monkey-populated) trail."},
        {"name": "Kufri", "category": "hill-station", "query": "Kufri",
         "description": "A small hill town near Shimla known for snow activities in winter and pine-forest views year-round."},
     ]},
    {"slug": "leh", "name": "Leh", "region": "North India",
     "tagline": "High-altitude Ladakh: stark mountains, blue lakes, and Buddhist monasteries.",
     "attractions": [
        {"name": "Pangong Lake", "category": "nature", "query": "Pangong Tso",
         "description": "A vast high-altitude lake that shifts through shades of blue, straddling the India-China border."},
        {"name": "Leh Palace", "category": "palace", "query": "Leh Palace",
         "description": "A nine-story former royal palace overlooking the town, modeled on the Potala Palace in Lhasa."},
        {"name": "Thiksey Monastery", "category": "heritage", "query": "Thiksey Monastery",
         "description": "A cliffside Buddhist monastery often compared to Lhasa's Potala Palace for its tiered architecture."},
        {"name": "Nubra Valley", "category": "nature", "query": "Nubra Valley",
         "description": "A high-desert valley of sand dunes and double-humped camels, reached over one of the world's highest motorable passes."},
     ]},
    {"slug": "udaipur", "name": "Udaipur", "region": "West India",
     "tagline": "The City of Lakes, ringed by palaces and the Aravalli hills.",
     "attractions": [
        {"name": "City Palace", "category": "palace", "query": "City Palace, Udaipur",
         "description": "A sprawling lakeside palace complex built over four centuries, blending Rajput and Mughal styles."},
        {"name": "Lake Pichola", "category": "nature", "query": "Lake Pichola",
         "description": "An artificial lake at the city's heart, dotted with palace islands and framed by ghats and hills."},
        {"name": "Jag Mandir", "category": "palace", "query": "Jag Mandir",
         "description": "A domed palace on its own island in Lake Pichola, once a refuge for a young Mughal prince."},
        {"name": "Saheliyon ki Bari", "category": "nature", "query": "Saheliyon-ki-Bari",
         "description": "A garden of fountains and marble kiosks built for the queens' attendants to relax by the water."},
     ]},
    {"slug": "mumbai", "name": "Mumbai", "region": "West India",
     "tagline": "India's financial capital, where colonial landmarks meet the Arabian Sea.",
     "attractions": [
        {"name": "Gateway of India", "category": "monument", "query": "Gateway of India",
         "description": "A basalt arch built to commemorate a royal visit, now Mumbai's most photographed waterfront landmark."},
        {"name": "Marine Drive", "category": "heritage", "query": "Marine Drive, Mumbai",
         "description": "A sweeping bayfront boulevard nicknamed the 'Queen's Necklace' for its curve of lights at night."},
        {"name": "Elephanta Caves", "category": "heritage", "query": "Elephanta Caves",
         "description": "Ancient rock-cut cave temples dedicated to Shiva, on an island a short ferry ride from the Gateway."},
        {"name": "Chhatrapati Shivaji Maharaj Terminus", "category": "heritage", "query": "Chhatrapati Shivaji Maharaj Terminus",
         "description": "A UNESCO-listed Victorian Gothic railway station, still one of India's busiest train stations."},
     ]},
    {"slug": "goa", "name": "Goa", "region": "West India",
     "tagline": "Beaches, Portuguese heritage, and a famously laid-back pace.",
     "attractions": [
        {"name": "Baga Beach", "category": "beach", "query": "Baga Beach",
         "description": "One of North Goa's liveliest beaches, lined with shacks, water sports, and sunset crowds."},
        {"name": "Basilica of Bom Jesus", "category": "heritage", "query": "Basilica of Bom Jesus",
         "description": "A UNESCO World Heritage baroque church holding the remains of St. Francis Xavier."},
        {"name": "Fort Aguada", "category": "fort", "query": "Fort Aguada",
         "description": "A 17th-century Portuguese sea fort and lighthouse guarding the mouth of the Mandovi river."},
        {"name": "Dudhsagar Falls", "category": "nature", "query": "Dudhsagar Falls",
         "description": "A four-tiered waterfall on the Goa-Karnataka border, among India's tallest, best seen after monsoon."},
     ]},
    {"slug": "ahmedabad", "name": "Ahmedabad", "region": "West India",
     "tagline": "Gujarat's UNESCO World Heritage City of stepwells and Gandhian history.",
     "attractions": [
        {"name": "Sabarmati Ashram", "category": "heritage", "query": "Sabarmati Ashram",
         "description": "Mahatma Gandhi's riverside residence for over a decade, and the starting point of the 1930 Salt March."},
        {"name": "Adalaj Stepwell", "category": "heritage", "query": "Adalaj Stepwell",
         "description": "An intricately carved five-story stepwell, engineered to keep water — and visitors — cool."},
        {"name": "Sidi Saiyyed Mosque", "category": "heritage", "query": "Sidi Saiyyed Mosque",
         "description": "A 16th-century mosque famous for its filigree stone latticework 'tree of life' window."},
        {"name": "Kankaria Lake", "category": "nature", "query": "Kankaria Lake",
         "description": "A polygonal lake ringed by gardens, a zoo, and a lively walking promenade in the city's south."},
     ]},
    {"slug": "chennai", "name": "Chennai", "region": "South India",
     "tagline": "A gateway to Tamil culture, temples, and the Bay of Bengal.",
     "attractions": [
        {"name": "Marina Beach", "category": "beach", "query": "Marina Beach",
         "description": "One of the world's longest urban beaches, a sprawling promenade for evening walks and street food."},
        {"name": "Kapaleeshwarar Temple", "category": "temple", "query": "Kapaleeshwarar Temple",
         "description": "A vividly painted Dravidian-style temple to Shiva, its towering gopuram a Mylapore landmark."},
        {"name": "Fort St. George", "category": "fort", "query": "Fort St. George, Chennai",
         "description": "The first English fortress in India, now housing a museum of colonial-era artifacts."},
        {"name": "San Thome Church", "category": "heritage", "query": "San Thome Church",
         "description": "A neo-Gothic basilica built over the tomb of St. Thomas the Apostle."},
     ]},
    {"slug": "mysuru", "name": "Mysuru", "region": "South India",
     "tagline": "The City of Palaces, famed for its Dasara festival lights.",
     "attractions": [
        {"name": "Mysore Palace", "category": "palace", "query": "Mysore Palace",
         "description": "An opulent Indo-Saracenic royal palace, illuminated by nearly 100,000 bulbs on Sundays and festivals."},
        {"name": "Chamundi Hill", "category": "hill-station", "query": "Chamundi Hills",
         "description": "A temple-topped hill overlooking the city, reached by a thousand-step stone stairway."},
        {"name": "Brindavan Gardens", "category": "nature", "query": "Brindavan Gardens",
         "description": "Terraced gardens below the Krishna Raja Sagara dam, known for musical fountain shows."},
        {"name": "St. Philomena's Cathedral", "category": "heritage", "query": "St. Philomena's Church, Mysore",
         "description": "A twin-spired neo-Gothic cathedral, one of the tallest churches in India."},
     ]},
    {"slug": "hampi", "name": "Hampi", "region": "South India",
     "tagline": "The boulder-strewn ruins of a once-great Vijayanagara Empire capital.",
     "attractions": [
        {"name": "Virupaksha Temple", "category": "temple", "query": "Virupaksha Temple",
         "description": "A still-active temple complex dating to the 7th century, Hampi's spiritual and visual anchor."},
        {"name": "Vittala Temple", "category": "heritage", "query": "Vittala Temple",
         "description": "Home to the iconic stone chariot and musical pillars, Hampi's most photographed ruin."},
        {"name": "Lotus Mahal", "category": "heritage", "query": "Lotus Mahal, Hampi",
         "description": "A symmetrical two-story pavilion blending Hindu and Islamic architectural styles."},
        {"name": "Matanga Hill", "category": "hill-station", "query": "Matanga Hill",
         "description": "The highest point in Hampi, best climbed before dawn for a sunrise view over the ruined city."},
     ]},
    {"slug": "kochi", "name": "Kochi", "region": "South India",
     "tagline": "A spice-trade port city layered with Portuguese, Dutch, and British history.",
     "attractions": [
        {"name": "Chinese Fishing Nets", "category": "heritage", "query": "Chinese fishing nets",
         "description": "Giant cantilevered fishing nets on the Fort Kochi shoreline, believed to date from 14th-century traders."},
        {"name": "Fort Kochi", "category": "heritage", "query": "Fort Kochi",
         "description": "A walkable old quarter of colonial bungalows, cafes, and street art along the harbor."},
        {"name": "Mattancherry Palace", "category": "palace", "query": "Mattancherry Palace",
         "description": "A Portuguese-built, Dutch-renovated palace famous for its Hindu mythological murals."},
        {"name": "Paradesi Synagogue", "category": "heritage", "query": "Paradesi Synagogue",
         "description": "The oldest active synagogue in the Commonwealth, at the heart of Kochi's historic Jew Town."},
     ]},
    {"slug": "puducherry", "name": "Puducherry", "region": "South India",
     "tagline": "A former French colony with pastel streets and a quiet seafront.",
     "attractions": [
        {"name": "White Town", "category": "heritage", "query": "White Town, Puducherry",
         "description": "The old French Quarter of mustard-and-white villas, bougainvillea, and car-free morning streets."},
        {"name": "Auroville", "category": "heritage", "query": "Auroville",
         "description": "An experimental 'universal township' built around the golden geodesic Matrimandir."},
        {"name": "Sri Aurobindo Ashram", "category": "heritage", "query": "Sri Aurobindo Ashram",
         "description": "A serene spiritual community founded around the teachings of Sri Aurobindo and The Mother."},
        {"name": "Basilica of the Sacred Heart of Jesus", "category": "heritage", "query": "Basilica of the Sacred Heart of Jesus, Puducherry",
         "description": "A Gothic-revival church with striking stained glass, one of Puducherry's oldest Christian landmarks."},
     ]},
    {"slug": "bengaluru", "name": "Bengaluru", "region": "South India",
     "tagline": "India's Garden City and tech capital, with pockets of old Bangalore charm.",
     "attractions": [
        {"name": "Lalbagh Botanical Garden", "category": "nature", "query": "Lalbagh",
         "description": "A 240-acre botanical garden laid out under Hyder Ali, home to a landmark glasshouse."},
        {"name": "Bangalore Palace", "category": "palace", "query": "Bangalore Palace",
         "description": "A Tudor-style palace built by the Wadiyar royal family, complete with fortified towers."},
        {"name": "Cubbon Park", "category": "nature", "query": "Cubbon Park",
         "description": "A sprawling 19th-century park in the city center, threading together museums and monuments."},
        {"name": "ISKCON Temple", "category": "temple", "query": "ISKCON Temple, Bangalore",
         "description": "One of the largest ISKCON temple complexes in the world, atop a hill in Rajajinagar."},
     ]},
    {"slug": "kolkata", "name": "Kolkata", "region": "East India",
     "tagline": "The former capital of British India, steeped in colonial and cultural history.",
     "attractions": [
        {"name": "Victoria Memorial", "category": "heritage", "query": "Victoria Memorial, Kolkata",
         "description": "A grand white marble monument and museum built in memory of Queen Victoria."},
        {"name": "Howrah Bridge", "category": "monument", "query": "Howrah Bridge",
         "description": "One of the busiest cantilever bridges in the world, an enduring symbol of Kolkata."},
        {"name": "Dakshineswar Kali Temple", "category": "temple", "query": "Dakshineshwar Kali Temple",
         "description": "A riverside temple to Kali on the Hooghly, linked to the mystic Ramakrishna Paramahamsa."},
        {"name": "Indian Museum", "category": "museum", "query": "Indian Museum",
         "description": "The oldest and largest museum in India, holding rare art, fossil, and antiquities collections."},
     ]},
    {"slug": "darjeeling", "name": "Darjeeling", "region": "East India",
     "tagline": "Misty tea gardens and Himalayan views in West Bengal's hills.",
     "attractions": [
        {"name": "Tiger Hill", "category": "hill-station", "query": "Tiger Hill",
         "description": "A pre-dawn viewpoint famous for sunrise light striking Kanchenjunga, the world's third-highest peak."},
        {"name": "Darjeeling Himalayan Railway", "category": "heritage", "query": "Darjeeling Himalayan Railway",
         "description": "The UNESCO-listed 'Toy Train', a narrow-gauge steam railway winding through the hills since 1881."},
        {"name": "Batasia Loop", "category": "hill-station", "query": "Batasia Loop",
         "description": "A spiral railway loop and war memorial garden with panoramic mountain views."},
        {"name": "Padmaja Naidu Himalayan Zoological Park", "category": "nature", "query": "Padmaja Naidu Himalayan Zoological Park",
         "description": "A high-altitude zoo specializing in Himalayan wildlife, including the red panda and snow leopard."},
     ]},
]


def _retry(fn, attempts=4, base_delay=1.0):
    last_err = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001 - deliberately broad, this is a build-time best-effort fetch
            last_err = e
            time.sleep(base_delay * (2 ** i))
    print(f"  (giving up after {attempts} attempts: {type(last_err).__name__}: {last_err})")
    return None


def http_json(url: str) -> dict | None:
    def go():
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    return _retry(go)


def resolve_title(query: str) -> str | None:
    url = ("https://en.wikipedia.org/w/api.php?action=query&list=search"
           f"&srsearch={urllib.parse.quote(query)}&format=json&srlimit=1")
    data = http_json(url)
    hits = (data or {}).get("query", {}).get("search", [])
    return hits[0]["title"] if hits else None


def fetch_thumbnail(title: str) -> str | None:
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title)}"
    data = http_json(url)
    thumb = (data or {}).get("thumbnail", {}).get("source")
    return thumb


def verify_url(url: str) -> bool:
    def go():
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return 200 <= resp.status < 300
    return bool(_retry(go))


def resolve_image(query: str) -> str | None:
    title = resolve_title(query)
    if not title:
        return None
    thumb = fetch_thumbnail(title)
    if not thumb:
        return None
    return thumb if verify_url(thumb) else None


def main() -> None:
    total = sum(len(c["attractions"]) for c in CITIES_SEED)
    resolved, failed = 0, []
    out_cities = []
    for city in CITIES_SEED:
        out_attractions = []
        for a in city["attractions"]:
            slug = a["name"].lower().replace(" ", "-").replace("'", "").replace(",", "")
            image = resolve_image(a["query"])
            if image:
                resolved += 1
            else:
                failed.append(f'{city["name"]} / {a["name"]}')
            out_attractions.append({
                "name": a["name"], "slug": slug, "category": a["category"],
                "description": a["description"], "image": image,
            })
            time.sleep(0.4)  # be polite to the API
        out_cities.append({
            "slug": city["slug"], "name": city["name"], "region": city["region"],
            "tagline": city["tagline"], "attractions": out_attractions,
        })
        print(f'{city["name"]}: {sum(1 for a in out_attractions if a["image"])}/{len(out_attractions)} images resolved')

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(out_cities, indent=2, ensure_ascii=False))
    print(f"\nWrote {OUT_PATH} — {len(out_cities)} cities, {total} attractions, "
          f"{resolved}/{total} images resolved and verified.")
    if failed:
        print("No verified image (will render CSS placeholder):")
        for f in failed:
            print(f"  - {f}")


if __name__ == "__main__":
    main()
