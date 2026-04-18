import sys

from dotenv import load_dotenv

from src.anp_fetcher import fetch_diesel_price
from src.antt_fetcher import fetch_antt_updates
from src.email_sender import send_email

load_dotenv()


def main() -> None:
    print("Buscando preço do diesel (ANP)...")
    anp_data = fetch_diesel_price()
    print(f"ANP: {anp_data}")

    print("Buscando atualizações de pedágio (ANTT)...")
    antt_updates = fetch_antt_updates()
    for item in antt_updates:
        print(f"  ANTT: {item['titulo']} [{item['data']}]")

    print("Enviando email...")
    send_email(anp_data, antt_updates)
    print("Concluído.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        sys.exit(1)
