# Hyperliquid Trading Bot

Reference Python trading bot for Hyperliquid with a DevOps-friendly layout.

This repository is built for two practical use cases:
- people who want a clear starting point for a Hyperliquid bot
- DevOps and Web3 engineers who want a production-style Python service with Docker, CI, metrics, and Kubernetes examples

The bot uses the official Hyperliquid Python SDK, exposes health and metrics endpoints, and starts in safe dry-run mode by default.

## Why This Project Is Useful

You can use this repository to:
- learn how a basic signal-driven trading bot service is structured
- run a safe paper-trading bot on Hyperliquid testnet
- study how to package a Python service with Docker, Compose, Prometheus, GitHub Actions, and Kubernetes
- extend the code for your own signals, risk controls, and deployment workflows

Supported environments:
- macOS
- Linux
- Windows
- Docker Desktop

## Safety Default

The default configuration is:
- `HYPERLIQUID_ENVIRONMENT=testnet`
- `DRY_RUN=true`

That means the bot:
- fetches real market data
- calculates signals
- simulates trades locally
- does not place real orders unless you explicitly change the configuration

This repository is for education and engineering reference. It is not financial advice.

## What The Bot Does

The current strategy is intentionally simple:
- fetch the latest Hyperliquid mid price for one symbol
- store recent prices in memory
- compare a short moving average against a long moving average
- generate `buy`, `sell`, or `hold`
- simulate trades in dry-run mode
- optionally place live market orders in live mode

Current trading model:
- one symbol at a time
- long / flat only
- one open position at a time

## API Endpoints

- `GET /health`
- `GET /state`
- `GET /metrics`

Example checks:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/state
curl http://localhost:8000/metrics
```

## Quick Start For Beginners (macOS / Linux)

1. Download the repository.
2. Open a terminal in the project folder.
3. Run:

```bash
chmod +x easy_start.sh
./easy_start.sh
```

`easy_start.sh` will:
- create `.venv`
- upgrade `pip`
- install development dependencies
- copy `.env.example` to `.env` if needed
- start the bot service

After startup:
- health endpoint: `http://localhost:8000/health`
- state endpoint: `http://localhost:8000/state`
- metrics endpoint: `http://localhost:8000/metrics`

## Manual Setup

### macOS / Linux

For runtime only:

```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip3 install -r requirements.txt
python3 -m app.main
```

For local development, testing, and DevOps commands:

```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip3 install -r requirements-dev.txt
python3 -m app.main
```

### Windows PowerShell

Runtime only:

```powershell
Copy-Item .env.example .env
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m app.main
```

Development setup:

```powershell
Copy-Item .env.example .env
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements-dev.txt
py -m app.main
```

### Windows Command Prompt

Runtime only:

```cmd
copy .env.example .env
py -m venv .venv
.\.venv\Scripts\activate.bat
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m app.main
```

Development setup:

```cmd
copy .env.example .env
py -m venv .venv
.\.venv\Scripts\activate.bat
py -m pip install --upgrade pip
py -m pip install -r requirements-dev.txt
py -m app.main
```

## Docker Quick Start

1. Copy the environment file:

```bash
cp .env.example .env
```

2. Start the bot and Prometheus:

```bash
docker compose up -d --build
```

3. Check services:

```bash
docker compose ps
curl http://localhost:8000/health
```

4. Open:
- bot API: `http://localhost:8000/health`
- bot state: `http://localhost:8000/state`
- bot metrics: `http://localhost:8000/metrics`
- Prometheus UI: `http://localhost:9090`

Stop the stack:

```bash
docker compose down
```

## Environment Variables

Copy `.env.example` to `.env` and adjust values only if needed:

```env
HYPERLIQUID_ENVIRONMENT=testnet
DRY_RUN=true
ACCOUNT_ADDRESS=
SECRET_KEY=
API_HOST=0.0.0.0
API_PORT=8000
LOG_LEVEL=INFO
CONFIG_PATH=config/bot_config.json
DATA_PATH=data/trade_events.jsonl
REQUEST_TIMEOUT_SECONDS=10
```

