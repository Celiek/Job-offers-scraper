import requests
from bs4 import BeautifulSoup


url = "https://www.pracuj.pl/praca/junior-net-developer-warszawa-aleja-jana-pawla-ii-27,oferta,1004528810"
headers = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

def clean_text(text: str | None) -> str | None:
    if not text:
        return text
    return (
        text
        .replace("\xa0", " ")
        .replace("–", "-")
        .replace("|", " | ")
        .replace("  ", " ")
        .strip()
    )

resp = requests.get(url, headers=headers, timeout=15)
resp.raise_for_status()
soup = BeautifulSoup(resp.text, "lxml")
html = resp.text
salary = soup.select_one(
    '[data-test="text-earningAmount"]'
)
# print(salary)

salary_blocks = soup.select(
    'div[data-test="text-earningAmount"]'
) if salary else []

#print (salary_blocks)

salaries = []

salary_blocks = soup.select(
    '[data-test="section-salaryPerContractType"]'
)

for block in salary_blocks:
    amount_el = block.select_one('[data-test="text-earningAmount"]')
    contract_el = block.select_one('[data-test="text-contractTypeName"]')

    # span zawierający "brutto / mies." albo "netto (+ VAT) / mies."
    unit_span = block.find("span")

    salaries.append({
        "amount": amount_el.get_text(" ", strip=True) if amount_el else None,
        "contract_type": contract_el.get_text(strip=True) if contract_el else None,
        "details": unit_span.get_text(" ", strip=True) if unit_span else None,
    })

salaries_clean = [
    {
        **s,
        "amount": clean_text(s["amount"]),
        "contract_type":clean_text(s["contract_type"]),
        "details":clean_text(s["details"]),
    }
    for s in salaries
]

print(salaries_clean)