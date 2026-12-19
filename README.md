# Regime Lens: AI Market Regime Analyzer

> A weather forecast for the stock market. Regime Lens reads a stock's recent price behaviour and tells you, in plain English, whether it is in a **Calm**, **In-between** or **Turbulent** mood, then checks that answer against real prices from Yahoo Finance.

Built as a university entrepreneurship and AI project. It combines a deep-learning model trained in Google Colab, a multi-agent Python backend and a React website.

> **Disclaimer:** This project is for education only. It explains market conditions and is **not investment advice**.

---

## Table of contents

1. [What the project does](#what-the-project-does)
2. [How it works](#how-it-works)
3. [The four agents](#the-four-agents)
4. [Tech stack](#tech-stack)
5. [Project structure](#project-structure)
6. [Getting started](#getting-started)
7. [API reference](#api-reference)
8. [Testing](#testing)
9. [Troubleshooting](#troubleshooting)
10. [Limitations](#limitations)
11. [Business model](#business-model)
12. [Roadmap](#roadmap)
13. [Authors](#authors)

---

## What the project does

| Feature | Description |
| --- | --- |
| **Welcome page, sign up and log in** | The site opens with a welcome page. Visitors create a free account or log in to enter. Accounts are a demo feature stored in the visitor's own browser (see [Limitations](#limitations)). A confirmation box appears before logging out. |
| **Mood diagnosis** | Choose a stock and a day (today, or any past date). The AI labels it Calm, In-between or Turbulent and shows how confident it is. |
| **Soft labels** | Instead of one hard label, the AI splits its belief, for example 78% Turbulent, 15% In-between, 7% Calm (Fuzzy C-Means). |
| **Stock selector** | A dropdown of all 104 stocks, grouped by sector, showing the ticker and full company name. |
| **Real-market validation** | The Technical Agent downloads prices with `yfinance` and checks RSI-14, MACD, ATR, Bollinger width, volatility and drawdown. |
| **Forecast vs reality** | For stored dates, the AI's 5-day forecast is shown next to what really happened. |
| **Plain-English explanations** | Each agent explains its work in simple words. The **EXPLAIN** button asks a Groq-hosted language model for a beginner-friendly write-up. |
| **Market screener** | Filter stocks by mood and confidence, and sort by confidence, expected volatility or expected return. |
| **Today's market bar** | Live S&P 500, Nasdaq and VIX from Yahoo Finance. |
| **Downloadable reports** | Export any diagnosis as a **PDF** or **Word** document. |
| **AI models section** | Plain-English cards describing every model used and its job. |
| **Glossary** | Every technical term on the page is explained simply. |
| **Reviews** | Visitors give a star rating and write their experience. Saved to `backend/data/reviews.json`. |
| **Contact us** | Email and WhatsApp links for the project team. |

---

## How it works

```mermaid
flowchart LR
    A[Historical prices<br/>104 S&P 500 stocks] --> B[Colab: 7 features<br/>and 30-day windows]
    B --> C[Attention-BiLSTM<br/>autoencoder]
    C --> D[PCA + Fuzzy C-Means<br/>3 market moods]
    D --> E[(analyzed_stock_regimes.csv<br/>stock_ai_artifacts.pkl)]
    E --> F[FastAPI backend<br/>4 agents]
    G[Yahoo Finance<br/>live prices] --> F
    F --> H[React website]
    F --> I[PDF and Word reports]
    F --> J[Groq language model<br/>explanations]
```

### Part 1: Model training (done once in Google Colab)

1. Daily prices for **104 S&P 500 stocks** (about 2014 to April 2025) are loaded.
2. Seven behaviours are measured per day: daily return, trading-volume change, high-low price range, 5-day momentum, autocorrelation, volatility clustering and the volume-return relationship.
3. History is cut into **58,656 overlapping 30-day windows**.
4. An **Attention-BiLSTM autoencoder** compresses every window into a 24-number "fingerprint". Attention weights show which days mattered. A forecast head also predicts the next 5-day return and volatility.
5. **PCA** (3 components) reduces the fingerprints, then **Fuzzy C-Means** (3 clusters, fuzzifier m = 1.4) groups them into three moods with soft memberships.
6. Two files are exported: `analyzed_stock_regimes.csv` and `stock_ai_artifacts.pkl`.

The final Colab run reported a Fuzzy Partition Coefficient of about 0.73 and a silhouette score of about 0.23. Because the moods are found by clustering, there is no single "accuracy" percentage. The backend can measure forecast quality from the results file (`/api/model-card`).

| Mood | Share of history | Average daily swing |
| --- | --- | --- |
| Calm | ~35% | ~1.1% |
| In-between | ~33% | ~1.3% |
| Turbulent | ~33% | ~1.4% |

The moods are named by their average volatility rank, so treat the labels as relative, not absolute.

### Part 2: The website (every request)

1. The visitor logs in, then picks a stock and a day.
2. The FastAPI backend finds the answer:
   - **Dates up to April 2025:** the neural network's own stored result from the CSV (mood, confidence, forecast vs real outcome, change from the previous window).
   - **Today or later dates:** a **live estimate**. The last 5 days of price swings from Yahoo Finance are ranked against that stock's own history and converted into fuzzy memberships.
3. The four agents run in order and the page shows each agent's findings.

---

## The four agents

| # | Plain name (technical name) | What it does |
| --- | --- | --- |
| 1 | **Mood Finder** (Regime Agent) | Looks up the mood and the AI's confidence, and profiles the cluster (typical volatility, number of periods). |
| 2 | **Price Checker** (Technical Agent) | Downloads real prices with `yfinance` and computes RSI-14, MACD (12, 26, 9), ATR-14, Bollinger width, 5-day and 30-day volatility and maximum drawdown. Checks whether the stock's daily volatility fits the mood. |
| 3 | **Plain-English Writer** (Explanation Agent) | Turns the numbers into simple sentences and builds the prompt for the language model. |
| 4 | **Final Judge** (Synthesis Agent) | Compares the AI with live prices and sets the final confidence. |

**Final confidence** = the AI's average confidence for the mood x an agreement score (0.8 if live prices fit the mood, 0.3 if they do not).

---

## Tech stack

| Layer | Tools |
| --- | --- |
| Model training | Python, PyTorch, scikit-learn, scikit-fuzzy, pandas, Google Colab |
| Backend | Python 3.11, FastAPI, Uvicorn, pandas, NumPy, yfinance, Groq SDK, ReportLab, python-docx, Matplotlib |
| Frontend | React 18, Vite, Recharts, react-markdown |
| Prototype (optional) | Streamlit, Plotly, Seaborn |

---

## Project structure

```
regime-lens-entrepreneurship_project-/
├── README.md
├── .gitignore
├── notebooks/                 (optional) Colab training notebook
├── backend/
│   ├── main.py                FastAPI app and API endpoints
│   ├── report.py              PDF and Word report builder
│   ├── test_api.py            End-to-end API test script
│   ├── app.py                 Original Streamlit prototype (optional)
│   ├── requirements.txt
│   ├── .env.example           Template for your API key
│   ├── agents/                Regime, Technical, Explanation and Synthesis agents
│   ├── utils/                 Data loader and chart helpers
│   └── data/
│       ├── analyzed_stock_regimes.csv   One row per 30-day window
│       ├── stock_ai_artifacts.pkl       PCA, scaler, fuzzy centres, model settings
│       └── reviews.json                 Created at runtime (not committed)
└── frontend/
    ├── package.json
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── App.jsx            The whole website
        ├── main.jsx           Starts the app
        ├── styles.css
        └── image1.png ... image4.png    Background images
```

---

## Getting started

### Prerequisites

- **Python 3.11** or newer
- **Node.js** (LTS) from [nodejs.org](https://nodejs.org)
- **Git**
- A free **Groq API key** from [console.groq.com](https://console.groq.com) (needed only for the EXPLAIN button)

### 1. Clone the repository

```bash
git clone https://github.com/bushradev01/regime-lens-entrepreneurship_project-.git
cd regime-lens-entrepreneurship_project-
```

### 2. Set up the backend

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
cd backend
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
cd backend
pip install -r requirements.txt
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process Bypass` first.

### 3. Add your API key

Copy `backend/.env.example` to `backend/.env` and put your key inside:

```
GROK_API_KEY=your_groq_api_key_here
```

The `.env` file is ignored by Git and must never be committed. Without a key everything works except the EXPLAIN button.

### 4. Start the backend

```powershell
cd backend
uvicorn main:app --reload --port 8000
```

Open <http://localhost:8000/docs> to see and try every endpoint.

### 5. Start the frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the address Vite prints, normally <http://localhost:5173>.

### 6. Use it

1. On the welcome page, choose **Create a free account** (or **Log in** if you already made one).
2. Choose **Today (live)** or **Pick a date**.
3. Choose a stock from the grouped list of 104.
4. Press **Diagnose the market mood**.
5. Press **EXPLAIN** for a simple-words explanation, or download the **PDF / Word** report.

### Environment variables

| Variable | Required | Description |
| --- | --- | --- |
| `GROK_API_KEY` (or `GROQ_API_KEY`) | For EXPLAIN | Your Groq API key |
| `GROQ_MODEL` | No | Override the language model (default `openai/gpt-oss-20b`) |

---

## API reference

All endpoints are served under `http://localhost:8000/api`.

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/health` | Backend status, number of windows and moods |
| GET | `/overview` | Mood summaries, scatter sample and stock list |
| GET | `/timeline?ticker=AAPL` | Mood history for one stock |
| GET | `/diagnose?ticker=AAPL&date=2020-03-16` | Full four-agent diagnosis. Leave `date` empty for today |
| GET | `/market-today` | S&P 500, Nasdaq and VIX snapshot (Yahoo Finance) |
| GET | `/screener?regime=ALL&min_conf=0.5&sort=conf` | Screener table and mood profiles |
| GET | `/model-card` | Forecast-quality scores measured from the results file |
| POST | `/explain` | Language-model explanation for a diagnosis (`{"ticker": "AAPL", "date": null}`) |
| POST | `/report` | PDF or Word report (`{"ticker": "AAPL", "format": "pdf"}`) |
| GET | `/reviews` | Average rating, star breakdown and latest reviews |
| POST | `/reviews` | Add a review (`{"rating": 5, "text": "Great", "name": "Sara"}`) |

---

## Testing

With the backend running, open a second terminal:

```powershell
cd backend
python test_api.py
```

The script runs 15 checks covering the four agents, live Yahoo Finance prices, today's market, the screener, the Groq explanation and both report formats. `PASS` means it works, `WARN` means an outside service (Yahoo or Groq) did not answer, and `FAIL` needs fixing.

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Blank white page | `frontend/src/main.jsx` must import `App` and render `<App />`. Press F12 and read the Console for the exact error. |
| Build error about `./image1.png` | The four background images must be in `frontend/src/` with exactly these names. |
| "No market data returned by yfinance" | Upgrade it: `python -m pip install --upgrade yfinance`. Check your internet connection. |
| Website shows another project | Another app may be using port 5173. Use the address Vite prints, or run `npm run dev -- --port 5180`. |
| `Could not load artifacts pickle: No module named 'torch'` | Harmless. The website only needs the CSV. |
| Backend cannot find the data files | Run `uvicorn` from inside the `backend` folder. |
| EXPLAIN says the model does not exist | Set `GROQ_MODEL` in `.env` to a model currently offered by Groq. |
| "Can't reach the backend" on the website | Start the backend first (step 4). |
| Forgot your demo password | Accounts live in your browser. Create a new account with a different email, or clear the site data for `localhost`. |

---

## Limitations

- **Live estimates are not the neural network.** The deep-learning model runs in Colab. For today's date the website uses a volatility-rank estimate and says so on screen.
- **Stored memberships are partly estimated.** The export saved only each window's top confidence, so the split across the other two moods is estimated.
- **Mood names are relative.** The three groups differ modestly in average volatility (about 1.1% to 1.4% a day).
- **The agreement test is a simple rule** using fixed daily-volatility bands, not something the AI learned.
- **Login is a demo.** Names, emails and hashed passwords are kept only in the visitor's browser storage. Nothing is sent to the server, there is no password reset, and it is not production-grade security. A real launch would need server-side accounts.
- Stored results end in April 2025. Later dates use the live estimate.
- Plan names, prices and the "3 checks per day" wording are a proposal and are **not enforced** in code. The student model playground is planned and not built yet.
- Most covered stocks are US companies. Adding PSX stocks is on the roadmap.

---

## Business model

Regime Lens is designed as a freemium product for first-time investors, independent advisors and finance educators.

| Plan | Price (proposed, Pakistan) | Includes |
| --- | --- | --- |
| Explorer | Free, forever | 3 market checks per day, core stocks, plain-English summaries, basic market mood |
| Investor | Rs. 700 / month | Higher daily limits, more tracked stocks, detailed explanations, basic downloadable reports, limited mood alerts |
| Advisor | Rs. 3,500 / month | Higher analysis limits, client-ready reports, advanced stock comparisons, downloadable reports, priority email support |
| Institution | Rs. 60,000 / year (pilot price) | University or organization access, educational demonstrations, multiple user accounts, basic institutional reports, dedicated onboarding, and a **model playground** (coming soon) where computer science and related students can test our LSTM and other backend models for study |

---

## Roadmap

- Attention chart showing which of the 30 days drove each classification
- Feature-versus-cluster-centre comparison for every stock
- Alerts when a stock's mood changes
- Whole-portfolio mood view
- Server-side user accounts and enforced plan limits
- Pakistan Stock Exchange (PSX) stocks
- Student model playground for universities
- Mobile app and advisor dashboard

---

## Authors

Created by **Abiha Nadeem**, **Bushra Ashraf Bhatti** and **Khadija Malik** as an entrepreneurship project (BSE, 7th semester), submitted to Ms. Farah.

Contact: regimelens@gmail.com | www.regimelens.pk