Meaning of each value:
- `HYPERLIQUID_ENVIRONMENT`: `testnet` or `mainnet`
- `DRY_RUN`: `true` for simulation, `false` for live order execution
- `ACCOUNT_ADDRESS`: main Hyperliquid account address
- `SECRET_KEY`: signing private key for live mode
- `API_HOST`: HTTP bind host
- `API_PORT`: FastAPI port
- `LOG_LEVEL`: logging level such as `INFO` or `DEBUG`
- `CONFIG_PATH`: strategy config file path
- `DATA_PATH`: trade journal output path
- `REQUEST_TIMEOUT_SECONDS`: SDK request timeout

Important wallet note:
- if you use an API wallet, `SECRET_KEY` must be the API wallet private key
- if you use an API wallet, `ACCOUNT_ADDRESS` must be the main wallet address

## Strategy Configuration

Main strategy values live in [config/bot_config.json](config/bot_config.json).

Current file:

```json
{
  "symbol": "ETH",
  "poll_interval_seconds": 15,
  "short_window": 5,
  "long_window": 20,
  "signal_threshold_pct": 0.1,
  "starting_cash_usd": 10000,
  "order_size_usd": 1000,
  "max_slippage": 0.01
}
```

Meaning:
- `symbol`: Hyperliquid perp symbol such as `ETH`, `BTC`, or `SOL`
- `poll_interval_seconds`: how often the service runs a trading cycle
- `short_window`: number of prices used for the short moving average
- `long_window`: number of prices used for the long moving average
- `signal_threshold_pct`: minimum percentage gap required before a buy or sell signal is emitted
- `starting_cash_usd`: paper-trading starting balance
- `order_size_usd`: notional size used for each order
- `max_slippage`: slippage used for live market execution

## Local DevOps Commands

Install development dependencies:

```bash
make install
```

Run the bot:

```bash
make run
```

Run tests:

```bash
make test
```

Validate Python syntax:

```bash
make pycheck
```

Run the same checks used in local CI:

```bash
make ci-local
```

Build the image:

```bash
make docker-build
```

Start Docker Compose:

```bash
make compose-up
```

Stop Docker Compose:

```bash
make compose-down
```

## Monitoring And Operations

This repo includes:
- Docker health checks
- Prometheus metrics
- GitHub Actions CI
- Kubernetes readiness and liveness probes

Tracked metrics include:
- bot cycle count
- bot error count
- signal count
- last price
- short moving average
- long moving average
- current equity
- current position size

Prometheus config file: [prometheus/prometheus.yml](prometheus/prometheus.yml)

## Kubernetes Example

Example manifest: [deploy/kubernetes/hyperliquid-trading-bot.yaml](deploy/kubernetes/hyperliquid-trading-bot.yaml)

The manifest demonstrates:
- Deployment
- Service
- ConfigMap for environment values
- ConfigMap for bot strategy JSON
- Secret placeholders for live credentials
- liveness probe
- readiness probe

It is a starting point, not a production-ready cluster deployment.

## Output Data

Trade and signal events are written to:

```text
data/trade_events.jsonl
```

This file is useful for:
- inspecting dry-run trades
- reviewing signal history
- debugging strategy behavior

## Project Structure

```text
app/
  config.py
  executor.py
  hyperliquid_client.py
  logger.py
  main.py
  metrics.py
  service.py
  storage.py
  strategy.py

config/
  bot_config.json

data/
  .gitkeep

deploy/kubernetes/
  hyperliquid-trading-bot.yaml

prometheus/
  prometheus.yml

tests/
  test_executor.py
  test_strategy.py

.github/workflows/
  ci.yml

.dockerignore
.env.example
.gitignore
Dockerfile
docker-compose.yml
easy_start.sh
Makefile
README.md
requirements-dev.txt
requirements.txt
```

## Before Enabling Live Mode

Do all of these first:
- keep `testnet` until you understand the workflow
- review the strategy logic
- start with small order sizes
- use an API wallet carefully
- never commit `.env`
- verify the account address and key pairing

To enable live mode:
- set `DRY_RUN=false`
- set `HYPERLIQUID_ENVIRONMENT=mainnet` only when you are ready
- fill `ACCOUNT_ADDRESS`
- fill `SECRET_KEY`

## License

MIT. See [LICENSE](LICENSE).
