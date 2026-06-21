# 🧠 AI Customer Intelligence Platform

**An agentic AI system that turns raw customer data into ranked, actionable business insights — autonomously.**

Most analytics dashboards show you *what happened*. This platform is built to show you *what to do next* — by running a pipeline of specialized AI agents that clean data, segment customers, predict behavior, and generate strategic recommendations with zero manual SQL or spreadsheet wrangling.

<p>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Backend-009688?style=flat&logo=fastapi&logoColor=white">
  <img alt="Next.js" src="https://img.shields.io/badge/Next.js-Frontend-000000?style=flat&logo=nextdotjs&logoColor=white">
  <img alt="MySQL" src="https://img.shields.io/badge/MySQL-Database-4479A1?style=flat&logo=mysql&logoColor=white">
  <img alt="LangChain" src="https://img.shields.io/badge/LangChain%20%2F%20CrewAI-Agents-1C3C3C?style=flat">
  <img alt="TailwindCSS" src="https://img.shields.io/badge/TailwindCSS-Styling-38B2AC?style=flat&logo=tailwindcss&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green.svg">
  <img alt="Status" src="https://img.shields.io/badge/Status-Active%20Development-yellow.svg">
</p>

---

## 📌 Table of Contents

- [Why This Project](#-why-this-project)
- [Key Features](#-key-features)
- [The AI Agent Pipeline](#-the-ai-agent-pipeline)
- [Tech Stack](#-tech-stack)
- [Architecture](#-architecture)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [API Reference](#-api-reference)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)
- [License](#-license)
- [Author](#-author)

---

## 🎯 Why This Project

Businesses sit on mountains of customer data — demographics, purchase history, behavioral logs — but most teams only ever surface 5–10 broad, obvious segments ("high spenders," "new users") because deeper analysis takes analysts and data scientists too long to do by hand.

**AI Customer Intelligence Platform** is designed to close that gap by handing the heavy lifting to a coordinated team of AI agents:

- 🧹 **Clean** messy, inconsistent customer datasets automatically
- 🧩 **Segment** customers into meaningful, non-obvious groups
- 🔮 **Predict** future behavior (churn, repeat purchase, lifetime value)
- 💡 **Generate insights** in plain language, not just charts
- 📈 **Recommend strategy** — concrete next actions a business can act on the same day

The goal: compress what normally takes an analytics team days into a single automated pipeline, end-to-end — from CSV upload to boardroom-ready recommendation.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🔐 **Secure Auth** | JWT-based signup/login flow protecting all dataset and analysis endpoints |
| 📂 **Dataset Management** | Upload, store, and track customer datasets through a dedicated service layer |
| 🤖 **Multi-Agent Analysis Pipeline** | A `agent_service` orchestrator chains five specialized agents to run a full analysis job |
| 📊 **Insights Dashboard** | A Next.js dashboard surfacing predictions and insights with interactive charts (Recharts) |
| ⚙️ **Job-Based Architecture** | Long-running analysis jobs are tracked asynchronously via `analysis_jobs`, so the UI never blocks |
| 🧱 **Clean Service Separation** | Backend split into independent services (`auth`, `dataset`, `analytics`, `insights`, `agent`) for maintainability and scale |

---

## 🤖 The AI Agent Pipeline

The core of the platform is its agent orchestration layer, built on **LangChain / CrewAI**, where each agent owns one responsibility in the analysis lifecycle:

```
  Raw Dataset
      │
      ▼
┌─────────────────────┐
│ Data Cleaning Agent  │  → normalizes, dedupes, and validates customer records
└─────────────────────┘
      │
      ▼
┌─────────────────────┐
│ Segmentation Agent   │  → groups customers into behavioral / value-based segments
└─────────────────────┘
      │
      ▼
┌──────────────────────┐
│ Prediction Agent      │  → forecasts churn risk, LTV, and future behavior per segment
└──────────────────────┘
      │
      ▼
┌────────────────────────────┐
│ Insight Generation Agent    │  → translates patterns into plain-language insights
└────────────────────────────┘
      │
      ▼
┌──────────────────────────────────┐
│ Strategy Recommendation Agent     │  → outputs ranked, actionable business recommendations
└──────────────────────────────────┘
      │
      ▼
  Insights & Predictions surfaced on the Dashboard
```

Each agent is implemented as its own module under `agents/`, making it straightforward to swap in better prompts, models, or even entirely new agents (e.g., a future *Anomaly Detection Agent*) without touching the rest of the pipeline.

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js (App Router), TypeScript, Tailwind CSS, Recharts |
| **Backend** | Python, FastAPI, Pydantic |
| **AI / Agents** | LangChain, CrewAI |
| **Database** | MySQL |
| **Auth** | JWT-based session handling |
| **Config & Logging** | Centralized `core/config.py` (Pydantic settings) and `core/logging.py` |

---

## 🏗 Architecture

```
┌──────────────────────────┐
│   Next.js Frontend        │   Landing • Auth • Dashboard (Datasets / Insights / Predictions)
└────────────┬─────────────┘
             │ REST
┌────────────▼─────────────┐
│   FastAPI Backend          │
│  ┌───────────────────┐    │
│  │ auth_service        │   │  POST /auth/signup, /auth/login
│  ├───────────────────┤    │
│  │ dataset_service      │   │  POST /datasets/upload, GET /datasets
│  ├───────────────────┤    │
│  │ analytics_service    │   │  POST /analysis/run, GET /analysis/status
│  ├───────────────────┤    │
│  │ insights_service     │   │  GET /insights
│  ├───────────────────┤    │
│  │ agent_service         │──┼──► orchestrates the 5-agent pipeline
│  └───────────────────┘    │
└────────────┬─────────────┘
             │
┌────────────▼─────────────┐
│   MySQL Database           │  users • datasets • customer_records •
│                            │  segments • predictions • insights • analysis_jobs
└───────────────────────────┘
```

---

## 📁 Project Structure

```
AI_Customer_Intelligence/
├── core/
│   ├── config.py              # Settings & env validation (Pydantic)
│   └── logging.py             # Centralized logging
│
├── database/
│   └── schema.sql             # MySQL schema (users, datasets, customer_records,
│                               # segments, predictions, insights, analysis_jobs)
│
├── backend/
│   ├── main.py                 # FastAPI entrypoint, route registration
│   ├── auth_service.py         # Signup / login
│   ├── dataset_service.py      # Dataset upload & retrieval
│   ├── analytics_service.py    # Trigger & track analysis jobs
│   ├── insights_service.py     # Serve generated insights
│   └── agent_service.py        # Orchestrates the AI agent pipeline
│
├── agents/
│   ├── data_cleaning_agent.py
│   ├── segmentation_agent.py
│   ├── prediction_agent.py
│   ├── insight_generation_agent.py
│   └── strategy_recommendation_agent.py
│
└── frontend/
    ├── package.json
    └── app/
        ├── page.tsx                       # Landing page
        ├── layout.tsx                     # Root layout
        ├── signup/page.tsx
        ├── login/page.tsx
        └── dashboard/
            ├── layout.tsx
            ├── datasets/page.tsx
            ├── insights/page.tsx
            └── predictions/page.tsx
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+
- MySQL 8+

### 1. Clone the repo
```bash
git clone (https://github.com/Isha2577/Customer_Intelligence_AI.git)
cd AI-Customer-Intelligence-Platform
```

### 2. Backend setup
```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configure environment variables (DB URL, JWT secret, etc.)
cp .env.example .env

# Apply the database schema
mysql -u <user> -p <database_name> < ../database/schema.sql

# Run the API
uvicorn main:app --reload
```

### 3. Frontend setup
```bash
cd frontend
npm install
npm run dev
```

The app will be available at `http://localhost:3000`, with the API served at `http://localhost:8000`.

---

## 📡 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/signup` | Create a new user account |
| `POST` | `/auth/login` | Authenticate and receive a JWT |
| `POST` | `/datasets/upload` | Upload a customer dataset |
| `GET` | `/datasets` | List uploaded datasets |
| `POST` | `/analysis/run` | Kick off the AI agent analysis pipeline on a dataset |
| `GET` | `/analysis/status` | Poll the status of a running analysis job |
| `GET` | `/insights` | Retrieve generated insights & recommendations |

> Full request/response schemas live in the FastAPI auto-generated docs at `/docs` once the backend is running.

---

## 🗺 Roadmap

- [x] Service-separated backend skeleton (auth, datasets, analytics, insights, agents)
- [x] Five-agent analysis pipeline scaffold
- [x] Next.js dashboard shell (datasets, insights, predictions views)
- [ ] Wire up real model logic inside each agent (clustering, churn/LTV prediction, NLG insights)
- [ ] Persist and visualize segment/prediction history over time
- [ ] CRM export integrations (e.g., Salesforce, HubSpot) for activating discovered segments
- [ ] Role-based access control & multi-user workspaces
- [ ] Deploy pipeline (Docker + CI/CD)

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome.

1. Fork the project
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

---

## 👤 Author
Built as a major project exploring agentic AI applied to customer analytics.

Feel free to connect, raise issues, or suggest features via GitHub Issues.

⭐ If you find this project interesting, consider giving it a star!

Built as a major project exploring agentic AI applied to customer analytics.

Feel free to connect, raise issues, or suggest features via GitHub Issues.

⭐ If you find this project interesting, consider giving it a star!
