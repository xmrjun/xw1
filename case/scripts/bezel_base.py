"""
xw1 bezel case (面框版) -- shared structure for the bezel concepts. No glue anywhere except the 9448AB
screen tape; every screw is a self-tapping M2 x 8 countersunk (KB, head 3.6 x 1.1) driven into resin.
Imported by v1_genesis.py / v2_vault.py; writes nothing by itself.

Parts (front to back):
  bezel    front frame: a 1.3 mm plate lying 0.05 mm over the glass's black border (2.0 mm in on three sides,
           2.5 at the bottom), a 0.95 skirt down to the seam, and four round corner ears with countersunk
           holes. It is the mechanical stop for the glass (the tape holds it, the bezel keeps it if the tape
           lets go).
  carrier  glass carrier inside the tub: a ledge under the glass's border (outside the touch sensor, the
           backlight and the FPC bend) with a ring of 1 mm 9448AB tape on it; three bosses down onto the
           board's mounting holes with countersunk seats; a stop post over the board's screwless top-right
           corner (E73 underneath, plastic only).
  tub      back and walls: three bosses under the board's M2 holes, four corner ear columns, two posts under the
           Bluetooth corner (2026-12-07; the battery ribs are gone),
           USB-C opening, power-button hole, an L lip inside the bezel's skirt; four 0.5 mm feet under the
           corner bosses (they give the board screws' pilot holes room for chips).
  button   the side key cap (as in make_case.py).

Screws: 3 x M2x8 through carrier + PCB into the tub's board bosses (bite 3.0 since 2026-12-07, tip 2.1 off the back), 4 x M2x8 through the bezel's
ears into the tub's ear columns (bite 4.95). Pilot holes 1.65, 0.3 mm lead-in chamfer, 0.8 mm chip room.

Stack (z up, 0 = back face; same as make_case.py up to the glass): floor 1.5, battery layer 3.6, board 1.0,
gap 2.0, screen 4.0 (glass 0.7 of it) -> glass top 12.1; bezel 0.05 + 1.3 -> 13.45; feet -0.5.
Board coordinates are KiCad's board-local mm (origin top-left, y down); the model flips y.
"""
import math
import os
import shutil

import numpy as np
import pyvista as pv
from build123d import (Align, Box, Circle, Cone, Cylinder, Plane, Pos, Rectangle, RectangleRounded, Rot, Text,
                       export_step, export_stl, extrude, fillet, chamfer, mirror, offset, Axis)

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- screen and board (measured / drawing / KiCad)
GW, GH, GR = 56.10, 77.29, 2.0            # cover glass = board outline (measured 56.1 x 77.3)
GLASS, SCREEN, TAPE = 0.7, 4.0, 0.15      # measured 2026-10-29; 3M 9448AB, 1 mm wide
FLOOR, BATT, PCB, GAP = 1.5, 3.6, 1.0, 2.0  # GAP >= ~1.6 (MCU ~1.6 tall)
PCB_BOT = FLOOR + BATT                    # 5.1
PCB_TOP = PCB_BOT + PCB                   # 6.1
MOD_BOT = PCB_TOP + GAP                   # 8.1  back of the screen module
GLASS_TOP = MOD_BOT + SCREEN              # 12.1
GLASS_BOT = GLASS_TOP - GLASS             # 11.4
AA = (6.45, 8.50, 49.65, 66.10)           # active area (x0, y0, x1, y1)
BL = (4.55, 6.65, 51.55, 72.90)           # backlight / metal frame
SENSOR = (3.24, 5.30, 52.84, 72.15)       # touch sensor under the lens (drawing)
FPC_BEND = (8.0, BL[3], 48.0, BL[3] + 1.0)  # drawing: folded FPC sticks out <= 1.0 below the backlight
HOLES = [(2.6, 2.6), (2.6, 74.7), (53.5, 74.7)]   # board M2 holes (phi 2.2)
E73 = (35.5, 0.3, 55.3, 30.4)             # E73 courtyard on the board's back, antenna at the top (y < 6)
E73_BODY = (36.65, 0.55, 54.15, 29.25)    # the module itself, 17.5 x 28.7 (centre 45.4, 14.9)
BATT_BOX, BATT_T = (2.05, 31.0, 54.05, 65.0), 2.9   # 303450, measured 2.9 thick
USB_X, USB_W, USB_H = 28.05, 9.4, 3.6
USB_Z = PCB_BOT - 1.6
RECESS_W, RECESS_H = 12.5, 6.5
# side key (2026-12-07): HX TS34CAZJ is a sink-mount switch sitting IN the board's edge notch, not under the board.
# KiCad 3D model: actuator 2.15 (along the edge) x 1.45, from 0.42 outside the board edge to 0.18 inside; its centre
# is 5.73 (model's z0 = copper) or 6.33 (if the tabs rest on the copper) above the back. User measured on the first
# print (2026-12-07): the switch body spans 4.9-7.6 above the case back (2.7 of its 2.95, measured through the hole);
# the actuator sits in the middle of the body's height, so its centre is 6.25 on that print. That print came out
# 13.2 thick for 13.45 drawn (x 0.981 in z), so drawn = 6.25 / 0.981 = 6.37 -> 6.35 (the tabs-on-copper reading, 6.33).
# Along x: KiCad puts the actuator tip 0.42 outside the board edge; hand soldering in the notch +-0.2 and the board
# shifting on its screws +-0.1 -> tip anywhere in -0.72 .. -0.12. The cap's flange stays clear of -0.72 (never
# pre-pressed) and the stem stands out far enough to cover the worst gap plus the switch's 0.2 travel.
BTN_Y, BTN_Z = 20.0, 6.35
SW_ACT = (-0.72, 0.18, 1.075, 5.6, 7.05)          # actuator incl. tolerance: x0, x1, half-width, z0, z1
SW_BODY = (-0.07, 2.13, 2.5, 4.85, 7.8)           # body
STEM_W, STEM_H, HOLE_CLR = 4.8, 2.4, 0.2          # V5c pill-shaped cap (was a sharp 2.6 x 1.8 block); 0.2 play: the tub gets painted
STEM_R = 0.6                                      # rounding of the cap's finger face
FL_W, FL_H, FL_T = 6.6, 3.5, 0.65                 # cap flange inside the wall pocket
POCKET_D, POCKET_CLR = 1.2, 0.2                   # pocket cut into the wall's inner face (wall left 0.8)
BTN_OUT = 0.9                                     # stem stands 0.9 proud: worst gap 0.63 + travel 0.2 < 0.9
# Bluetooth corner (E73 on the board's back, top-right): two plastic posts up to the board's back face,
# beside the module body (x <= 54.15) and clear of its pads (x 53.3-55.1, y 6.88-27.9)
BLE_POSTS = [(54.6, -0.2, GW + 0.2, 6.4), (54.6, 28.3, GW + 0.2, 31.0)]   # x0, y0, x1, y1 (board coords)
# 2026-12-07 (user): more support. Tub posts (phi 3) up to the board's back, only where the back is bare: above the
# battery (y < 31: left of the E73, right of the side key) and below it (between J2/J1 and right of J1).
BACK_POSTS = [(12.0, 9.0), (27.0, 9.0), (12.0, 25.0), (27.0, 25.0), (19.0, 73.5), (42.0, 71.0)]
BACK_POST_R = 1.5
# Carrier feet down onto the board's front round the edge, clear of every front part (board_parts.json from KiCad),
# the side key's body (y 17.5-22.5 on the left), the FPC fold (y < 74.7 at the bottom) and the sensor keep-out.
CARRIER_FEET = [(0.1, 9.0, 2.6, 13.0), (0.1, 40.0, 2.6, 46.0), (0.1, 58.0, 2.6, 62.0),
                (53.5, 10.0, GW - 0.1, 15.0), (53.5, 38.0, GW - 0.1, 44.0), (53.5, 62.0, GW - 0.1, 67.0),
                (13.0, 0.1, 20.0, 3.0), (38.0, 0.1, 45.0, 3.0),
                (14.0, 75.0, 20.0, GH - 0.1), (36.0, 75.0, 42.0, GH - 0.1)]

