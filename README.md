# Farmer Helpline — Two Doors, One Brain (Stage 1: Core Demo)

A Tamil-first agricultural helpline connecting **Door 1 (Dial IVR for basic button phones)** and **Door 2 (WhatsApp Bot for smartphones)** to **One Shared Brain**.

## Architecture

```mermaid
flowchart LR
    Farmer1["Feature Phone (No Internet)"] -->|"Voice / DTMF Call"| Twilio["Twilio Voice IVR"]
    Farmer2["Smartphone (WhatsApp)"] -->|"Text / Photo / Voice"| Meta["Meta WhatsApp Cloud API"]
    Twilio -->|"HTTPS via Cloudflare Tunnel"| API["FastAPI Server (:8000)"]
    Meta -->|"HTTPS via Cloudflare Tunnel"| API
    API --> Door1["/api/webhooks/twilio/*"]
    API --> Door2["/api/webhooks/whatsapp"]
    Door1 --> Brain["Shared Brain (brain.py)"]
    Door2 --> Brain
    Brain --> Weather["Open-Meteo Live Weather"]
    Brain --> Gemini["Gemini AI & Vision (Optional)"]
    Brain --> DB[("SQLite (farmer_helpline.db)")]
```

## Stage 1 Features Included
* **Door 1 — Dial System (IVR + Tamil Voice):**
  * DTMF menu (`1` Weather, `2` Market Prices, `3` PM-KISAN Scheme, `4` Register Complaint) + Tamil/Tanglish voice query routing.
  * Real **Twilio Voice** TwiML webhooks (`/api/webhooks/twilio/voice` & `/api/webhooks/twilio/gather`).
  * Interactive Feature Phone simulator with Tamil audio output (`ta-IN`).
* **Door 2 — WhatsApp Bot:**
  * Text, Tamil voice note, and **Plant Photo Diagnosis** (`/api/brain/plant-diagnosis`).
  * Proactive **Price Alerts** (`/api/brain/price-alerts` & `/api/brain/price-alerts/trigger`).
  * Real **Meta WhatsApp Cloud API** webhooks (`GET/POST /api/webhooks/whatsapp`).
* **Shared Brain & SQLite Persistence:**
  * Stores complaints (`FH-2026-XXXX`), plant diagnoses, price alert subscriptions, and cross-channel interaction logs (`/api/brain/logs` & `/api/brain/dashboard`).
  * Works out-of-the-box in Demo Mode, and upgrades automatically when `GEMINI_API_KEY` is added to `.env`.

## Quick Start

```powershell
# 1. Activate virtual environment
.\.venv\Scripts\Activate.ps1

# 2. Run the server
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open **http://127.0.0.1:8000** in Chrome or Edge.

## Live Deployment (Meta WhatsApp + Twilio + Cloudflare Tunnel)

1. **Expose localhost:8000 over HTTPS** using Cloudflare Quick Tunnel:
   ```powershell
   cloudflared tunnel --url http://127.0.0.1:8000
   ```
   Copy the generated `https://<subdomain>.trycloudflare.com` URL.
2. **Configure Meta WhatsApp Cloud API (Door 2):**
   * In Meta Developer Dashboard → **WhatsApp → API Setup**, generate a fresh Access Token and update `WHATSAPP_ACCESS_TOKEN` and `WHATSAPP_PHONE_NUMBER_ID` in `.env` (note: temporary Meta tokens expire every 24 hours; use a System User token for permanent access).
   * In **Configuration / Step 2: Production setup → Webhooks**, set:
     * **Callback URL:** `https://<subdomain>.trycloudflare.com/api/webhooks/whatsapp`
     * **Verify Token:** value of `WHATSAPP_VERIFY_TOKEN` in `.env` (default `farmer-helpline-verify-2026`)
   * Subscribe to the `messages` webhook field, verify your app is subscribed to the WABA (`POST /<WABA_ID>/subscribed_apps`), and ensure your test recipient phone number is verified under **Step 1: Try it out**.
3. **Configure Twilio Voice IVR (Door 1, Optional):**
   * Add `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, and `TWILIO_PHONE_NUMBER` to `.env`.
   * Set the Twilio phone number's **A Call Comes In** webhook (`POST`) to `https://<subdomain>.trycloudflare.com/api/webhooks/twilio/voice`.
4. **Enable Live Gemini AI & Official Agmarknet Market Prices (Optional):**
   * Add `GEMINI_API_KEY` from Google AI Studio to `.env` for live multilingual Gemini AI & plant photo vision.
   * Add a free `DATA_GOV_API_KEY` from [data.gov.in](https://data.gov.in) to `.env` for live official Agmarknet daily mandi prices (without it, the bot explicitly refuses to present static/estimated prices as live rates).
   * Live weather via **Open-Meteo Forecast + Geocoding** works out-of-the-box with zero API keys for all Tamil Nadu districts and towns (e.g. `weather in thenkasi`).

## Run Tests

```powershell
.\.venv\Scripts\pytest -v
```
