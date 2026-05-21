# Whatsapp-bot

Bot personale per scrivere su WhatsApp, leggere le risposte e proporre/inviare risposte con MiniMax nel tuo stile.

## Stack

- Python in `.venv` per worker WhatsApp/LLM.
- Astra Engine sopra Playwright per WhatsApp Web.
- SQLite come database locale iniziale.
- PHP + JavaScript per dashboard locale in Laragon.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install chromium
Copy-Item .env.example .env
python src\main.py init-db
```

Poi compila `.env` con:

- `MINIMAX_API_KEY`
- `BOT_PHONE`: il numero WhatsApp che usera' WhatsApp Web
- `TARGET_JID`: il contatto da seguire, nel formato `39numero@s.whatsapp.net`
- `TARGET_LABEL`: nome descrittivo usato nei prompt, per esempio `my friend`
- `STYLE_AUTHOR_NAME`: il tuo nome esatto se incolli una chat esportata in `data/style_samples.txt`

Esempio:

```env
TARGET_JID=390000000000@s.whatsapp.net
TARGET_LABEL=target contact
STYLE_AUTHOR_NAME=Your Name
```

Per avviare il worker:

```powershell
.\.venv\Scripts\Activate.ps1
python src\main.py run
```

Oppure su Windows:

```powershell
.\run.bat
```

La dashboard PHP e' in `public/index.php`.

## Modalita'

- `dry_run`: il bot salva la risposta proposta ma non invia nulla.
- `approve`: pensata per una conferma manuale dalla dashboard.
- `auto`: invia automaticamente, rispettando limiti e parole sensibili.

## Note

- Lo storico WhatsApp viene usato come contesto, ma la dashboard mostra solo i messaggi live.
- Se `CHECKIN_TEXT` e' vuoto, MiniMax genera ogni check-in.
- Il progetto automatizza WhatsApp Web tramite Playwright/Astra Engine: usalo con cautela e nel rispetto dei termini del servizio di WhatsApp.
- Non committare mai `.env`, database SQLite o sessioni browser.