# ---------------------------------------------------------------- case
CLG, WALL = 0.2, 2.0                      # glass / board to wall, wall (V3 tried 2.5 all round; V4 keeps 2.0 on
                                          # the sides and widens only the corners, like the user's e-paper case)
BUMP, BUMP_L = 1.0, 7.0                   # V4 corner pads: 1.0 proud of the sides, 7.0 along each edge from the
                                          # body corner, then a 45-degree step back to the side
KEEP = 0.3                                # clearance round the module, sensor, FPC bend
LEDGE_TOP = GLASS_BOT - TAPE              # 11.25  carrier ledge, tape on it
LEDGE_BOT = LEDGE_TOP - 1.4               # 9.85
TAPE_BAND = (0.5, 1.5)                    # tape ring, mm in from the glass edge
BZ_GAP, BZ_T = 0.05, 1.3                  # bezel underside over the glass, plate thickness
BZ_BOT = GLASS_TOP + BZ_GAP               # 12.15
TOP = BZ_BOT + BZ_T                       # 13.45
SEAM = BZ_BOT                             # 2026-12-07: flat bezel plate on top of the walls -> the only seam is
                                          # round the front edge (was 10.4, half way down the sides)
# V5b (2026-12-07): JLC refuses a bare 1.3 plate in every material (and it would warp) -> a rib under each side of the
# bezel drops into a step inside the wall top: stiffens, locates, keeps dust out; nothing changes outside
RIB_T, RIB_H, RIB_IN, RIB_CLR = 0.8, 1.75, 0.25, 0.15     # thickness, height, distance off the glass edge, gap to wall
RIB_END = 6.0                             # ribs stop this far from the board's corners (corner screws)
GLASS_RELIEF = 0.1                        # shallow recess over the glass: gap 0.05 -> 0.15, the plate seats on the walls
LIP_T, LIP_TOP = 0.9, BZ_BOT - 0.15       # tub lip inside the bezel skirt (L joint)
SKIRT_IN = LIP_T + 0.15                   # skirt's inner face, from the cavity wall (skirt 0.95)
# 2026-12-07: user wants the glass's black border fully covered. The window now sits inside the LCD active area,
# in the middle of the unused pixel margin the firmware leaves round the 456 x 624 UI (12 px l/r, 8 px t/b at
# 0.09 mm/px = 1.08 / 0.72): no glass ink shows and no UI is hidden as long as glass/bezel misalign < 0.54 / 0.36.
PX = 0.09
UI_MARGIN = (12 * PX, 8 * PX)
PRESS = dict(l=AA[0] + UI_MARGIN[0] / 2, t=AA[1] + UI_MARGIN[1] / 2,
             r=GW - AA[2] + UI_MARGIN[0] / 2, b=GH - AA[3] + UI_MARGIN[1] / 2)   # 6.99 / 8.86 / 6.99 / 11.55
# window corner radius: the UI's corner pixel sits (0.54, 0.36) in from the window corner; R1.0 keeps it 0.21 inside
# the arc (R1.5 left 0.01). Drawing KD028VGFID080-C026A: lens 56.10 x 77.29 +-0.1, AA 43.20 x 57.60 at (6.45, 8.50)
# +-0.15 (centred left/right), pitch 0.09. Firmware: LCD_X/Y_OFFSET = 12 / 8 px (kd028vgfid080.h).
OPEN_R = 1.0
OUTLINE = "lobe"                          # "lobe" (V5: round bulge round each corner screw) or "pad" (V4)
LOBE_R, LOBE_BLEND = 2.6, 4.0             # V5 bulge radius about the screw, and the fillet blending it into the sides
EAR_D = 4.4 if OUTLINE == "lobe" else 4.6
_EAR_D_OLD = 4.6                               # corner screw from the cavity's corner-arc centre, on the diagonal
                                          # (no ears since 2026-12-07; was 7.5 out on the ears)
OUT_R = 0.5                               # outer corner radius of the body (crisp, gives the corner screws room)
EDGE_C = 0.3                              # chamfer on every outer edge: back, plate top, and both sides of the
                                          # seam (a small even V line instead of a raw joint)
PILOT_R, MOUTH = 0.825, 0.3               # self-tap pilot 1.65, lead-in chamfer
CLR_R, CB_R = 1.15, 2.0                   # clearance 2.3, counterbore 4.0 over the 90-degree seat
SCREW_L, HEAD_R, HEAD_H = 8.0, 1.8, 1.1   # M2x8 countersunk (overall length 8)
CHIP = 0.8                                # chip room below each ear screw tip
BOARD_CHIP = 0.3                          # board screws: no feet any more (2026-11-28), keep 0.8 floor under the hole
BOARD_HEAD = 10.1                         # board screws' head top (in the carrier) -> tip 2.1 (was 9.1 / tip 1.1:
                                          # a screw driven too far broke through the 0.8 skin, 2026-12-07)
FOOT_R, FOOT_H = 3.0, 0.0                 # 2026-11-28: user wants no feet on the back
FEET = []

IW, IH, IR = GW + 2 * CLG, GH + 2 * CLG, GR + CLG
OW, OH, OR = IW + 2 * WALL, IH + 2 * WALL, IR + WALL
CX, CY = GW / 2, -GH / 2


def Y(y):
    return -y


def rr(w, h, r, z0, z1, cx=CX, cy=CY):
    return Pos(cx, cy, z0) * extrude(RectangleRounded(w, h, r), z1 - z0)


