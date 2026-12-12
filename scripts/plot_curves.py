"""Training-loss curves from the TensorBoard logs: the final configuration's three seeds,
and the grid at seed 3407. Writes figures/train_loss.png."""
import glob

import matplotlib.pyplot as plt
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

SERIES = ["#257de0", "#f47230", "#00b894", "#6a4ce2"]   # categorical slots, fixed order
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def loss(run):
    f = sorted(glob.glob(f"runs/{run}/runs/*/events.out*"))[0]
    ea = EventAccumulator(f)
    ea.Reload()
    ev = ea.Scalars("train/loss")
    return [e.step for e in ev], [e.value for e in ev]


def ema(v, a=0.2):
    out, s = [], v[0]
    for x in v:
        s = a * x + (1 - a) * s
        out.append(s)
    return out


panels = [
    ("Final configuration (r=32, lr 2e-4, 1 epoch): three seeds",
     [("r32_lr2e-4_e1", "seed 3407"), ("r32_lr2e-4_e1_s1", "seed 1"), ("r32_lr2e-4_e1_s2", "seed 2")]),
    ("Dev grid, seed 3407",
     [("r16_lr2e-4_e1", "r=16, lr 2e-4"), ("r32_lr2e-4_e1", "r=32, lr 2e-4"),
      ("r16_lr1e-4_e1", "r=16, lr 1e-4"), ("r16_lr2e-4_e2", "r=16, lr 2e-4, 2 epochs")]),
]
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
for ax, (title, runs) in zip(axes, panels):
    for i, (run, label) in enumerate(runs):
        x, y = loss(run)
        ys = ema(y)
        ax.plot(x, ys, color=SERIES[i], lw=2, label=label)
    ax.set_title(title, fontsize=10.5, color=TEXT, loc="left")
    ax.set_xlabel("optimizer step (16 examples each)", fontsize=9, color=MUTED)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED, labelsize=8.5)
    ax.set_ylim(0, 0.4)
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")
axes[0].set_ylabel("training loss on SQL tokens (EMA 0.2)", fontsize=9, color=MUTED)
fig.tight_layout()
fig.savefig("figures/train_loss.png", dpi=160)
print("figures/train_loss.png")
