"""Champagne bottle stopper, all PLA, for a Bambu Lab A1 mini (180 x 180 x 180 mm).

Two printed parts, no hardware:

- ``gabel`` (the fork): a C-shaped collar slid sideways onto the neck under the bottle's
  ring (the lip the wire cage grips). Its flange is the grip you hold; above it an external
  thread rises around the ring.
- ``kappe`` (the cap): a nut with an internal thread and a tapered plug in its centre.
  Screwed down onto the fork, it pulls the plug's cone into the bore and seals on the bore's
  edge. The screw gives the preload and takes up the spread between bottles.

The bottle numbers are typical values for a champagne ring, not a standard's: measure the
bottle with calipers and set them in the parameters (``lip_d``, ``lip_h``, ``neck_d``,
``bore_d``).

Models: ``champagne_stopper`` (both parts on a reference neck, as used),
``champagne_stopper_gabel`` and ``champagne_stopper_kappe`` (each as it prints),
``champagne_stopper_plate`` (both on one A1 mini plate: export it as the 3MF).

Check: cad model dfm "$ID" --process printing --technology fdm --material pla
  --build-volume 180x180x180 --nozzle 0.4 --layer-height 0.2
"""

import math

import build123d as bd

from cad import model

# The bottle, a Jules Mumm Sekt measured with calipers (the first print, made for typical
# champagne numbers of 29.5 / 7 / 26 mm, was too tight on it). The ring height is the first
# print's 7 mm: a fork for the measured 17 mm stood so high that the cap met its top before the
# cone reached the bore. The wide slot runs the whole core, so a ring up to 13 mm still fits.
LIP_D = model.param("lip_d", 33.0, min=27, max=35, unit="mm")     # ring outside diameter
LIP_H = model.param("lip_h", 7.0, min=4, max=20, unit="mm")       # mouth to the ring's underside
NECK_D = model.param("neck_d", 28.5, min=23, max=31, unit="mm")   # neck just under the ring
BORE_D = model.param("bore_d", 17.5, min=16, max=19, unit="mm")   # bore at the mouth

# Fits for FDM PLA with a 0.4 mm nozzle.
SLIDE_GAP = 0.5      # radial play of the fork around the neck and the ring
THREAD_GAP = 0.35    # radial play between the two threads

# The thread: coarse, right-hand, its flanks 45 degrees from the layers so both parts print
# standing without support (an ISO thread's 30 degree flanks would overhang).
PITCH = 4.0
DEPTH = 1.3
FLANK_DEG = 45.0
FORK_ROOT_R = 20.5   # the first cap's thread, so the printed cap is reused; 3.5 mm of wall round a 34 mm slot
FORK_CREST_R = FORK_ROOT_R + DEPTH
FORK_RIDGE = 3.2     # the fork ridge's width at its root
CAP_ROOT_R = FORK_CREST_R + THREAD_GAP
CAP_CREST_R = FORK_ROOT_R + THREAD_GAP
CAP_RIDGE = 3.2      # the cap ridge's width at its root

THREAD_STOP_DEG = 66.0   # the thread ends this far each side of the C's mouth, radially, past the rounded tips

# The fork, in bottle coordinates: the mouth at z = 0, the ring's underside at z = -LIP_H.
FLANGE_T = 6.0
FLANGE_D = 56.0     # wider than the cap: the grip you hold while screwing
FORK_TOP = 6.0

# The plug: a cylinder, then a cone that seals on the bore's edge.
PLUG_D = 19.0
PLUG_TIP_D = 15.0
CONE_L = 12.0
STEM_L = 7.0

# The cap.
CAP_D = 50.0
CAP_TOP = 3.0
CAP_INNER_H = 15.0
GRIP_RIBS = 24

PLA_FORK = "#2b2b2b"   # PLA black, from the stock
PLA_CAP = "#f2f2ee"    # PLA white


def _cone_seat():
    """How far above the mouth the cone's top stands when it seals in a bore of BORE_D."""
    taper = (PLUG_D - PLUG_TIP_D) / CONE_L
    return (PLUG_D - BORE_D) / taper


