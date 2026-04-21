# smart-crm-updater
LangGraph-powered CRM automation that reads incoming Gmail emails, extracts intent and sentiment via Groq LLM, and auto-updates Google Sheets contact records with suggested next actions — eliminating manual CRM data entry.

# Smart CRM Updater — Project

## Problem it Solves
Manually updating CRM records after every email wastes hours per week.
This automation reads Gmail emails, extracts intent & sentiment via Groq,
and auto-updates Google Sheets CRM with suggested next actions.

## How it Works
1. **Ingest** — Fetches unread Gmail emails via IMAP
2. **Extract** — Groq LLM extracts intent, sentiment, budget, timeline
3. **Lookup** — Finds or creates contact in Google Sheets CRM
4. **Update** — Updates status, sentiment, last contact, notes
5. **Suggest Next** — AI suggests next best action per contact

## Tech Stack
- LangGraph — pipeline orchestration
- Groq (llama-3.1-8b-instant) — AI extraction
- Google Sheets — CRM database
- Gmail IMAP — email ingestion
- gspread — Sheets API wrapper

## Setup
1. Clone repo
2. `pip install -r requirements.txt`
3. Add `credentials.json` (Google service account)
4. Fill `.env` with API keys
5. Share Google Sheet with service account email
6. Run: `python main.py`

## Output
Every email → one CRM row with status, sentiment, notes, next action.

## Status
✅ Complete — 10 emails processed successfully