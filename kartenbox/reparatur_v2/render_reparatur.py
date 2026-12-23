"""Ansichten. Aufruf: python3 render_reparatur.py [name ...]"""
import os, sys
import pyvista as pv
import reparatur as R
from reparatur import V, D
sys.path.insert(0, os.path.join(R.HERE, ".."))
from render import poly
pv.OFF_SCREEN = True
O, B, C, S = "#e9772b", "#ecdcbf", "#7fa7c9", "#8d8d93"
P = dict(base=R.base_drilled(), m3=R.e_screws(), blk=R.block(), lid=R.lid_broken(), inlay=V.inlay(), hp=V.pin() + V.pin().mirror([1, 0, 0]), cards=V.cards_stack(V.card_mesh()),
         aus=R.outer_frame(), inn=R.inner_bar(), ins=R.insert(), clip=R.clip(), pin=R.clip_pin(), s=R.screws())
LID = {"lid": O, "aus": B, "inn": B, "clip": B, "pin": B, "s": S}
FIX = {"base": O, "inlay": B, "hp": B, "ins": B, "cards": C, "m3": S, "blk": B}


def shot(name, ang=0, eye=(330, -360, 260), focus=(0, 0, 55), zoom=1.0, clip_x=None, skip=(), off={}, size=(1500, 1100)):
    pl = pv.Plotter(off_screen=True, window_size=size); pl.set_background("#f5f0e8")
    for n, col in {**FIX, **LID}.items():
        if n in skip: continue
        m = P[n]
        if n in off: m = m.translate(off[n])
        if n in LID and ang: m = V.rot_lid(m, ang)
        if clip_x is not None: m = m ^ V.box(-400, -400, -400, clip_x, 400, 400)
        if m.is_empty(): continue
        pl.add_mesh(poly(m), color=col, smooth_shading=True, split_sharp_edges=True, feature_angle=35, specular=0.2)
    pl.enable_lightkit(); pl.camera_position = [eye, focus, (0, 0, 1)]; pl.camera.zoom(zoom)
    pl.screenshot(os.path.join(R.HERE, "out", name)); pl.close()


VIEWS = {
    "r_zu.png": dict(eye=(210, -400, 210)),
    "r_nah.png": dict(eye=(190, -190, 95), focus=(0, -57, 74), zoom=3.0),
    "r_schnitt_haken.png": dict(eye=(400, -56, 72), focus=(0, -56, 72), clip_x=0.0, skip=("cards",), zoom=4.2),
    "r_offen.png": dict(ang=80, eye=(170, -420, 300), focus=(0, 0, 85)),
    "r_verschluss.png": dict(eye=(130, -240, 120), focus=(0, -52, 82), zoom=2.6),
    "r_schnitt.png": dict(eye=(400, -52, 82), focus=(0, -52, 82), clip_x=0.0, skip=("cards",), zoom=3.2),
    "r_schnitt_schraube.png": dict(eye=(400, -52, 86), focus=(0, -52, 86), clip_x=R.X_S, skip=("cards",), zoom=3.2),
    "r_einsatz.png": dict(eye=(230, -150, 190), focus=(0, -58, 72), zoom=2.3, skip=("cards", "inlay", "hp", "lid", "aus", "inn", "clip", "pin", "s"), off={"ins": (0, -16, 0), "m3": (0, -34, 0), "blk": (0, 14, 0)}),
    "r_innen.png": dict(eye=(60, 150, 230), focus=(0, -45, 75), zoom=2.0, skip=("cards", "lid", "aus", "inn", "clip", "pin", "s")),
    "r_schnitt_einsatz.png": dict(eye=(400, -46, 76), focus=(0, -46, 76), clip_x=R.X_E, skip=("cards",), zoom=4.0),
    "r_explosion.png": dict(eye=(260, -300, 170), focus=(0, -75, 82), zoom=1.7, skip=("cards", "inlay", "hp"), off={"s": (0, -62, 0), "aus": (0, -38, 0), "clip": (0, -90, 0), "pin": (48, -38, 0), "ins": (0, -14, 0), "m3": (0, -28, 0)}),
}
for n in (sys.argv[1:] or VIEWS):
    shot(n, **VIEWS[n]); print("ok", n)
