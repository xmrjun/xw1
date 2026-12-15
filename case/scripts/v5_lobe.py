"""
面框版 V4 "简洁·黑白·角加宽" (2026-12-07)
  ~/.venvs/cad/bin/python case/concepts/bezel/v5_lobe.py      (writes into concepts/bezel/v5_lobe/ and v5_lobe_B/)

No patterns anywhere. Sides 2.0 (body 60.5 x 81.7), each corner widened 1.0 for its screw with 45-degree steps (as the user's e-paper case), a flat front plate on top of the walls (the
only seam runs round the front edge as a small even V line), four M2 countersunk screws inside the corners.
One set of parts, two colour schemes for ordering: A = black plate + white tub, B = white plate + black tub
(a black tub hides the battery; white resin lets it show through a little).
"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bezel_base import *  # noqa: E402,F403


def style_bezel(b):
    return opening_chamfer(b, 0.6)                 # soft lip round the window for taps at the screen edge


def style_tub(t):
    return t


if __name__ == "__main__":
    BLACK, WHITE = "#1c1d20", "#ecebe7"
    build_variant("v5_lobe", "V5 圆角包·黑框白壳", 0, "plain", style_bezel, style_tub,
                  dict(tub=WHITE, bezel=BLACK, button=WHITE))
    build_variant("v5_lobe_B", "V5 圆角包·白框黑壳", 0, "plain", style_bezel, style_tub,
                  dict(tub=BLACK, bezel=WHITE, button=BLACK))
    here = os.path.dirname(os.path.abspath(__file__))
    for n in ("正面", "背面", "爆炸图"):
        shutil.copy(os.path.join(here, "v5_lobe_B", n + ".png"), os.path.join(here, "v5_lobe", n + "_B白框黑壳.png"))
        os.replace(os.path.join(here, "v5_lobe", n + ".png"), os.path.join(here, "v5_lobe", n + "_A黑框白壳.png"))
    print("ok")