def C(r, z0, z1, x, y):
    return Pos(x, Y(y), z0) * Cylinder(r, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def B(x0, y0, z0, x1, y1, z1):
    return Pos((x0 + x1) / 2, Y((y0 + y1) / 2), (z0 + z1) / 2) * Box(x1 - x0, abs(y1 - y0), z1 - z0)


def cone(r0, r1, z0, z1, x, y):
    return Pos(x, Y(y), z0) * Cone(r0, r1, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def grow(b, d):
    return (b[0] - d, b[1] - d, b[2] + d, b[3] + d)


# corner-arc centres of the cavity and the ear screws (board coords)
CORNERS = [(IR - CLG, IR - CLG, -1, -1), (GW - IR + CLG, IR - CLG, 1, -1),
           (IR - CLG, GH - IR + CLG, -1, 1), (GW - IR + CLG, GH - IR + CLG, 1, 1)]
EARS = [(cx + sx * EAR_D / math.sqrt(2), cy + sy * EAR_D / math.sqrt(2)) for cx, cy, sx, sy in CORNERS]
EAR_TIP = TOP - SCREW_L                   # 5.45
CORNER_OUT = (IR + WALL + BUMP - OUT_R) * math.sqrt(2) + OUT_R   # outer surface on the diagonal, from the arc centre
EAR_BITE = SEAM - EAR_TIP                 # 6.7 (plate on the walls)
BOARD_TIP = BOARD_HEAD - SCREW_L          # 1.1
BOARD_BITE = PCB_BOT - BOARD_TIP          # 4.0


def outline(ear_r=2.8, ear_shape="round"):
    """outer plan (V4, 2026-12-07): rounded rectangle with a widened pad at each corner for the screw, 45-degree
    steps back to the sides, every corner rounded OUT_R (ear args kept for the old scripts, ignored)"""
    from build123d import Polygon
    if OUTLINE == "lobe":
        return outline_lobe()
    a, b, c, d = -CLG - WALL, GW + CLG + WALL, -CLG - WALL, GH + CLG + WALL      # body edges, board coords
    B_, L_ = BUMP, BUMP_L
    pts = [(a - B_, c - B_), (a + L_, c - B_), (a + L_ + B_, c), (b - L_ - B_, c), (b - L_, c - B_), (b + B_, c - B_),
           (b + B_, c + L_), (b, c + L_ + B_), (b, d - L_ - B_), (b + B_, d - L_), (b + B_, d + B_), (b - L_, d + B_),
           (b - L_ - B_, d), (a + L_ + B_, d), (a + L_, d + B_), (a - B_, d + B_), (a - B_, d - L_), (a, d - L_ - B_),
           (a, c + L_ + B_), (a - B_, c + L_)]
    sk = Polygon(*[(x, Y(y)) for x, y in pts[::-1]], align=None)   # reversed: face normal +Z
    return fillet(sk.vertices(), OUT_R)                    # every corner (convex and the 45-degree steps) R0.5


def outline_lobe():
    """V5 (2026-12-07): sides stay WALL, each corner swells into a circle of LOBE_R about its screw, blended into the
    sides with LOBE_BLEND fillets -- like the old ears pulled in until they merge with the body"""
    a, b, c, d = -CLG - WALL, GW + CLG + WALL, -CLG - WALL, GH + CLG + WALL
    sk = Pos((a + b) / 2, Y((c + d) / 2)) * RectangleRounded(b - a, d - c, 2.0)
    for ex, ey in EARS:
        sk = sk + Pos(ex, Y(ey)) * Circle(LOBE_R)
    return offset(offset(sk, LOBE_BLEND), -LOBE_BLEND)


def corner_clear():
    """true clearances at a corner screw, measured to the real outline (not along the diagonal)"""
    from build123d import Vector
    ex, ey = EARS[0]
    r = min(e.distance_to(Vector(ex, Y(ey), 0)) for e in outline().edges())
    return r - PILOT_R, r - HEAD_R, r - HEAD_R - EDGE_C        # pilot outer wall, head rim, head rim at the chamfered top


def outline_ears(ear_r=2.8, ear_shape="round"):
    """the 11-28 outline: rounded body + four ears, inner joins rounded R1.5 (model xy) -- not used any more"""
    sk = Pos(CX, CY) * RectangleRounded(OW, OH, OR)
    for (cx, cy, sx, sy), (ex, ey) in zip(CORNERS, EARS):
        if ear_shape == "round":
            e = Pos(ex, Y(ey)) * Circle(ear_r)
        else:                                               # "block": rounded square
            e = Pos(ex, Y(ey)) * RectangleRounded(2 * ear_r, 2 * ear_r, 1.2)
        ang = math.degrees(math.atan2(Y(ey) - Y(cy), ex - cx))
        neck = Pos((ex + cx) / 2, (Y(ey) + Y(cy)) / 2) * Rot(0, 0, ang) * Rectangle(EAR_D, 2 * ear_r * 0.9)
        sk = sk + e + neck
    return offset(offset(sk, 1.5), -1.5)


def pilot(x, y, ztop, zbot):
    """self-tap pilot 1.65 from ztop down to zbot with a 0.3 lead-in chamfer at the mouth"""
    return C(PILOT_R, zbot, ztop + 0.1, x, y) + cone(PILOT_R, PILOT_R + MOUTH + 0.01, ztop - MOUTH, ztop + 0.01, x, y)


def countersink(x, y, head_top, zbot, ztop):
    """clearance 2.3 from zbot, 90-degree seat so the head's top sits at head_top, counterbore 4.0 up to ztop"""
    z_seat = head_top - 0.95                 # seat cone r1.15 -> r2.0, head touches it at r1.8
    s = C(CLR_R, zbot, z_seat + 0.01, x, y)
    s += cone(CLR_R, CB_R, z_seat, z_seat + (CB_R - CLR_R), x, y)
    s += C(CB_R, z_seat + (CB_R - CLR_R) - 0.01, ztop, x, y)
    return s


def keepout(z0, z1, extra=0.0):
    k = None
    for b in (grow(SENSOR, KEEP + extra), grow(BL, KEEP + extra), (FPC_BEND[0] - 0.5, FPC_BEND[1] - 0.5, FPC_BEND[2] + 0.5,
                                                    FPC_BEND[3] + 0.8)):
        bb = B(b[0], b[1], z0, b[2], b[3], z1)
        k = bb if k is None else k + bb
    return k


# ---------------------------------------------------------------- parts
def pill(w, h, x0, x1):
    """side-key prism: a w x h slot shape centred on the key, from x0 to x1"""
    from build123d import SlotOverall
    return Pos(x0, Y(BTN_Y), BTN_Z) * extrude(Plane.YZ * SlotOverall(w, h), x1 - x0)


def tub(ear_r=2.8, ear_shape="round"):
    t = extrude(outline(ear_r, ear_shape), SEAM)
    t = chamfer(t.edges().filter_by_position(Axis.Z, -0.01, 0.01) + t.edges().filter_by_position(Axis.Z, SEAM - 0.01,
                                                                                               SEAM + 0.01), EDGE_C)
    t -= rr(IW, IH, IR, FLOOR, SEAM + 1)                    # walls run up to the plate: no lip, no skirt
    for x, y in HOLES:                                      # board bosses (OD 4.8), tied to the walls
        t += C(2.4, FLOOR - 0.01, PCB_BOT, x, y)
        wx = -CLG if x < GW / 2 else GW + CLG
        wy = -CLG if y < GH / 2 else GH + CLG
        t += B(min(wx, x), y - 1.2, FLOOR - 0.1, max(wx, x), y + 1.2, PCB_BOT)
        t += B(x - 1.2, min(wy, y), FLOOR - 0.1, x + 1.2, max(wy, y), PCB_BOT)
    # 2026-12-07: no battery ribs any more (the battery is taped to the board, the ribs hit it and were sanded off)
    for x0, y0, x1, y1 in BLE_POSTS:                        # Bluetooth corner supports, tied into the wall
        t += B(x0, y0, FLOOR - 0.1, x1 + 0.1, y1, PCB_BOT)
    for x, y in BACK_POSTS:                                 # posts under the bare parts of the board's back
        t += C(BACK_POST_R, FLOOR - 0.1, PCB_BOT, x, y)
    for x, y in FEET:
        f = C(FOOT_R, -FOOT_H, 0.01, x, y)
        t += fillet(f.edges().group_by(Axis.Z)[0], 0.4)
    for x, y in HOLES:
        t -= pilot(x, y, PCB_BOT, BOARD_TIP - BOARD_CHIP)
    for x, y in EARS:
        t -= pilot(x, y, SEAM, EAR_TIP - CHIP)
    for r in ribs(RIB_CLR, SEAM - RIB_H - 0.2, SEAM + 1, inner=-0.1):      # step for the bezel's ribs
        t -= r
    ybot = GH + CLG + WALL                                  # USB-C: wall 0.8 round the opening
    t -= B(USB_X - USB_W / 2, ybot - WALL - 0.1, USB_Z - USB_H / 2, USB_X + USB_W / 2, ybot + 0.1, USB_Z + USB_H / 2)
    # the recess runs out through the back edge: stopping at RECESS_H left a 0.25 mm sliver that would chip off
    t -= B(USB_X - RECESS_W / 2, ybot - (WALL - 0.8), -0.1, USB_X + RECESS_W / 2, ybot + 0.1,
           USB_Z + RECESS_H / 2)
    xl = -CLG - WALL                                        # side key: hole through the wall + pocket for the flange
    t -= pill(STEM_W + 2 * HOLE_CLR, STEM_H + 2 * HOLE_CLR, xl - 0.1, -CLG + 0.1)
    rim = [e for e in t.edges().filter_by_position(Axis.X, xl - 0.001, xl + 0.001)
           if abs(e.center().Y - Y(BTN_Y)) < STEM_W and abs(e.center().Z - BTN_Z) < STEM_H]
    t = chamfer(rim, 0.25)                                  # no sharp edge round the key hole
    pw, ph = FL_W / 2 + POCKET_CLR, FL_H / 2 + POCKET_CLR
    t -= B(-CLG - POCKET_D, BTN_Y - pw, BTN_Z - ph, -CLG + 0.1, BTN_Y + pw, BTN_Z + ph)
    return t


def carrier():
    c = rr(IW - 0.3, IH - 0.3, IR - 0.15, LEDGE_BOT, LEDGE_TOP)
    c += rr(IW - 0.3, IH - 0.3, IR - 0.15, MOD_BOT, LEDGE_BOT + 0.01) - \
        rr(IW - 1.9, IH - 1.9, IR - 0.95, MOD_BOT - 0.1, LEDGE_BOT + 0.1)            # 0.8 skirt
    for x, y in HOLES:
        c += C(2.4, PCB_TOP, 7.3, x, y) + C(3.0, 7.3, LEDGE_TOP, x, y)
    # stop post over the screwless top-right corner, 0.1 above the board (antenna keep-out on the front: empty)
    c += B(52.3, 0.1, PCB_TOP + 0.1, GW - 0.2, 3.4, LEDGE_BOT + 0.01)
    for x0, y0, x1, y1 in CARRIER_FEET:                     # feet down onto the board's front, merged into the ledge
        c += B(x0, y0, PCB_TOP, x1, y1, LEDGE_BOT + 0.01)
    c &= rr(IW - 0.3, IH - 0.3, IR - 0.15, PCB_TOP - 0.1, LEDGE_TOP + 0.1)       # stay inside the tub
    c -= keepout(PCB_TOP + 0.2, GLASS_BOT + 1)
    for x, y in HOLES:
        c -= countersink(x, y, BOARD_HEAD, PCB_TOP - 0.1, LEDGE_TOP + 1)
        # the two bottom bosses' seats come within 0.35 of the backlight corner: open that side into a notch
        # rather than leave a sliver thinner than 0.8
        c -= C(3.1, 8.0, LEDGE_TOP + 1, x, y) & keepout(7.9, LEDGE_TOP + 1.1, extra=0.9)
    return c


def ribs(clr, z0, z1, inner=RIB_IN):
    """the four bezel ribs (clr 0) or the wall step that takes them (clr > 0, open to the cavity)"""
    o, e = RIB_IN + RIB_T + clr, RIB_END - 2 * clr
    return [B(-o, e, z0, -inner, GH - e, z1), B(GW + inner, e, z0, GW + o, GH - e, z1),
            B(e, -o, z0, GW - e, -inner, z1), B(e, GH + inner, z0, GW - e, GH + o, z1)]


def bezel(ear_r=2.8, ear_shape="round", open_r=OPEN_R):
    b = Pos(0, 0, SEAM) * extrude(outline(ear_r, ear_shape), TOP - SEAM)     # flat plate on the walls
    b = chamfer(b.edges().filter_by_position(Axis.Z, SEAM - 0.01, SEAM + 0.01) +
                b.edges().filter_by_position(Axis.Z, TOP - 0.01, TOP + 0.01), EDGE_C)
    x0, y0, x1, y1 = PRESS["l"], PRESS["t"], GW - PRESS["r"], GH - PRESS["b"]
    b -= Pos((x0 + x1) / 2, Y((y0 + y1) / 2), BZ_BOT - 0.5) * extrude(RectangleRounded(x1 - x0, y1 - y0, open_r),
                                                                      TOP - BZ_BOT + 1.5)
    for x, y in EARS:
        b -= countersink(x, y, TOP, SEAM - 0.1, TOP + 1)
    b -= rr(IW, IH, IR, SEAM - 1, SEAM + GLASS_RELIEF)
    for r in ribs(0, SEAM - RIB_H, SEAM + GLASS_RELIEF + 0.05):
        b += chamfer(r.edges().group_by(Axis.Z)[0], 0.2)
    return b


def opening_chamfer(b, c=0.6, open_r=OPEN_R):
    """45-degree bevel c into the window (a tapered cutter)"""
    x0, y0, x1, y1 = PRESS["l"], PRESS["t"], GW - PRESS["r"], GH - PRESS["b"]
    cut = Pos((x0 + x1) / 2, Y((y0 + y1) / 2), TOP - c) * extrude(RectangleRounded(x1 - x0, y1 - y0, open_r),
                                                                  c + 0.5, taper=-45)
    return b - cut


def button():
    """stem through the wall (0.9 proud) + flange in the wall pocket; the flange's inner face is at x = -0.75, clear
    of the actuator's worst-case tip (-0.72) so the key is never pre-pressed; dropped in from inside before the
    board goes in"""
    xl = -CLG - WALL
    xp = -CLG - POCKET_D                                    # pocket's outer face
    cap = pill(STEM_W, STEM_H, xl - BTN_OUT, xp + 0.01)
    cap = fillet(cap.edges().group_by(Axis.X)[0], STEM_R)   # soft finger face
    cap += B(xp, BTN_Y - FL_W / 2, BTN_Z - FL_H / 2, xp + FL_T, BTN_Y + FL_W / 2, BTN_Z + FL_H / 2)
    return cap


def screw(x, y, head_top):
    """M2x8 countersunk, head up (for renders / sections)"""
    s = C(HEAD_R, head_top - 0.3, head_top, x, y)
    s += cone(1.0, HEAD_R, head_top - HEAD_H, head_top - 0.3 + 0.01, x, y)
    s += C(1.0, head_top - SCREW_L + 0.4, head_top - HEAD_H + 0.01, x, y)
    s += cone(0.6, 1.0, head_top - SCREW_L, head_top - SCREW_L + 0.4 + 0.01, x, y)
    return s


def tape_ring():
    a, b = TAPE_BAND
    return (rr(GW - 2 * a, GH - 2 * a, GR - a, LEDGE_TOP, GLASS_BOT)
            - rr(GW - 2 * b, GH - 2 * b, max(GR - b, 0.3), LEDGE_TOP - 0.1, GLASS_BOT + 0.1))


def board_parts():
    import json
    d = json.load(open(os.path.join(HERE, "board_parts.json")))
    f = b = None
    for ref, x0, y0, x1, y1 in d["F"]:
        if ref.startswith(("H", "FID")):
            continue
        p = B(x0, y0, PCB_TOP, x1, y1, PCB_TOP + 1.8)             # tallest front part ~1.6 (LQFP, crystal)
        f = p if f is None else f + p
    for ref, x0, y0, x1, y1 in d["B"]:
        if ref in ("U6", "SW1"):                                   # modelled on their own
            continue
        p = B(x0, y0, PCB_BOT - 3.3, x1, min(y1, GH), PCB_BOT)   # USB-C ~3.2, the rest much lower; J1's nose past
        # the board edge goes into the USB opening (its footprint box is wider than the 8.9 shell)
        b = p if b is None else b + p
    return f, b


def internals():
    fparts, bparts = board_parts()
    return dict(
        front_parts=fparts, back_parts=bparts,
        board=rr(GW, GH, GR, PCB_BOT, PCB_TOP) - B(-0.1, 18.1, PCB_BOT - 0.1, 1.35, 21.9, PCB_TOP + 0.1),
        e73=B(E73[0] + 1.15, E73[1] + 0.25, PCB_BOT - 2.0, E73[2] - 1.15, E73[3] - 1.15, PCB_BOT),
        battery=B(BATT_BOX[0], BATT_BOX[1], PCB_BOT - BATT_T, BATT_BOX[2], BATT_BOX[3], PCB_BOT),  # taped to board
        sw_act=B(SW_ACT[0], BTN_Y - SW_ACT[2], SW_ACT[3], SW_ACT[1], BTN_Y + SW_ACT[2], SW_ACT[4]),
        sw_body=B(SW_BODY[0], BTN_Y - SW_BODY[2], SW_BODY[3], SW_BODY[1], BTN_Y + SW_BODY[2], SW_BODY[4]),
        module=B(*BL[:2], MOD_BOT, *BL[2:], GLASS_BOT) + B(*SENSOR[:2], GLASS_BOT - 0.6, *SENSOR[2:], GLASS_BOT),
        fpc=B(FPC_BEND[0], FPC_BEND[1], MOD_BOT, FPC_BEND[2], FPC_BEND[3], GLASS_BOT - 0.4),
        glass=rr(GW, GH, GR, GLASS_BOT, GLASS_TOP),
        aa=B(AA[0], AA[1], GLASS_TOP, AA[2], AA[3], GLASS_TOP + 0.01),
        tape=tape_ring(),
        board_screws=[screw(x, y, BOARD_HEAD) for x, y in HOLES],
        ear_screws=[screw(x, y, TOP) for x, y in EARS])


# ---------------------------------------------------------------- back / front decoration helpers
def back_xy(u, v):
    """(u, v) seen looking at the back (u right, v up, origin = centre) -> model (x, y)"""
    return CX - u, CY + v


def deboss_back(part, sketch, depth):
    return part - Pos(0, 0, -0.2) * extrude(sketch, depth + 0.2)


def deboss_top(part, sketch, depth):
    return part - Pos(0, 0, TOP - depth) * extrude(sketch, depth + 0.5)


ROUNDED = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"


def inside_text(s, size=5, x=CX, y=48.0, depth=0.3):   # 2026-12-07: moved up from y 70 (bottom posts)
    """text cut into the inside of the floor, reads from the front when opened"""
    return Pos(x, Y(y), FLOOR - depth) * extrude(Text(s, font_size=size, font_path=ROUNDED), depth + 0.1)


def paint(sketch, depth, z_top=None):
    """render-only fill sitting 0.05 below the surface inside a debossed sketch (back if z_top None)"""
    if z_top is None:
        return Pos(0, 0, 0.05) * extrude(sketch, depth - 0.1)
    return Pos(0, 0, z_top - depth + 0.05) * extrude(sketch, depth - 0.1)


# ---------------------------------------------------------------- output
class Out:
    def __init__(self, folder):
        self.dir = os.path.join(HERE, folder)
        self.tmp = os.path.join(self.dir, "_tmp")
        os.makedirs(self.tmp, exist_ok=True)

    def save(self, part, name):
        export_step(part, os.path.join(self.dir, name + ".step"))
        p = os.path.join(self.dir, name + ".stl")
        export_stl(part, p, tolerance=0.01, angular_tolerance=0.1)
        return pv.read(p)

    def mesh(self, part, name="m"):
        p = os.path.join(self.tmp, name + ".stl")
        export_stl(part, p, tolerance=0.01, angular_tolerance=0.1)
        m = pv.read(p)
        os.remove(p)
        return m

    def done(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def path(self, name):
        return os.path.join(self.dir, name)


GLASS_STYLE = dict(color="#0b0c0e", smooth_shading=True, specular=0.9, specular_power=60)
STEEL = dict(color="#c3c7cc", smooth_shading=True, specular=0.6, specular_power=30)
CAM_FRONT = [(CX + 110, CY - 125, 105), (CX, CY, 6), (0, 0, 1)]
CAM_BACK = [(CX - 45, CY - 75, -175), (CX, CY, 0), (0, 1, 0)]
CAM_EXPLODE = [(CX + 150, CY - 175, 150), (CX, CY, 30), (0, 0, 1)]


def raking_back():
    key = pv.Light(position=(CX + 60, CY + 140, -55), focal_point=(CX, CY, 0), light_type="scene light", intensity=0.9)
    fill = pv.Light(position=CAM_BACK[0], focal_point=(CX, CY, 0), light_type="scene light", intensity=0.45)
    rim = pv.Light(position=(CX - 120, CY - 40, -60), focal_point=(CX, CY, 0), light_type="scene light", intensity=0.3)
    return [key, fill, rim]


def render(path, cam, parts, zoom=1.0, lights=None, size=(1800, 1200), bg="#f2f1ee"):
    pl = pv.Plotter(off_screen=True, window_size=size, lighting="light_kit" if lights is None else "none")
    for lt in lights or []:
        pl.add_light(lt)
    pl.set_background(bg)
    for m, style in parts:
        pl.add_mesh(m, **style)
    pl.camera_position = cam
    pl.camera.zoom(zoom)
    pl.enable_anti_aliasing("ssaa")
    pl.screenshot(path)
    pl.close()


# ---------------------------------------------------------------- sections (make_case.py section_plot style)
def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = ["PingFang SC", "Arial Unicode MS"]
    return plt


def cut_faces(shape, origin, normal, sdir):
    """exact plane section of a build123d shape -> [(triangles in (s, z), edge polylines in (s, z))]"""
    big = Plane(origin=origin, z_dir=normal) * Rectangle(500, 500)
    try:
        faces = (shape & big).faces()
    except Exception:
        return []
    o, d = np.asarray(origin, float), np.asarray(sdir, float)
    out = []
    for f in faces:
        verts, tris = f.tessellate(0.005, 0.1)
        P = np.array([[v.X, v.Y, v.Z] for v in verts])
        S = np.c_[(P - o) @ d, P[:, 2]]
        polys = [S[list(t)] for t in tris]
        edges = []
        for e in f.edges():
            Q = np.array([[p.X, p.Y, p.Z] for p in e.positions(list(np.linspace(0, 1, 16)))])
            edges.append(np.c_[(Q - o) @ d, Q[:, 2]])
        out.append((polys, edges))
    return out


def draw(ax, layers, origin, normal, sdir):
    from matplotlib.collections import PolyCollection
    from matplotlib.patches import Patch
    handles = []
    for shp, col, lab in layers:
        got = False
        for polys, edges in cut_faces(shp, origin, normal, sdir):
            ax.add_collection(PolyCollection(polys, facecolor=col, edgecolor=col, lw=0.7))
            for e in edges:
                ax.plot(e[:, 0], e[:, 1], color="k", lw=0.45)
            got = True
        if got:
            handles.append(Patch(fc=col, ec="k", lw=0.4, label=lab))
    return handles


def dim(ax, x0, x1, y, text, color="#c0392b", va="bottom", fs=10, dy=0.08):
    ax.annotate("", xy=(x0, y), xytext=(x1, y), arrowprops=dict(arrowstyle="<->", color=color, lw=1.0,
                                                                 shrinkA=0, shrinkB=0))
    ax.text((x0 + x1) / 2, y + (dy if va == "bottom" else -dy), text, color=color, ha="center", va=va, fontsize=fs,
            bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.5))


def vdim(ax, x, y0, y1, text, color="#c0392b", fs=10, side="right"):
    ax.annotate("", xy=(x, y0), xytext=(x, y1), arrowprops=dict(arrowstyle="<->", color=color, lw=1.0,
                                                                 shrinkA=0, shrinkB=0))
    ax.text(x + (0.12 if side == "right" else -0.12), (y0 + y1) / 2, text, color=color, va="center",
            ha="left" if side == "right" else "right", fontsize=fs, bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.5))


def note(ax, xy, xytext, text, fs=9.5, ha="left"):
    ax.annotate(text, xy=xy, xytext=xytext, fontsize=fs, ha=ha, va="center",
                arrowprops=dict(arrowstyle="->", color="#333", lw=0.8, shrinkA=2, shrinkB=1),
                bbox=dict(fc="white", ec="#bbb", alpha=0.95, boxstyle="round,pad=0.3"))


def zlines(ax, items, x, ha="right"):
    for z, t in items:
        ax.axhline(z, color="#999", lw=0.5, ls=":")
        ax.text(x, z + 0.05, t, ha=ha, va="bottom", fontsize=8.5, color="#333",
                bbox=dict(fc="white", ec="none", alpha=0.8, pad=0.3))


def layers_of(S, colors):
    return [(S["tub"], colors["tub"], "底壳"), (S["bezel"], colors["bezel"], "面框"),
            (S["carrier"], "#8b93a1", "托框"), (S["button"], colors["button"], "按键帽"),
            (S["battery"], "#c9a227", "电池 2.9"), (S["board"], "#2f7a3a", "PCB 1.0"),
            (S["e73"], "#5c6f8a", "E73（板背面）"),
            (S["module"], "#9aa7b8", "屏幕模组"), (S["fpc"], "#d98c3a", "排线弯折区（图纸）"),
            (S["glass"], "#111111", "玻璃 0.7"), (S["tape"], "#e8462e", "9448AB 双面胶 0.15"),
            (S["screws"], "#c3c7cc", "M2×8 沉头自攻")]


def section_glass(path, S, colors, title):
    """glass-edge section: whole width at y=40, left edge enlarged, bottom (FPC) edge enlarged at x=24"""
    plt = _plt()
    L = layers_of(S, colors)
    fig = plt.figure(figsize=(16, 14))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 2.1], width_ratios=[1, 1.05])
    a0, a1, a2 = fig.add_subplot(gs[0, :]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
    o40, n40, s40 = (0, Y(40.0), 0), (0, 1, 0), (1, 0, 0)
    h = draw(a0, L, o40, n40, s40)
    draw(a1, L, o40, n40, s40)
    xc = USB_X - 4.0                                  # x = 24: through the FPC zone and the USB opening
    draw(a2, L, (xc, 0, 0), (1, 0, 0), (0, -1, 0))
    for ax in (a0, a1, a2):
        ax.set_aspect("equal")
        ax.grid(alpha=0.15)
    a0.set_title("%s：横截面（板上 y=40 处切开，从下边看）" % title, fontsize=14)
    a0.set_xlim(-4, GW + 4)
    a0.set_ylim(-1.2, 14.6)
    a0.legend(handles=h, loc="upper center", ncol=7, fontsize=9.5, frameon=False, bbox_to_anchor=(0.5, -0.09))
    # left edge
    a1.set_title("左边放大：面框压玻璃黑边，托框 + 双面胶托住玻璃", fontsize=13)
    a1.set_xlim(-9.5, 8.2)
    a1.set_ylim(-1.0, 14.6)
    zlines(a1, [(TOP, "面框顶 %.2f" % TOP), (GLASS_TOP, "玻璃面 %.2f" % GLASS_TOP),
                (LEDGE_TOP, "托框台阶 %.2f" % LEDGE_TOP), (SEAM, "分缝 %.1f" % SEAM), (PCB_BOT, "PCB 底 %.1f" % PCB_BOT),
                (FLOOR, "底板 %.1f" % FLOOR)], 8.1)
    dim(a1, 0.0, PRESS["l"], TOP + 0.4, "压边 %.1f" % PRESS["l"])
    dim(a1, AA[0], PRESS["l"], TOP + 1.2, "压进显示区 %.2f（黑像素里）" % (PRESS["l"] - AA[0]), color="#1f6fb2")
    a1.axvline(AA[0], color="#1f6fb2", lw=0.8, ls="--")
    a1.text(AA[0] + 0.1, 6.5, "显示区 AA 边", color="#1f6fb2", fontsize=9, rotation=90, va="bottom")
    m = -9.3
    note(a1, (1.2, BZ_BOT + 0.02), (m, 13.3), "面框离玻璃 %.2f\n机械保险，不压死玻璃" % (BZ_GAP + GLASS_RELIEF))
    note(a1, (-CLG - WALL + 0.1, SEAM), (m, 10.9), "唯一分缝：面框平板压在侧墙顶上\n两边各倒 %.1f 斜角成一条细 V 线" % EDGE_C)
    note(a1, (-0.1, 11.75), (m, 8.7), "玻璃四周间隙 %.1f" % CLG)
    note(a1, (1.0, LEDGE_TOP + 0.08), (m, 6.9), "9448AB 1 mm 宽，离玻璃边 0.5–1.5\n定位、防尘、防松")
    note(a1, (1.6, 10.3), (m, 4.6), "托框台阶 1.4 厚\n在触摸层 / 背光外 %.1f" % KEEP)
    note(a1, (-1.2, 1.0), (m, 2.4), "侧壁 %.1f，底板 %.1f" % (WALL, FLOOR))
    a1.text(-9.1, 0.6, "总厚 %.2f（背面无脚）" % TOP, fontsize=9, color="#333")
    a1.set_xlabel("板上 x（mm）")
    # bottom edge
    a2.set_title("下边放大（x=%.0f，排线那头）：压边 %.1f，托框避开排线弯折" % (xc, PRESS["b"]), fontsize=13)
    a2.set_xlim(GH - 10.5, GH + CLG + WALL + 7.6)
    a2.set_ylim(-1.0, 14.6)
    zlines(a2, [(TOP, "%.2f" % TOP), (GLASS_TOP, "%.2f" % GLASS_TOP), (SEAM, "%.1f" % SEAM)], GH - 10.4, ha="left")
    dim(a2, GH - PRESS["b"], GH, TOP + 0.4, "压边 %.1f" % PRESS["b"])
    dim(a2, GH - PRESS["b"], AA[3], TOP + 1.2, "压进显示区 %.2f" % (AA[3] - (GH - PRESS["b"])), color="#1f6fb2")
    dim(a2, FPC_BEND[3], FPC_BEND[3] + 0.8, MOD_BOT - 0.5, "让位 0.8", color="#d98c3a", va="top")
    note(a2, (FPC_BEND[1] + 0.5, 9.3), (GH - 10.3, 3.6),
         "排线弯折区：背光下边往外 ≤1.0（图纸）\n托框台阶再往外 0.8 才开始", fs=9)
    mr = GH + CLG + WALL + 1.0
    note(a2, (GH - 1.0, LEDGE_TOP + 0.08), (mr, 12.4), "下边同样\n一圈 9448AB", fs=9)
    note(a2, (GH + CLG + WALL - 0.4, USB_Z), (mr, 4.8), "USB-C 开口\n周围墙减到 0.8\n让插头插到底", fs=9)
    note(a2, (GH + CLG - 0.55, 9.0), (mr, 8.6), "托框裙边 0.8", fs=9)
    a2.set_xlabel("板上 y（mm）")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def section_screw(path, S, colors, title):
    """45-degree section through the bottom-left ear screw and the board screw next to it"""
    plt = _plt()
    L = layers_of(S, colors)
    ex, ey = EARS[2]
    d_in = np.array([1, 1, 0]) / math.sqrt(2)          # model: from the ear towards the inside
    nrm = np.array([1, -1, 0]) / math.sqrt(2)
    org = (ex, Y(ey), 0)
    fig, axes = plt.subplots(2, 1, figsize=(14, 12.5), gridspec_kw=dict(height_ratios=[1, 2.1]))
    h = draw(axes[0], L, org, nrm, d_in)
    draw(axes[1], L, org, nrm, d_in)
    for ax in axes:
        ax.set_aspect("equal")
        ax.grid(alpha=0.15)
    a0, a1 = axes
    hx, hy = HOLES[1]
    sh = (hx - ex) * d_in[0] + (Y(hy) - Y(ey)) * d_in[1]
    a0.set_title("%s：过左下角螺丝 45° 斜切（左端是机身外角）" % title, fontsize=14)
    a0.set_xlim(-4.5, 60)
    a0.set_ylim(-1.2, 14.6)
    a0.legend(handles=h, loc="upper center", ncol=7, fontsize=9.5, frameon=False, bbox_to_anchor=(0.5, -0.09))
    a1.set_title("放大：两颗螺丝都直接自攻进底壳树脂（不用螺母、铜柱、AB 胶）", fontsize=13)
    a1.set_xlim(-9.5, 17.5)
    a1.set_ylim(-1.0, 14.8)
    zlines(a1, [(TOP, "面框顶 %.2f" % TOP), (SEAM, "分缝 %.1f" % SEAM), (PCB_TOP, "PCB 顶"), (PCB_BOT, "PCB 底"),
                (0, "背面")], 17.4)
    vdim(a1, -4.4, EAR_TIP, SEAM, "咬合 %.2f" % EAR_BITE, side="left")
    vdim(a1, -4.4, EAR_TIP - CHIP, EAR_TIP, "排屑 %.1f" % CHIP, color="#5a9a3a", side="left", fs=9)
    m = -9.3
    note(a1, (0.0, TOP - 0.5), (m, 13.6), "四角螺丝：沉头孔 90°\n螺丝头平齐面框")
    note(a1, (0.95, SEAM - 0.15), (m, 11.4), "孔口 0.3 导入角\n底孔 Ø1.65（M2 自攻）")
    note(a1, (-1.3, 2.0), (m, 2.0), "底壳实心角：孔壁 内 %.2f / 外 %.2f" % (EAR_D - IR - PILOT_R, corner_clear()[0]))
    vdim(a1, sh + 2.9, BOARD_TIP, PCB_BOT, "咬合 %.1f" % BOARD_BITE)
    vdim(a1, sh + 2.9, BOARD_TIP - BOARD_CHIP, BOARD_TIP, "排屑 %.1f" % BOARD_CHIP, color="#5a9a3a", fs=9)
    note(a1, (sh, BOARD_HEAD - 0.5), (sh + 3.6, 13.4),
         "主板螺丝：穿托框 + PCB，拧进底壳螺柱\n托框压住 PCB（螺丝头下 %.2f 厚）" % (BOARD_HEAD - 0.95 - PCB_TOP))
    note(a1, (sh + 2.4, (BOARD_TIP - BOARD_CHIP) / 2), (sh + 4.6, 1.6), "背面平整无脚：螺柱孔底下\n还剩 %.1f 实料" %
         (BOARD_TIP - BOARD_CHIP))
    note(a1, (sh + 2.3, LEDGE_TOP + 0.08), (sh + 4.6, 9.4), "托框台阶 + 双面胶 + 玻璃")
    note(a1, (sh - 0.4, 3.2), (sh + 4.6, 3.6), "底壳螺柱 Ø4.8，壁 1.6\n（≥4.4 / ≥1.2）")
    a1.set_xlabel("沿 45° 斜线的距离（mm，0 = 耳朵螺丝中心，右边往机身里）")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def section_button(path, S, colors, title):
    """section across the side key (plane y = BTN_Y) and across the Bluetooth corner posts"""
    plt = _plt()
    L = layers_of(S, colors) + [(S["sw_body"], "#3a3a3a", "按键本体（包络）"), (S["sw_act"], "#e0b000", "按键按钮（包络）")]
    fig, axes = plt.subplots(1, 2, figsize=(16, 7.5))
    a0, a1 = axes
    h = draw(a0, L, (0, Y(BTN_Y), 0), (0, 1, 0), (1, 0, 0))
    a0.set_xlim(-4.0, 6.0)
    a0.set_ylim(-0.5, 14.0)
    a0.set_title("%s：过侧键横切（左边是机身外）" % title, fontsize=13)
    zlines(a0, [(PCB_TOP, "PCB 正面 %.1f" % PCB_TOP), (PCB_BOT, "PCB 背面 %.1f" % PCB_BOT), (0, "背面 0")], 5.9)
    vdim(a0, -3.4, BTN_Z - STEM_H / 2 - HOLE_CLR, BTN_Z + STEM_H / 2 + HOLE_CLR, "孔 %.1f 高\n中心 %.1f" %
         (STEM_H + 2 * HOLE_CLR, BTN_Z), side="left")
    note(a0, (SW_ACT[0] + 0.1, (SW_ACT[3] + SW_ACT[4]) / 2), (1.0, 11.5),
         "按钮 %.2f–%.2f（实测本体 4.9–7.6 按收缩换算）\n帽内片离按钮名义 0.33、最近 0.03，不会一直按着" % (SW_ACT[3], SW_ACT[4]))
    a0.set_aspect("equal")
    a0.grid(alpha=0.15)
    a0.legend(handles=h, loc="upper center", ncol=4, fontsize=8.5, frameon=False, bbox_to_anchor=(0.5, -0.07))
    yb = (BLE_POSTS[0][1] + BLE_POSTS[0][3]) / 2
    draw(a1, L, (0, Y(yb), 0), (0, 1, 0), (1, 0, 0))
    a1.set_xlim(GW - 12, GW + 4.0)
    a1.set_ylim(-0.5, 14.0)
    a1.set_title("蓝牙角支撑：过右上角横切（y = %.1f，右边是机身外）" % yb, fontsize=13)
    zlines(a1, [(PCB_TOP, "PCB 正面"), (PCB_BOT, "PCB 背面"), (0, "背面")], GW - 11.8, ha="left")
    note(a1, (GW - 0.5, (FLOOR + PCB_BOT) / 2), (GW - 11, 3.0), "底壳新加的支撑柱\n顶到 PCB 背面（塑料，不挡天线）")
    note(a1, (GW - 1.0, LEDGE_BOT - 1.0), (GW - 11, 11.5), "托框原有的压柱从上面压住\n上下夹住这个角")
    a1.set_aspect("equal")
    a1.grid(alpha=0.15)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


# ---------------------------------------------------------------- checks
def checks(parts, I):
    """interference volumes between parts that must not touch, and the numbers the README quotes"""
    pairs = [("tub", "carrier"), ("tub", "bezel"), ("carrier", "bezel"), ("bezel", "glass"), ("carrier", "glass"),
             ("carrier", "module"), ("carrier", "fpc"), ("carrier", "board"), ("tub", "board"), ("tub", "battery"),
             ("tub", "e73"), ("tub", "button"), ("tub", "sw_act"), ("tub", "sw_body"),
             ("button", "sw_act"), ("button", "sw_body"), ("carrier", "sw_body"), ("button", "board"),
             ("carrier", "front_parts"), ("tub", "back_parts"), ("bezel", "module"), ("tub", "glass"), ("tub", "module")]
    allp = dict(parts)
    allp.update({k: v for k, v in I.items() if not isinstance(v, list)})
    res = []
    for a, b in pairs:
        v = (allp[a] & allp[b]).volume
        res.append((a, b, v))
    ex, ey = EARS[1]

    def dist(b):
        return math.hypot(max(b[0] - ex, 0, ex - b[2]), max(b[1] - ey, 0, ey - b[3]))
    return res, (dist(E73_BODY), dist(E73))


def report(name, parts, I):
    res, ant = checks(parts, I)
    bb = parts["tub"].bounding_box()
    lines = ["[%s]" % name,
             "外形 %.1f x %.1f，机身 %.1f x %.1f，厚 %.2f（背面无脚）" % (bb.size.X, bb.size.Y, OW, OH, TOP),
             "四角螺丝咬合 %.2f（孔壁 内 %.2f / 外 %.2f，头边离侧面 %.2f，顶面倒角处 %.2f），主板螺丝咬合 %.2f，右上角螺丝离 E73 模块 %.1f mm（离封装禁布框 %.1f）" %
             (EAR_BITE, EAR_D - IR - PILOT_R, *corner_clear(), BOARD_BITE, *ant),
             "主板螺丝：头顶 %.1f，尖离背面 %.1f，孔底下实料 %.1f（M2x8）" % (BOARD_HEAD, BOARD_TIP, BOARD_TIP - BOARD_CHIP),
             "侧键：孔中心离背面 %.2f，孔 %.1f x %.1f；蓝牙角支撑 %d 个" % (BTN_Z, STEM_W + 2 * HOLE_CLR, STEM_H + 2 * HOLE_CLR,
                                                                len(BLE_POSTS))]
    bad = [(a, b, v) for a, b, v in res if v > 1e-3]
    lines.append("干涉检查：%s" % ("全部为 0" if not bad else ", ".join("%s/%s %.3f mm3" % x for x in bad)))
    txt = "\n".join(lines)
    print(txt)
    return txt


# ---------------------------------------------------------------- one concept, end to end
def build_variant(folder, title, ear_r, ear_shape, style_bezel, style_tub, colors, paints=(), inside="",
                  bezel_kw=None):
    """style_bezel(b) / style_tub(t) add the concept's surface details. paints: [(sketch, depth, z_top|None, color)]
    render-only fills. Writes STL/STEP of every printed part, renders and sections into folder."""
    o = Out(folder)
    t = style_tub(tub(ear_r, ear_shape))
    if inside:
        t -= inside_text(inside)
    b = style_bezel(bezel(ear_r, ear_shape, **(bezel_kw or {})))
    c = carrier()
    k = button()
    parts = dict(tub=t, bezel=b, carrier=c, button=k)
    I = internals()
    txt = report(title, parts, I)
    M = dict(tub=o.save(t, "tub_底壳"), bezel=o.save(b, "bezel_面框"), carrier=o.save(c, "carrier_托框"),
             button=o.save(k, "button_按键帽"))
    for n, v in I.items():
        if isinstance(v, list):
            M[n] = [o.mesh(s, n + str(i)) for i, s in enumerate(v)]
        else:
            M[n] = o.mesh(v, n)
    allscrews = I["board_screws"] + I["ear_screws"]
    sc = allscrews[0]
    for s in allscrews[1:]:
        sc = sc + s
    M["screws"] = o.mesh(sc, "screws")
    PM = [(o.mesh(paint(s, d, z), "p%d" % i), (s, d, z, col)) for i, (s, d, z, col) in enumerate(paints)]

    def st(col, **kw):
        d = dict(color=col, smooth_shading=True, specular=0.25, specular_power=14, split_sharp_edges=True)
        d.update(kw)
        return d

    body = [(M["tub"], st(colors["tub"])), (M["bezel"], st(colors["bezel"])), (M["button"], st(colors["button"]))]
    body += [(m, STEEL) for m in M["ear_screws"]]
    body += [(m, st(sd[3])) for m, sd in PM]
    front = body + [(M["glass"], GLASS_STYLE), (M["aa"], dict(GLASS_STYLE, color="#1c2a3a"))]
    render(o.path("正面.png"), CAM_FRONT, front)
    render(o.path("背面.png"), CAM_BACK, body, lights=raking_back())
    ex = [(M["tub"], 0, st(colors["tub"])), (M["button"], 0, st(colors["button"])),
          (M["battery"], 0, dict(color="#c9cbcf", smooth_shading=True, specular=0.4)),
          (M["board"], 9, dict(color="#2f6b37", smooth_shading=True)), (M["e73"], 9, dict(color="#5c6f8a")),
          (M["carrier"], 19, st("#8b93a1")), (M["tape"], 27, dict(color="#e8462e")),
          (M["module"], 35, dict(color="#9aa0a8", smooth_shading=True)), (M["fpc"], 35, dict(color="#d98c3a")),
          (M["glass"], 35, GLASS_STYLE), (M["aa"], 35, dict(GLASS_STYLE, color="#1c2a3a")),
          (M["bezel"], 48, st(colors["bezel"]))]
    ex += [(m, 27, STEEL) for m in M["board_screws"]] + [(m, 60, STEEL) for m in M["ear_screws"]]
    ex += [(m, 48 if sd[2] is not None else 0, st(sd[3])) for m, sd in PM]
    render(o.path("爆炸图.png"), CAM_EXPLODE, [(m.translate((0, 0, dz), inplace=False), s) for m, dz, s in ex],
           zoom=1.05)
    S = dict(parts)
    S.update({n: v for n, v in I.items() if not isinstance(v, list)})
    S["screws"] = sc
    section_glass(o.path("截面_玻璃边.png"), S, colors, title)
    section_screw(o.path("截面_角螺丝.png"), S, colors, title)
    section_button(o.path("截面_侧键和蓝牙角.png"), S, colors, title)
    with open(o.path("检查.txt"), "w") as f:
        f.write(txt + "\n")
    o.done()
    return txt
