import io
import zipfile
from datetime import datetime

import pandas as pd
import requests

ANP_BASE_URL = "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsas/ca"
DIESEL_PRODUCTS = {"ÓLEO DIESEL", "ÓLEO DIESEL S10"}
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; fuel-price-bot/1.0)"}


def _build_csv_url(year: int, semester: int) -> str:
    return f"{ANP_BASE_URL}/ca-{year}-0{semester}.zip"


def _download_and_parse(year: int, semester: int) -> pd.DataFrame | None:
    url = _build_csv_url(year, semester)
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
    except requests.RequestException:
        return None

    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if not csv_names:
            return None
        with zf.open(csv_names[0]) as f:
            return pd.read_csv(f, sep=";", encoding="utf-8", decimal=",", low_memory=False)


def _get_dataframe() -> pd.DataFrame | None:
    today = datetime.today()
    year = today.year
    semester = 2 if today.month > 6 else 1

    df = _download_and_parse(year, semester)
    if df is None and semester == 2:
        df = _download_and_parse(year, 1)
    if df is None:
        df = _download_and_parse(year - 1, 2)
    return df


def fetch_diesel_price() -> dict:
    df = _get_dataframe()
    if df is None:
        return {"error": "Não foi possível obter dados da ANP."}

    df.columns = df.columns.str.strip().str.upper()

    product_col = next((c for c in df.columns if "PRODUTO" in c), None)
    price_col = next((c for c in df.columns if "VENDA" in c and "MÉDIO" in c.upper()), None)
    if price_col is None:
        price_col = next((c for c in df.columns if "PREÇO" in c and "REVENDA" in c), None)
    date_col = next((c for c in df.columns if "DATA" in c and "FIM" in c), None)
    if date_col is None:
        date_col = next((c for c in df.columns if "DATA" in c), None)

    if not all([product_col, price_col, date_col]):
        return {"error": f"Colunas inesperadas no CSV da ANP: {list(df.columns)}"}

    diesel_df = df[df[product_col].str.upper().isin(DIESEL_PRODUCTS)].copy()
    if diesel_df.empty:
        return {"error": "Nenhum dado de diesel encontrado no CSV."}

    diesel_df[price_col] = pd.to_numeric(diesel_df[price_col], errors="coerce")
    diesel_df[date_col] = pd.to_datetime(diesel_df[date_col], dayfirst=True, errors="coerce")
    diesel_df = diesel_df.dropna(subset=[price_col, date_col])

    latest_date = diesel_df[date_col].max()
    latest = diesel_df[diesel_df[date_col] == latest_date]

    return {
        "referencia": latest_date.strftime("%d/%m/%Y"),
        "preco_medio": round(latest[price_col].mean(), 3),
        "preco_minimo": round(latest[price_col].min(), 3),
        "preco_maximo": round(latest[price_col].max(), 3),
        "num_postos": len(latest),
    }