def _ridge(root_r, crest_r, root_w, z0, height, phase_z):
    """A thread ridge swept along a right-hand helix, from root_r out (or in) to crest_r.

    The ridge sits 0.3 mm inside the wall it stands on, so it fuses with it. phase_z is a
    height its centre passes through at angle 0; the helix starts one pitch below z0.
    """
    flank = 1 / math.tan(math.radians(FLANK_DEG))   # axial run per millimetre of depth
    embed = 0.3 if crest_r > root_r else -0.3
    base_r = root_r - embed
    half_base = root_w / 2 + abs(embed) * flank
    half_crest = root_w / 2 - abs(crest_r - root_r) * flank
    start = phase_z + PITCH * math.floor((z0 - phase_z) / PITCH) - PITCH
    turns_h = (z0 + height + 2 * PITCH) - start
    path = bd.Helix(PITCH, turns_h, root_r, center=(0, 0, start))
    pts = [(base_r, start - half_base), (crest_r, start - half_crest),
           (crest_r, start + half_crest), (base_r, start + half_base)]
    profile = bd.Face(bd.Wire.make_polygon([(x, 0, z) for x, z in pts], close=True))
    return bd.sweep(profile, path=path, is_frenet=True)


def _bottle_neck():
    """A reference neck: the mouth, the ring and the neck below it (not printed)."""
    r_lip, r_neck, r_bore = LIP_D / 2, NECK_D / 2, BORE_D / 2
    pts = [(r_bore, -60), (r_bore, -1.0), (r_bore + 1.0, 0), (r_lip - 2.0, 0),
           (r_lip, -2.0), (r_lip, -LIP_H + 1.0), (r_lip - 0.5, -LIP_H),
           (r_neck, -LIP_H), (r_neck, -35), (r_neck + 3.0, -60)]
    profile = bd.Face(bd.Wire.make_polygon([(x, 0, z) for x, z in pts], close=True))
    neck = bd.revolve(profile, bd.Axis.Z)
    neck.label = "flaschenhals_referenz"
    neck.color = "#2f6b3a80"
    return neck


