"""Acquire spot 1h klines for the full Binance USDT universe (long tail).
Symbol list scraped 2026-11-29 from the archive index page (data/manifests/spot_usdt_symbols_raw_2026-11-29.json)
via the browser, because S3 listing endpoints are unreachable from this machine's shell.
Usage: python scripts/acquire_longtail.py [list|download]
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import fetch_many, months  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = json.loads((ROOT / "data/manifests/spot_usdt_symbols_raw_2026-11-29.json").read_text())["syms"]
STABLE_FIAT = {"USDC", "BUSD", "TUSD", "FDUSD", "DAI", "USDP", "PAX", "EUR", "GBP", "AUD", "EURI", "AEUR",
               "USDE", "USDS", "RLUSD", "USD1", "BFUSD", "XUSD", "SUSD", "UST", "USDSOLD", "BKRW", "FRAX",
               "RWUSD", "U", "KGST", "BIDR", "IDRT", "TRY", "BRL", "ZAR", "UAH", "NGN", "RUB", "PLN", "RON", "ARS", "JPY", "MXN", "COP", "CZK"}
WRAPPED_GOLD = {"WBTC", "WBETH", "BETH", "BNSOL", "PAXG", "XAUT"}
# tokenized equities/ETFs listed 2025-26 (ticker + 'B'); explicit list, checked by hand
EQUITY_B = set("""AAOI AAPL ADBE AGPU ALAB AMAT AMC AMD AMZN APP ARM ASML ASTS AVGO AXTI BABA BMNR BNC BOT BRKB BSP CBRS
COHR COIN CRCL CRDO CRM CRWD CRWV CYPH DELL DJT DRAM EWY FLNC FWDI GEV GLW GME GOOGL GPRO HIMS HOOD HPE IBM INTC INTW
IREN JPM KORU KSTR LITE LLY MDB META MRNA MRVL MSFT MSTR MU MUU MVLL NBIS NFLX NOK NVDA ORCL PDD PENG PLTR PYPL QCOM QNT
QQQ RDDT RKLB SECZ SHAZ SKDD SKHY SKUU SMCI SMH SNDK SNXX SOXL SOXS SPCX SPY SQQQ STX TMF TQQQ TSLA TSM USAR USDE USDS
UVXY VST WDC WEN BE""".split())


def clean():
    keep, dropped = [], {}
    for s in RAW:
        base = s[:-4]
        if re.search(r"(UP|DOWN|BULL|BEAR)$", base) and base not in {"JUP", "SUP"}:
            dropped[s] = "leveraged"
        elif base in STABLE_FIAT:
            dropped[s] = "stable/fiat"
        elif base in WRAPPED_GOLD:
            dropped[s] = "wrapped/gold"
        elif base.endswith("B") and base[:-1] in EQUITY_B:
            dropped[s] = "tokenized equity"
        else:
            keep.append(s)
    return keep, dropped


if __name__ == "__main__":
    keep, dropped = clean()
    (ROOT / "data/manifests/spot_usdt_universe_2026-11-29.json").write_text(json.dumps({"keep": keep, "dropped": dropped}, indent=1))
    print("keep", len(keep), "dropped", len(dropped), {r: sum(v == r for v in dropped.values()) for r in set(dropped.values())})
    if len(sys.argv) > 1 and sys.argv[1] == "download":
        jobs = [("spot", "klines", s, "1h", m) for s in keep for m in months("2017-08", "2026-10")]
        print(len(jobs), "jobs", flush=True)
        print(fetch_many(jobs, workers=24), flush=True)
