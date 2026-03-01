from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from dotenv import load_dotenv
from hyperliquid.utils import constants

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(slots=True)
class Settings:
    environment: str
    base_url: str
    dry_run: bool
    account_address: str
    secret_key: str
    api_host: str
    api_port: int
    log_level: str
    config_path: Path
    data_path: Path
    request_timeout_seconds: float
    symbol: str
    poll_interval_seconds: int
    short_window: int
    long_window: int
    signal_threshold_pct: float
    starting_cash_usd: float
    order_size_usd: float
    max_slippage: float

    def public_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["config_path"] = str(self.config_path)
        data["data_path"] = str(self.data_path)
        data["secret_key"] = "***" if self.secret_key else ""
        return data


def _read_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _read_json(path: Path) -> dict[str, object]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")

    config_path = Path(os.getenv("CONFIG_PATH", "config/bot_config.json"))
    if not config_path.is_absolute():
        config_path = PROJECT_ROOT / config_path

    raw_config = _read_json(config_path)

    environment = os.getenv("HYPERLIQUID_ENVIRONMENT", "testnet").strip().lower()
    if environment not in {"testnet", "mainnet"}:
        raise ValueError("HYPERLIQUID_ENVIRONMENT must be testnet or mainnet.")

    base_url = (
        constants.TESTNET_API_URL
        if environment == "testnet"
        else constants.MAINNET_API_URL
    )

    data_path = Path(os.getenv("DATA_PATH", "data/trade_events.jsonl"))
    if not data_path.is_absolute():
        data_path = PROJECT_ROOT / data_path

    settings = Settings(
        environment=environment,
        base_url=base_url,
        dry_run=_read_bool("DRY_RUN", True),
        account_address=os.getenv("ACCOUNT_ADDRESS", "").strip(),
        secret_key=os.getenv("SECRET_KEY", "").strip(),
        api_host=os.getenv("API_HOST", "0.0.0.0").strip(),
        api_port=int(os.getenv("API_PORT", "8000")),
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
        config_path=config_path,
        data_path=data_path,
        request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "10")),
        symbol=str(raw_config.get("symbol", "ETH")).strip(),
        poll_interval_seconds=int(raw_config.get("poll_interval_seconds", 15)),
        short_window=int(raw_config.get("short_window", 5)),
        long_window=int(raw_config.get("long_window", 20)),
        signal_threshold_pct=float(raw_config.get("signal_threshold_pct", 0.1)),
        starting_cash_usd=float(raw_config.get("starting_cash_usd", 10000)),
        order_size_usd=float(raw_config.get("order_size_usd", 1000)),
        max_slippage=float(raw_config.get("max_slippage", 0.01)),
    )

    if settings.short_window <= 0 or settings.long_window <= 0:
        raise ValueError("Moving-average windows must be positive.")
    if settings.short_window >= settings.long_window:
        raise ValueError("short_window must be smaller than long_window.")
    if settings.poll_interval_seconds <= 0:
        raise ValueError("poll_interval_seconds must be positive.")
    if settings.order_size_usd <= 0:
        raise ValueError("order_size_usd must be positive.")
    if settings.starting_cash_usd <= 0:
        raise ValueError("starting_cash_usd must be positive.")
    if settings.max_slippage <= 0:
        raise ValueError("max_slippage must be positive.")

    return settings