def _fork():
    """The fork in bottle coordinates."""
    z_flange = -LIP_H - FLANGE_T
    flange = bd.Pos(0, 0, z_flange) * bd.Cylinder(
        FLANGE_D / 2, FLANGE_T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    flange = bd.chamfer(flange.edges().filter_by(bd.GeomType.CIRCLE), 0.8)
    # Grip notches round the flange's rim.
    for i in range(18):
        a = 360 / 18 * i
        notch = bd.Rot(0, 0, a) * bd.Pos(FLANGE_D / 2 + 1.2, 0, z_flange) * bd.Cylinder(
            2.2, FLANGE_T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        flange -= notch

    core_h = FORK_TOP + LIP_H
    # The core round the ring: a C, its slot open towards -Y, the arms' tips rounded.
    half = (LIP_D + 2 * SLIDE_GAP) / 2
    c_face = bd.Circle(FORK_ROOT_R) - (bd.Circle(half) + bd.Pos(0, -40) * bd.Rectangle(2 * half, 80))
    c_face = bd.fillet([v for v in c_face.vertices() if v.Y < -1], 1.5)
    core = bd.Pos(0, 0, -LIP_H) * bd.extrude(c_face, core_h)
    thread = _ridge(FORK_ROOT_R, FORK_CREST_R, FORK_RIDGE, -LIP_H, core_h, phase_z=0.0)
    # Keep the thread between the flange and the top, with a 45 degree lead-in at the top.
    straight = core_h - (FORK_CREST_R + 1.1 - FORK_ROOT_R + 0.01)
    envelope = bd.Pos(0, 0, -LIP_H) * bd.Cylinder(
        FORK_CREST_R + 0.5, straight, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    envelope += bd.Pos(0, 0, -LIP_H + straight) * bd.Cone(
        FORK_CREST_R + 0.5, FORK_ROOT_R - 0.6, core_h - straight,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # The thread stops short of the C's mouth on a radial face: cut by the slot's plane its
    # crest would end in a feather edge.
    mouth = math.radians(THREAD_STOP_DEG)
    wedge = bd.Pos(0, 0, -LIP_H - 1) * bd.extrude(bd.Polygon(
        (0, 0), (-60 * math.sin(mouth), -60 * math.cos(mouth)), (0, -80),
        (60 * math.sin(mouth), -60 * math.cos(mouth)), align=None), core_h + 2)
    fork = flange + core + ((thread & envelope) - wedge)

    # The flange's slot, narrower: it holds the ring from below.
    def slot(width, z0, h):
        r = width / 2
        return (bd.Pos(0, 0, z0) * bd.Cylinder(r, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
                + bd.Pos(0, -40, z0) * bd.Box(width, 80, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)))

    fork -= slot(NECK_D + 2 * SLIDE_GAP, z_flange - 1, FLANGE_T + 1.01)
    fork.label = "gabel"
    fork.color = PLA_FORK
    return fork


def _cap():
    """The cap in bottle coordinates, screwed down to where its cone seals."""
    cone_top = _cone_seat()
    underside = cone_top + STEM_L
    z_bottom = underside - CAP_INNER_H
    shell = bd.Pos(0, 0, z_bottom) * bd.Cylinder(
        CAP_D / 2, CAP_INNER_H + CAP_TOP, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    shell = bd.chamfer(shell.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.Z)[-1:], 1.5)
    for i in range(GRIP_RIBS):
        a = 360 / GRIP_RIBS * i
        shell -= bd.Rot(0, 0, a) * bd.Pos(CAP_D / 2 + 0.6, 0, z_bottom - 1) * bd.Cylinder(
            1.6, CAP_INNER_H + CAP_TOP + 2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    bore = bd.Pos(0, 0, z_bottom - 1) * bd.Cylinder(
        CAP_ROOT_R, CAP_INNER_H + 1, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # A 45 degree lead-in at the cap's mouth.
    mouth = bd.Pos(0, 0, z_bottom - 0.01) * bd.Cone(
        CAP_ROOT_R + 1.0, CAP_CREST_R - 0.5, CAP_ROOT_R + 1.0 - CAP_CREST_R + 0.5,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    cap = shell - bore
    # The nut's ridge sits in the fork's groove: half a pitch from the fork's ridge.
    ridge = _ridge(CAP_ROOT_R, CAP_CREST_R, CAP_RIDGE, z_bottom, CAP_INNER_H, phase_z=PITCH / 2)
    inner = bd.Pos(0, 0, z_bottom) * bd.Cylinder(
        CAP_ROOT_R + 0.31, CAP_INNER_H + 0.01, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    cap = (cap + (ridge & inner)) - mouth

    plug = bd.Pos(0, 0, cone_top) * bd.Cylinder(
        PLUG_D / 2, STEM_L + 0.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    plug += bd.Pos(0, 0, cone_top - CONE_L) * bd.Cone(
        PLUG_TIP_D / 2, PLUG_D / 2, CONE_L, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    plug = bd.chamfer(plug.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.Z)[0:1], 1.0)
    cap += plug
    cap.label = "kappe"
    cap.color = PLA_CAP
    return cap


def _fork_as_printed():
    fork = bd.Pos(0, 0, LIP_H + FLANGE_T) * _fork()
    return fork


def _cap_as_printed():
    cap = _cap()
    top = cap.bounding_box().max.Z
    printed = bd.Pos(0, 0, top) * (bd.Rot(180, 0, 0) * cap)
    return printed


@model
def champagne_stopper():
    neck, fork, cap = _bottle_neck(), _fork(), _cap()
    return bd.Compound(children=[neck, fork, cap], label="champagne_stopper")


@model
def champagne_stopper_gabel():
    fork = _fork_as_printed()
    fork.label, fork.color = "gabel", PLA_FORK
    return fork


@model
def champagne_stopper_kappe():
    cap = _cap_as_printed()
    cap.label, cap.color = "kappe", PLA_CAP
    return cap


@model
def champagne_stopper_plate():
    fork = bd.Pos(-33, 0, 0) * _fork_as_printed()
    cap = bd.Pos(33, 0, 0) * _cap_as_printed()
    fork.label, fork.color = "gabel", PLA_FORK
    cap.label, cap.color = "kappe", PLA_CAP
    return bd.Compound(children=[fork, cap], label="champagne_stopper_plate")


if __name__ == "__main__":
    champagne_stopper()
    champagne_stopper_gabel()
    champagne_stopper_kappe()
    champagne_stopper_plate()
