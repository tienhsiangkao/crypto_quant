"""Download Binance COIN-M perp funding and 1d klines (2022-07..2024-12) for H060. No holdout months."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import fetch_many, months  # noqa: E402

CM = ("AAVE ADA ALGO APE APT ATOM AVAX AXS BCH BNB BTC CHZ CRV DOGE DOGS DOT EGLD ENS EOS ETC ETH FIL FTM GALA GMT ICX KNC "
      "LINK LTC MANA MATIC NEAR OP ROSE RUNE SAND SOL SUI THETA TRX UNI VET WIF WLD XLM XMR XRP XTZ ZIL").split()

if __name__ == "__main__":
    J = []
    for c in CM:
        s = f"{c}USD_PERP"
        for m in months("2022-07", "2024-12"):
            J.append(("cm", "fundingRate", s, "-", m))
            J.append(("cm", "klines", s, "1d", m))
    print(len(J), fetch_many(J, workers=8))
