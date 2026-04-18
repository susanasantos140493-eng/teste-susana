import os
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def _build_html(anp_data: dict, antt_updates: list[dict]) -> str:
    today = datetime.today().strftime("%d/%m/%Y")

    if "error" in anp_data:
        diesel_section = f'<p style="color:#c0392b;">{anp_data["error"]}</p>'
    else:
        diesel_section = f"""
        <table style="border-collapse:collapse;width:100%;margin-top:8px;">
          <tr>
            <td style="padding:8px;border:1px solid #ddd;background:#f9f9f9;font-weight:bold;">Referência (semana)</td>
            <td style="padding:8px;border:1px solid #ddd;">{anp_data['referencia']}</td>
          </tr>
          <tr>
            <td style="padding:8px;border:1px solid #ddd;background:#f9f9f9;font-weight:bold;">Preço médio nacional</td>
            <td style="padding:8px;border:1px solid #ddd;font-size:18px;color:#2980b9;">
              R$ {anp_data['preco_medio']:.3f}
            </td>
          </tr>
          <tr>
            <td style="padding:8px;border:1px solid #ddd;background:#f9f9f9;font-weight:bold;">Mínimo / Máximo</td>
            <td style="padding:8px;border:1px solid #ddd;">
              R$ {anp_data['preco_minimo']:.3f} &nbsp;/&nbsp; R$ {anp_data['preco_maximo']:.3f}
            </td>
          </tr>
          <tr>
            <td style="padding:8px;border:1px solid #ddd;background:#f9f9f9;font-weight:bold;">Postos pesquisados</td>
            <td style="padding:8px;border:1px solid #ddd;">{anp_data['num_postos']:,}</td>
          </tr>
        </table>
        <p style="font-size:11px;color:#888;margin-top:4px;">
          Fonte: ANP — Levantamento de Preços de Combustíveis
        </p>
        """

    antt_items = ""
    for item in antt_updates:
        date_badge = f'<span style="font-size:11px;color:#888;margin-left:6px;">{item["data"]}</span>' if item["data"] else ""
        antt_items += f"""
        <li style="margin-bottom:10px;">
          <a href="{item['link']}" style="color:#2980b9;text-decoration:none;">{item['titulo']}</a>
          {date_badge}
        </li>
        """

    return f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head><meta charset="UTF-8"></head>
    <body style="font-family:Arial,sans-serif;max-width:680px;margin:auto;color:#333;">
      <div style="background:#1a5276;padding:20px 24px;border-radius:6px 6px 0 0;">
        <h1 style="color:#fff;margin:0;font-size:20px;">
          Atualização Diária — Diesel &amp; Pedágios
        </h1>
        <p style="color:#aed6f1;margin:4px 0 0;">{today}</p>
      </div>

      <div style="border:1px solid #ddd;border-top:none;padding:24px;border-radius:0 0 6px 6px;">

        <h2 style="color:#1a5276;border-bottom:2px solid #1a5276;padding-bottom:6px;">
          ⛽ Preço do Diesel — ANP
        </h2>
        {diesel_section}

        <h2 style="color:#1a5276;border-bottom:2px solid #1a5276;padding-bottom:6px;margin-top:28px;">
          🛣️ Reajustes de Pedágio — ANTT
        </h2>
        <ul style="padding-left:18px;line-height:1.7;">
          {antt_items}
        </ul>
        <p style="font-size:11px;color:#888;margin-top:4px;">
          Fonte: ANTT — Agência Nacional de Transportes Terrestres
        </p>

        <hr style="border:none;border-top:1px solid #eee;margin-top:28px;">
        <p style="font-size:11px;color:#aaa;text-align:center;">
          Email gerado automaticamente · GitHub Actions
        </p>
      </div>
    </body>
    </html>
    """


def send_email(anp_data: dict, antt_updates: list[dict]) -> None:
    gmail_user = os.environ["GMAIL_USER"]
    gmail_password = os.environ["GMAIL_APP_PASSWORD"]
    recipient = os.environ["EMAIL_RECIPIENT"]

    today = datetime.today().strftime("%d/%m/%Y")
    subject = f"Diesel & Pedágios — {today}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = gmail_user
    msg["To"] = recipient
    msg.attach(MIMEText(_build_html(anp_data, antt_updates), "html", "utf-8"))

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.ehlo()
        server.starttls()
        server.login(gmail_user, gmail_password)
        server.sendmail(gmail_user, recipient, msg.as_string())

    print(f"Email enviado para {recipient}")
