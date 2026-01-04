import re

import requests
import time

from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0 Safari/537.36"
    )
}

url = "https://theprotocol.it/filtry/junior;p"

def filtruj_oferty(html: str):
    soup = BeautifulSoup(html, "html.parser")

    offers_div = soup.select_one('div[data-test="offersList"]')

    if not offers_div:
       #print("Nie znaleziono offersList")
        return
    return offers_div.select('a[aria-label]')

def fetch(url):
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    time.sleep(1.2)
    return r.text

def list_offers(a_tag):
    if not a_tag:
        print("Brak Taga")

    job_title = a_tag.select_one("h2")
    title = job_title.get_text(strip=True) if job_title else None
    print(title)

def extract_technologies(a_tag):
    technologies = []

    for chip in a_tag.select('div[data-test="chip-expectedTechnology"]'):
        name = chip.get('data-test-name')
        if name:
            technologies.append(name.strip())
    return technologies

def normalize_widelki(raw: str):
    if not raw:
        return None

    text = raw.lower().replace(" ", "")

    def to_int(val):
        val = val.lower().strip()
        if val.endswith("k"):
            return int(float(val[:-1])*1000)

        if "." in val:
            return int(float(val))

        return int(val)

    m = re.match(r"(\d+(?:\.\d+)?k?)\D+(\d+(?:\.\d+)?k?)", text)
    if m:
        return {
            "min": to_int(m.group(1)),
            "max": to_int(m.group(2)),
            "currency": "PLN"
        }
    m = re.match(r"(\d+(?:\.\d+)?k?)\+", text)
    if m:
        return {
            "min": to_int(m.group(1)),
            "max": None,
            "currency": "PLN"
        }

    # od 9k
    m = re.match(r"od(\d+(?:\.\d+)?k?)", text)
    if m:
        return {
            "min": to_int(m.group(1)),
            "max": None,
            "currency": "PLN"
        }

    # do 7k
    m = re.match(r"do(\d+(?:\.\d+)?k?)", text)
    if m:
        return {
            "min": None,
            "max": to_int(m.group(1)),
            "currency": "PLN"
        }

    # pojedyncza wartość
    m = re.match(r"(\d+(?:\.\d+)?k?)", text)
    if m:
        val = to_int(m.group(1))
        return {
            "min": val,
            "max": val,
            "currency": "PLN"
        }
    return None

def extract_locations(a_tag):
    locations = []

    for loc in a_tag.select('div[data-test="chip-location"] span'):
        txt = loc.get_text(strip=True)
        if txt:
            locations.append(txt)

        # fallback – pojedyncza lokalizacja
    if not locations:
        loc_el = a_tag.select_one('div[data-test="text-workplaces"]')
        if loc_el:
            locations.append(loc_el.get_text(strip=True))

    return locations

def build_page_url(base_url:str, page:int) -> str:
    if "pageNumber=" in base_url:
        return re.sub(r"pageNumber=\d+", f"pageNumber={page}", base_url)
    sep = "&" if "?" in base_url else "?"
    return f"{base_url}{sep}pageNumber={page}"

def scrape_all_pages(start_url: str, max_pages: int = 50):
    page = 1

    while page <= max_pages:
        url = build_page_url(start_url, page)
        print(f"📄 Strona {page}: {url}")

        html = fetch(url)
        offers = filtruj_oferty(html)

        if not offers:
            print("⛔ Brak ofert – koniec paginacji")
            break

        for a in offers:
            parsed = parsuj_oferty(a)
            for offer in parsed:
                print(offer)
                # 👉 tu zapis do DB

        page += 1
        time.sleep(1.5)


def extract_salaries(a_tag):
    salaries = []
    salary_section = a_tag.find(
        "div",attrs={"data-test":"text-salary"}
    )
    if not salary_section:
        return salaries

    for block in salary_section.find_all("div",recursive=True):
        amount_el = block.find("span",attrs={"data-is-expired":"false"})
        contract_el = block.find(
            "span", string=lambda s:  s and "zł" in s
        )

        if not amount_el or not contract_el:
            continue
        amount = amount_el.get_text(strip=True)
        contract = contract_el.get_text(strip=True)
        normalized_widelki = normalize_widelki(amount)

        salaries.append({
            "raw": amount,
            "contract_type": contract,
            "min": normalized_widelki["min"] if normalized_widelki else None,
            "max": normalized_widelki["max"] if normalized_widelki else None,
            "currency": "PLN"
        })

    unique = []
    seen = set()
    for s in salaries:
        key = (s["raw"], s["contract_type"])
        if key not in seen:
            seen.add(key)
            unique.append(s)
    return unique

def fetch_offer_deatils(url:str) -> str | None:
    if not url or not url.startswith("http"):
        return None
    r = requests.get(url,headers=HEADERS, timeout= 18)
    r.raise_for_status()
    time.sleep(1.8)
    return r.text

def fetch_requirements(html:str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")

    requirements_section = (
        soup.select_one('[data-test="section-requirements"]')
    )

    if not requirements_section:
        return None

    text = requirements_section.get_text()
    return text if text else None

def parsuj_oferty(a_tag):
    if not a_tag:
        return []

    title = a_tag.select_one('h2[data-test="text-jobTitle"]')
    title = title.get_text(strip=True) if title else None

    company = a_tag.select_one('div[data-test="text-employerName"]')
    company = company.get_text(strip=True) if company else None

    locations = extract_locations(a_tag)
    technologies = extract_technologies(a_tag)
    salaries = extract_salaries(a_tag)

    offer_url = a_tag.get("href")

    if not offer_url:
        return []

    if offer_url.startswith("/"):
        offer_url = "https://theprotocol.it" + offer_url

    details_html = fetch_offer_deatils(offer_url)
    requirements = fetch_requirements(details_html)

    offers = []

    # wymagane pola:
    # title V
    # Company V
    # Location V
    # technologies V
    # description
    # requirements V
    # offer_url V
    # scarpped_at V
    # raw_sjson

    for loc in locations:
        offers.append({
            "title": title,
            "company": company,
            "location": loc,
            "technologies": technologies,
            "salaries": salaries,
            "offer_url": offer_url,
            "requirements":requirements,
            "source": "theprotocol.it"
        })

    return offers

# html = fetch(url)
# offers = filtruj_oferty(html)
# # html oferty
# # for a in offers:
# #     print(offers)
#
# for a in offers:
#     data = parsuj_oferty(a)
#     if not data:
#         continue
#     print(data)

def scrape_protocol():
    html = fetch(url)
    offers = filtruj_oferty(html)

    all_offers = []

    for a in offers:
        parsed = parsuj_oferty(a)
        for o in parsed:
            all_offers.append(o)

    return all_offers


# if __name__ == "__main__":
#     scrape_all_pages(
#         "https://theprotocol.it/filtry/junior;p",
#         max_pages=10
#     )