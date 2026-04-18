import re
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup

ANTT_NEWS_URL = "https://www.gov.br/antt/pt-br/assuntos/noticias"
TOLL_KEYWORDS = re.compile(r"ped[aá]gio|tarifa|reajuste|portaria|resolu[cç][aã]o", re.IGNORECASE)
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; fuel-price-bot/1.0)"}
MAX_ITEMS = 5
LOOKBACK_DAYS = 30


def _parse_date(text: str) -> datetime | None:
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d de %B de %Y"):
        try:
            return datetime.strptime(text.strip(), fmt)
        except ValueError:
            continue
    return None


def fetch_antt_updates() -> list[dict]:
    try:
        resp = requests.get(ANTT_NEWS_URL, headers=HEADERS, timeout=20)
        resp.raise_for_status()
    except requests.RequestException as exc:
        return [{"titulo": f"Erro ao acessar site da ANTT: {exc}", "data": "", "link": ANTT_NEWS_URL}]

    soup = BeautifulSoup(resp.text, "lxml")
    cutoff = datetime.today() - timedelta(days=LOOKBACK_DAYS)
    results = []

    for article in soup.select("article, .tileItem, li.item"):
        title_tag = article.find(["h2", "h3", "h4", "a"])
        if not title_tag:
            continue
        title = title_tag.get_text(strip=True)
        if not TOLL_KEYWORDS.search(title):
            continue

        link_tag = article.find("a", href=True)
        link = link_tag["href"] if link_tag else ANTT_NEWS_URL
        if link.startswith("/"):
            link = "https://www.gov.br" + link

        date_tag = article.find(["time", "span"], class_=re.compile(r"date|data|published", re.I))
        pub_date = None
        if date_tag:
            dt_text = date_tag.get("datetime") or date_tag.get_text(strip=True)
            pub_date = _parse_date(dt_text)

        if pub_date and pub_date < cutoff:
            continue

        results.append({
            "titulo": title,
            "data": pub_date.strftime("%d/%m/%Y") if pub_date else "Data não informada",
            "link": link,
        })

        if len(results) >= MAX_ITEMS:
            break

    if not results:
        results = [{
            "titulo": "Nenhuma atualização recente sobre pedágios encontrada.",
            "data": "",
            "link": ANTT_NEWS_URL,
        }]

    return results
