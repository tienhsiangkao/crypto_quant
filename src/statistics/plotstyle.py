"""Shared matplotlib style for research figures (static PNG, light surface)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
ASSET_COLOR = {"BTCUSDT": SERIES[0], "ETHUSDT": SERIES[1], "ETHBTC": SERIES[2]}
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
DIVERGING = LinearSegmentedColormap.from_list("bluered", ["#184f95", "#6da7ec", "#f0efec", "#ec7b7a", "#a32d2c"])

plt.rcParams.update({
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "lines.linewidth": 1.6,
    "axes.prop_cycle": matplotlib.cycler(color=SERIES), "font.size": 9, "axes.titlesize": 10,
    "legend.frameon": False, "figure.dpi": 110, "savefig.dpi": 130, "savefig.bbox": "tight",
})
