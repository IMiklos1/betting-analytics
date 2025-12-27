# ⚽ Betting Analytics Platform

> A quantitative sports betting analytics platform combining statistical modeling, backtesting, and real-time visualization to identify value bets across multiple football leagues.

[![Python](https://img.shields.io/badge/Python-3.x-blue.svg)](https://www.python.org/)
[![Next.js](https://img.shields.io/badge/Next.js-16.1-black.svg)](https://nextjs.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-316192.svg)](https://www.postgresql.org/)
[![Prisma](https://img.shields.io/badge/Prisma-ORM-2D3748.svg)](https://www.prisma.io/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Architecture](#️-architecture)
- [Data Models](#-data-models)
- [Strategy Implementations](#-strategy-implementations)
- [Data Pipeline](#-data-pipeline)
- [Dashboard Features](#-dashboard-features)
- [Setup & Usage](#️-setup--usage)
- [Mathematical Foundation](#-mathematical-foundation)
- [Project Structure](#-project-structure)
- [Key Features](#-key-features)
- [Development Tools](#-development-tools)
- [Future Enhancements](#-future-enhancements)
- [Disclaimer](#️-disclaimer)

---

## 🎯 Overview

This platform combines quantitative analysis with sports betting principles to identify value opportunities in football markets. By leveraging Poisson distribution models, rolling window analysis, and adaptive risk management, it provides a data-driven approach to sports betting analytics.

**Key Capabilities:**
- 📊 Multi-strategy backtesting framework
- 🔮 Real-time prediction generation for upcoming matches
- 📈 Performance tracking across multiple leagues
- 💰 Bankroll simulation and P/L visualization
- 🛡️ Adaptive circuit breakers for risk management

---

## 🏗️ Architecture

The platform consists of two tightly integrated components:

### 1. **Data Engine** (Python)
Statistical modeling and backtesting engine that analyzes historical football data using Poisson distribution and value betting principles.

**Core Technologies:**
- 🐍 Python 3.x
- 📊 SQLAlchemy (ORM)
- 🐘 PostgreSQL (Database)
- ⚽ Football API Sports (Data Source)
- 📦 Python dotenv (Configuration)

### 2. **Dashboard** (Next.js)
Real-time analytics dashboard displaying betting performance, league analysis, and bankroll simulation.

**Core Technologies:**
- ⚛️ Next.js 16.1 (React 19, Turbopack)
- 🔷 Prisma (Database ORM)
- 🎨 TailwindCSS 4.0
- 📘 TypeScript
- 🔤 Geist Font Family

---

## 📊 Data Models

The system tracks three core entities with rich metadata:

### 🏟️ Teams
- Team name and unique API reference ID
- Historical performance metrics
- Attack and defense strength coefficients
- League affiliation

### ⚽ Matches
- Match metadata (home/away teams, league, datetime)
- Full-time and half-time scores
- Advanced statistics (shots, shots on target, corners)
- Betting odds from multiple bookmakers (stored as JSONB)
- Match status (`NS` = Not Started, `FT` = Full Time, `LIVE`, etc.)
- API fixture ID for tracking

### 🎯 Tips (Predictions)
- Associated match and strategy reference
- Market type (1X2, Over/Under 2.5 Goals)
- Selection (Home, Draw, Away, Over, Under)
- Model-calculated probability
- Betting odds offered
- Result tracking (`WON`/`LOST`/`PENDING`)
- Timestamp for chronological analysis
- League identifier for segmented performance

---

## 🧠 Strategy Implementations

The data engine implements seven betting strategies with increasing sophistication:

### 1. 📈 Basic Poisson Model
**File:** `strategy_poisson.py`

Classic statistical approach using Poisson distribution to predict goal probabilities based on team strengths.

**Formula:**
```
Attack Strength = (Team Goals Scored Avg) / (League Goals Scored Avg)
Defense Strength = (Team Goals Conceded Avg) / (League Goals Conceded Avg)
Expected Goals (xG) = Attack Strength × Opponent Defense Strength × League Average
```

### 2. 🔄 Rolling Window Strategy
**File:** `strategy_rolling.py`

Simulates real-time betting by building predictions chronologically, preventing look-ahead bias.

**Key Features:**
- ✅ Minimum games threshold (5) before betting eligibility
- 📚 Progressive learning from historical data only
- 🎯 League-specific averages that update dynamically
- ⏰ Chronological processing of matches

### 3. ⚽ Multi-Market Goals Strategy
**File:** `strategy_goals.py`

Focuses exclusively on Over/Under 2.5 goals markets with sophisticated value edge detection.

**Configuration:**
- `MIN_EDGE = 0.05` (5% probability advantage required)
- `MIN_ODDS = 1.80` (minimum acceptable payout)
- `MAX_ODDS = 4.00` (maximum risk threshold)
- 🌍 Multi-league support with isolated statistics

### 4. 🚀 Advanced Rolling Strategy
**File:** `strategy_rolling_advanced.py`

Enhanced rolling window with value betting principles and future match prediction.

**Improvements:**
- 💰 Value edge calculation: `True Probability - Implied Probability (1/Odds)`
- 🔮 Processes both historical and upcoming matches (`status='NS'`)
- ⚙️ Configurable odds range (1.80 - 4.00)
- 📊 Both 1X2 and Goals markets supported

### 5. 🏆 Champion Strategy
**File:** `strategy_champion.py`

Contrarian approach focusing on high-value, high-confidence betting opportunities.

**Parameters:**
- `MIN_ODDS = 2.10` (targets value opportunities only)
- `MIN_EDGE = 0.15` (15% probability advantage required)
- 🎲 1X2 market only (Home/Draw/Away)
- 🎯 Quality over quantity philosophy

### 6. 🧠 Dynamic Hedge Fund Strategy
**File:** `strategy_dynamic.py`

Implements adaptive bankroll management with per-league circuit breakers.

**Innovation:**
- 📊 Rolling window performance tracking (last 10 bets per league)
- 🛑 **Circuit breaker:** stops betting if league win rate < 40%
- 📈 League-specific trend analysis prevents cross-contamination
- 💼 Real-time risk management mimicking quantitative funds
- 🔄 Automatic recovery when performance improves

### 7. 🔬 Hyperparameter Optimizer
**File:** `optimize.py`

Grid search framework testing 27 strategy configurations to identify optimal parameters.

**Search Space:**
- Odds thresholds: `[1.50, 1.80, 2.10]`
- Edge requirements: `[0.05, 0.10, 0.15]`
- Markets: `["GOALS", "WINNER"]`
- **Output:** Best configuration by ROI and win rate

---

## 🔄 Data Pipeline

### 📥 Data Acquisition
**File:** `fetch_fixtures.py`

Fetches historical and upcoming matches from Football API Sports with comprehensive metadata.

```python
LEAGUE_ID = 39  # Premier League
SEASON = 2023   # 2023-2024 Season
```

**Stores:**
- ✅ Match results with full-time and half-time scores
- 👥 Team information and API references
- 💰 Betting odds from multiple bookmakers
- 📊 Advanced match statistics (shots, corners, possession)
- 🔄 Updates existing matches with live data

### 🗄️ Database Setup
**Files:** `database.py`, `models.py`

- SQLAlchemy ORM with PostgreSQL backend
- JSONB columns for flexible statistics storage
- Foreign key relationships (Teams ↔ Matches ↔ Tips)
- Database session management with connection pooling

### 📂 CSV Import
**File:** `import_csv.py`

Bulk historical data import with intelligent team name normalization and duplicate handling.

### 🔍 Audit & Maintenance Tools

**File:** `audit_leagues.py`
- Analyzes league data completeness
- Identifies missing odds or statistics
- Reports data quality metrics

**File:** `check_teams.py`
- Validates team references across matches
- Detects orphaned records
- Ensures referential integrity

**File:** `reset_tips.py`
- Clears prediction history for re-backtesting
- Preserves match and team data
- Enables clean strategy comparisons

---

## 📈 Dashboard Features

The Next.js dashboard provides real-time analytics across four main sections:

### 1. 💼 Performance Summary
- **Total P/L** with color-coded visualization (green/red)
- **Active leagues count** from database
- **Total bets placed** across all strategies
- **Average ROI** calculation

### 2. 📊 League Performance Matrix
Dynamic table with per-league breakdown:

| Metric | Description |
|--------|-------------|
| 🎯 **Bet Count** | Total predictions per league |
| 📈 **Win Rate** | Percentage of successful bets |
| 💹 **ROI** | Return on Investment (%) |
| 💰 **Net Profit** | Cumulative P/L |
| 🏷️ **Status Badge** | 🔥 HOT (ROI > 10%), STABLE, ❄️ COLD (ROI < 0%) |

### 3. 📜 Bet History Timeline
Chronological display with rich match context:

- ⚽ Match details (teams, league, date)
- 📊 Visual momentum bars (shots comparison)
- 🎯 Score indicators with result
- 💰 Odds and probability display
- ✅ Result status (Won/Lost/Pending)
- 🔮 Predictions for upcoming matches

### 4. 💰 Bankroll Simulation
Calculates theoretical P/L with configurable parameters:

- **Starting bankroll:** $1,000 (default)
- **Fixed bet size:** $50 per bet
- **Decimal odds** from bookmakers
- **Compound growth** visualization option

---

## 🛠️ Setup & Usage

### 📋 Prerequisites
- Python 3.8+
- Node.js 18+
- PostgreSQL 14+
- Football API Sports account

### 📝 Environment Configuration

Create `.env` in project root:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/betting_analytics

# API Keys
FOOTBALL_API_KEY=your_api_key_here
FOOTBALL_API_HOST=v3.football.api-sports.io
```

### 🐍 Data Engine Setup

```bash
cd data-engine

# Install dependencies
pip install sqlalchemy psycopg2-binary requests python-dotenv

# Initialize database schema
python database.py

# Fetch historical data
python fetch_fixtures.py

# Run backtests
python strategy_rolling_advanced.py

# Find optimal parameters
python optimize.py

# Generate profit report
python strategy_profit.py
```

### ⚛️ Dashboard Setup

```bash
cd dashboard

# Install dependencies
npm install

# Generate Prisma client
npx prisma generate

# Run database migrations (if schema changed)
npx prisma db push

# Start development server
npm run dev
```

Access dashboard at **http://localhost:3000**

### 🚀 Production Build

```bash
cd dashboard

# Build for production
npm run build

# Start production server
npm start
```

---

## 🧮 Mathematical Foundation

### 📊 Poisson Probability Distribution

```
P(X = k) = (e^(-λ) × λ^k) / k!
```

**Where:**
- `λ` = expected goals (xG)
- `k` = actual goals scored
- `e` = Euler's number (≈2.71828)

**Application:** Models goal-scoring as independent events with constant average rate.

### 💰 Value Betting Principle

```
Expected Value (EV) = (True Probability × Decimal Odds) - 1
```

**Decision Rule:** Bet if `True Probability > Implied Probability (1 / Odds)`

**Example:**
- Model predicts Home win: 55%
- Bookmaker odds: 2.00 (implies 50%)
- Edge: 5% → **BET**

### 📈 Kelly Criterion (Conceptual)

While not explicitly implemented, the dynamic strategy's circuit breaker approximates optimal bet sizing by:
- Halting bets during losing streaks
- Resuming when edge is restored
- Preventing ruin through drawdown limits

---

## 📁 Project Structure

```
betting-analytics/
├── data-engine/              # Python backtesting engine
│   ├── models.py             # SQLAlchemy database models
│   ├── database.py           # Database connection & session
│   ├── fetch_fixtures.py     # API data fetching
│   ├── import_csv.py         # Bulk data import
│   ├── strategy_poisson.py   # Basic Poisson model
│   ├── strategy_rolling.py   # Rolling window strategy
│   ├── strategy_goals.py     # Goals-focused strategy
│   ├── strategy_rolling_advanced.py  # Advanced rolling
│   ├── strategy_champion.py  # High-value contrarian
│   ├── strategy_dynamic.py   # Adaptive with circuit breakers
│   ├── strategy_profit.py    # P/L reporting
│   ├── optimize.py           # Hyperparameter tuning
│   ├── backtest.py           # Backtesting framework
│   ├── audit_leagues.py      # Data quality checks
│   ├── check_teams.py        # Team validation
│   ├── reset_tips.py         # Clear predictions
│   ├── main.py               # Entry point
│   └── scrapers/             # Additional data sources
├── dashboard/                # Next.js frontend
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx      # Main dashboard page
│   │   │   ├── layout.tsx    # Root layout with metadata
│   │   │   └── globals.css   # TailwindCSS styles
│   │   └── lib/
│   │       └── prisma.ts     # Prisma client singleton
│   ├── prisma/
│   │   └── schema.prisma     # Database schema definition
│   ├── public/               # Static assets
│   ├── package.json          # Dependencies
│   ├── next.config.ts        # Next.js configuration
│   ├── tsconfig.json         # TypeScript config
│   └── tailwind.config.js    # Tailwind configuration
├── .env                      # Environment variables
├── .gitignore
└── README.md                 # This file
```

---

## 🔍 Key Features

### 🚫 Anti-Lookahead Bias
Rolling strategies process matches **chronologically**, ensuring predictions use only historically available data. This prevents overfitting to future information.

### 🌍 Multi-League Support
Isolated statistics per league prevent cross-contamination of tactical styles:
- High-scoring Bundesliga vs defensive Serie A
- Separate attack/defense coefficients
- League-specific circuit breakers

### 💎 Value Detection Algorithm
Strategies only bet when:
```
True Probability - Bookmaker Implied Probability > MIN_EDGE
```
Ensures positive expected value over long-term.

### 🛡️ Adaptive Risk Management
Dynamic strategy implements **circuit breakers** per league:
- Tracks last 10 bets per league
- Stops betting if win rate < 40%
- Automatic recovery when performance improves
- Mimics quantitative hedge fund risk controls

### 📊 Comprehensive Backtesting
- Historical simulation with real bookmaker odds
- Realistic profit estimation
- Strategy comparison framework
- Configurable parameters for sensitivity analysis

### 🎯 Strategy Performance Indicators
Each strategy tracks:
- **Win Rate:** Percentage of successful predictions
- **ROI:** Return on Investment per bet
- **Profit Factor:** Gross wins / Gross losses
- **Bet Frequency:** Opportunities identified per 100 matches
- **Drawdown:** Maximum peak-to-trough decline

---

## 🔧 Development Tools

### 🧪 Testing & Validation
- `check_teams.py`: Validates team data integrity
- `audit_leagues.py`: Reports data completeness
- `backtest.py`: Framework for strategy testing

### 📊 Analysis Scripts
- `strategy_profit.py`: Generates P/L reports
- `optimize.py`: Hyperparameter grid search

### 🔄 Data Management
- `reset_tips.py`: Clear predictions for re-testing
- `fake_inject_future.py`: Test upcoming match logic
- `import_csv.py`: Bulk historical imports

---

## 🚀 Future Enhancements

**Planned Improvements:**

### 🤖 Machine Learning Integration
- XGBoost for feature-based predictions
- LSTM neural networks for time series
- Ensemble models combining Poisson + ML

### 🔴 Live Betting
- Real-time odds monitoring
- In-play betting with live statistics
- Bookmaker API integration

### 📊 Advanced Analytics
- Kelly Criterion position sizing
- Multi-timeframe analysis (H2H, form, streaks)
- Home/away split modeling
- Weather and injury data

### 🎯 Additional Markets
- Asian Handicap
- Corners and cards
- Both Teams to Score (BTTS)
- Correct Score

### 👤 Player-Level Analysis
- Expected Goals (xG) from shot data
- Player injuries and suspensions
- Starting lineup predictions

### 📈 Portfolio Management
- Multi-strategy allocation
- Correlation analysis between strategies
- Risk-adjusted returns (Sharpe ratio)

---

## ⚖️ Disclaimer

⚠️ **This is an educational project demonstrating quantitative sports analytics.**

**Important Notice:**
- Sports betting involves **financial risk**
- Past performance **does not guarantee** future results
- This software is for **research and educational purposes**
- Always bet **responsibly** and within your means
- Consult local regulations regarding sports betting legality
- No warranty or guarantee of profitability is provided

**Use at your own risk.**

---

## 🛠️ Tech Stack Summary

| Component | Technology |
|-----------|-----------|
| **Backend** | Python 3.x, SQLAlchemy, PostgreSQL |
| **Frontend** | Next.js 16.1, React 19, TypeScript |
| **Styling** | TailwindCSS 4.0, Geist Font |
| **Database ORM** | Prisma (TypeScript), SQLAlchemy (Python) |
| **Data Source** | Football API Sports |
| **Deployment** | Vercel (frontend) + Railway/Render (database) |
| **Build Tools** | Turbopack, npm, pip |

---

## 📄 License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!

**How to Contribute:**
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-strategy`)
3. Commit your changes (`git commit -m 'Add Poisson regression'`)
4. Push to the branch (`git push origin feature/amazing-strategy`)
5. Open a Pull Request

Check the [issues page](../../issues) for open tasks.

---

## 📞 Contact & Support

Made with ⚽ and 📊 by passionate sports analytics enthusiasts

**Links:**
- ⭐ [Star this repo](../../stargazers)
- 🐛 [Report Bug](../../issues)
- ✨ [Request Feature](../../issues)

---

**Happy Betting! 🎲**
