"""Initial data acquisition (session 1). Idempotent: cached files are skipped.

D1: spot 1m klines BTCUSDT, ETHUSDT, ETHBTC, full history -> 2026-10
D2: spot 1h klines for a broad candidate universe incl. delisted coins (survivorship control)
D3: USD-M perp: funding rates, 1h klines, 1h premium index klines for the universe
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import fetch_many, months  # noqa: E402

END = "2026-10"
CORE = ["BTCUSDT", "ETHUSDT", "ETHBTC"]
# Candidate universe: large/liquid coins over 2017-2026 INCLUDING later-delisted /
# collapsed ones (LUNA, FTT, XMR, WAVES, ...). Point-in-time membership is decided
# later from trailing dollar volume, never from this list.
UNIVERSE = """BTC ETH BNB XRP ADA SOL DOGE DOT MATIC POL LTC TRX AVAX LINK ATOM XLM ETC BCH UNI FIL
NEAR ALGO VET ICP EOS XTZ THETA AAVE XMR LUNA LUNC FTT MKR COMP SNX SUSHI CRV KSM ZEC DASH NEO IOTA
WAVES ZIL ONT QTUM BAT ENJ MANA SAND AXS CHZ GRT FTM EGLD HBAR APT ARB OP SUI INJ PEPE SHIB SEI TIA
WLD RUNE ORDI STX IMX LDO RNDR RENDER JUP WIF BONK TON ENA FET AR GALA FLOW KAVA 1INCH YFI OMG
HNT BTT WIN DENT SXP CAKE""".split()


def main(which: str):
    jobs = []
    if which in ("core", "all"):
        for s in CORE:
            jobs += [("spot", "klines", s, "1m", m) for m in months("2017-08", END)]
    if which in ("universe", "all"):
        for c in UNIVERSE:
            s = c + "USDT"
            jobs += [("spot", "klines", s, "1h", m) for m in months("2017-08", END)]
    if which in ("perp", "all"):
        for c in UNIVERSE:
            s = c + "USDT"
            jobs += [("um", "fundingRate", s, "-", m) for m in months("2019-09", END)]
            jobs += [("um", "klines", s, "1h", m) for m in months("2019-09", END)]
        for s in ["BTCUSDT", "ETHUSDT"]:
            jobs += [("um", "premiumIndexKlines", s, "1h", m) for m in months("2019-09", END)]
            jobs += [("um", "klines", s, "1m", m) for m in months("2019-09", END)]
    print(which, len(jobs), "jobs", flush=True)
    print(fetch_many(jobs, workers=16), flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
