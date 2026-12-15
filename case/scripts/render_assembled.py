"""assembled product renders of V5 (black tub + black / white bezel): stills and a turntable GIF -> v5_lobe/合体_*.png/.gif"""
import math
import os
import sys

import numpy as np
import pyvista as pv
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bezel_base as bb  # noqa: E402

pv.OFF_SCREEN = True
D = os.path.join(bb.HERE, "v5_lobe")
BLACK, WHITE, STEEL = (0.011, 0.011, 0.012), "#fdfcfa", "#e2e4e8"     # PBR colours are linear, so black is very low
BG = ("#cfd3d8", "#eef0f2")


def studio():
    """soft-box environment for PBR: light grey room, bright ceiling panel and two side strips"""
    n, faces = 128, []
    v, u = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    for d in ((np.ones_like(u), -v, -u), (-np.ones_like(u), -v, u), (u, np.ones_like(u), v), (u, -np.ones_like(u), -v),
              (u, -v, np.ones_like(u)), (-u, -v, -np.ones_like(u))):
        x, y, z = (c / np.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) for c in d)
        g = 0.42 + 0.22 * z + 0.45 * np.exp(-((z - 0.85) / 0.28) ** 2) + 0.30 * np.exp(-((x + 0.9) / 0.25) ** 2)
        im = (np.clip(g, 0, 1) * 255).astype(np.uint8)
        faces.append(pv.numpy_to_texture(np.dstack([im] * 3)).to_image())
    t = pv.Texture()
    t.SetCubeMap(True)
    for i, f in enumerate(faces):
        t.SetInputDataObject(i, f)
    t.SetMipmap(True)
    t.SetInterpolate(True)
    return t


def load(n):
    m = pv.read(os.path.join(D, n)).clean()
    return m.compute_normals(split_vertices=True, feature_angle=25, consistent_normals=True, auto_orient_normals=True)


def to_mesh(s):
    v, t = s.tessellate(0.02, 0.15)
    m = pv.PolyData(np.array([[p.X, p.Y, p.Z] for p in v]), np.hstack([[3, *q] for q in t])).clean()
    return m.compute_normals(split_vertices=True, feature_angle=25)


def screen():
    w, h = 960, 1280
    im = Image.new("RGB", (w, h), "#000")
    d = ImageDraw.Draw(im)
    f = lambda s: ImageFont.truetype("/System/Library/Fonts/STHeiti Medium.ttc", s)  # noqa: E731
    cx = w // 2
    d.rounded_rectangle((cx - 95, 500, cx + 95, 650), 30, fill="#f2f2f2")
    d.arc((cx - 62, 395, cx + 62, 519), 180, 360, fill="#f2f2f2", width=24)
    for x in (cx - 62, cx + 39):
        d.rectangle((x, 455, x + 23, 510), fill="#f2f2f2")
    d.ellipse((cx - 18, 553, cx + 18, 589), fill="#000")
    d.rectangle((cx - 7, 575, cx + 7, 615), fill="#000")
    d.text((cx, 765), "xw1", font=f(96), fill="#fff", anchor="mm")
    d.text((cx, 1060), "轻触解锁", font=f(50), fill="#9aa0a8", anchor="mm")
    return pv.numpy_to_texture(np.array(im))


ENV, SCR = studio(), screen()
TUB, BEZEL, KEY = load("tub_底壳.stl"), load("bezel_面框.stl"), load("button_按键帽.stl")
SCREWS = [to_mesh(bb.screw(x, y, bb.TOP)) for x, y in bb.EARS]


def shadow():
    """soft contact shadow on the table: blurred outline on a transparent card"""
    k, m = 6, 25
    b = TUB.bounds
    w, h = int((b[1] - b[0] + 2 * m) * k), int((b[3] - b[2] + 2 * m) * k)
    a = Image.new("L", (w, h), 0)
    ImageDraw.Draw(a).rounded_rectangle((m * k, m * k, w - m * k, h - m * k), 20, fill=255)
    a = np.maximum(np.array(a.filter(ImageFilter.GaussianBlur(9 * k // 2))) * 0.42, np.array(a.filter(ImageFilter.GaussianBlur(9))) * 0.6)
    t = pv.numpy_to_texture(np.dstack([np.full((h, w, 3), 40, np.uint8), a.astype(np.uint8)]))
    q = pv.PolyData(np.array([(b[0] - m, b[2] - m, -0.1), (b[1] + m, b[2] - m, -0.1), (b[1] + m, b[3] + m, -0.1),
                              (b[0] - m, b[3] + m, -0.1)], float), [4, 0, 1, 2, 3])
    q.active_texture_coordinates = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)
    return q, t


def scene(size, bezel, table=True):
    pl = pv.Plotter(off_screen=True, window_size=size, lighting="none")
    pl.set_background(BG[0], top=BG[1])
    pl.set_environment_texture(ENV, is_srgb=True)
    pl.renderer.SetBackgroundTexture(None)
    if hasattr(pl.renderer, "environment_texture_skybox"):
        pl.remove_actor("skybox", render=False)
    for p, i in (((bb.CX - 120, bb.CY + 90, 220), 1.5), ((bb.CX + 160, bb.CY - 120, 120), 0.8),
                 ((bb.CX - 160, bb.CY - 120, 40), 0.6), ((bb.CX, bb.CY - 60, -200), 1.0)):
        pl.add_light(pv.Light(position=p, focal_point=(bb.CX, bb.CY, 6), light_type="scene light", intensity=i))
    if table:
        sq, st = shadow()
        pl.add_mesh(sq, texture=st, lighting=False)
    mat = dict(pbr=True, metallic=0.0, roughness=0.5)
    pl.add_mesh(TUB, color=BLACK, **mat)
    pl.add_mesh(KEY, color=BLACK, **mat)
    pl.add_mesh(BEZEL, color=bezel, **mat)
    pl.add_mesh(to_mesh(bb.rr(bb.GW, bb.GH, bb.GR, bb.GLASS_BOT, bb.GLASS_TOP)), color="#030304", pbr=True, metallic=0.0,
                roughness=0.12)
    a = bb.AA
    z = bb.GLASS_TOP + 0.02
    q = pv.PolyData(
        np.array([(a[0], bb.Y(a[3]), z), (a[2], bb.Y(a[3]), z), (a[2], bb.Y(a[1]), z), (a[0], bb.Y(a[1]), z)], float),
        [4, 0, 1, 2, 3])
    q.active_texture_coordinates = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)
    pl.add_mesh(q, texture=SCR, lighting=False)
    for s, (x, y) in zip(SCREWS, bb.EARS):
        pl.add_mesh(s, color=STEEL, pbr=True, metallic=0.85, roughness=0.35)
        for wx, wy in ((2.0, 0.42), (0.42, 2.0)):
            pl.add_mesh(pv.Cube(center=(x, bb.Y(y), bb.TOP + 0.005), x_length=wx, y_length=wy, z_length=0.02), color="#2a2b2e", lighting=False)
    ux, uy, uz = bb.USB_X, bb.Y(bb.GH), bb.USB_Z                       # USB-C socket behind the opening
    from build123d import Plane, Pos, SlotOverall, extrude
    shell = Pos(ux, uy, uz) * extrude(Plane.XZ * SlotOverall(8.94, 3.16), -6) - \
        Pos(ux, uy - 0.1, uz) * extrude(Plane.XZ * SlotOverall(8.34, 2.56), -5)
    pl.add_mesh(to_mesh(shell), color=STEEL, pbr=True, metallic=0.8, roughness=0.35)
    pl.add_mesh(pv.Cube(center=(ux, uy + 2.7, uz), x_length=6.6, y_length=4.2, z_length=0.7), color="#111111")
    pl.enable_anti_aliasing("ssaa")
    return pl


def shot(bezel, cam, size=(1500, 1150), zoom=1.0):
    pl = scene(size, bezel, cam[0][2] > 0)
    pl.camera_position = cam
    pl.camera.view_angle = 22
    pl.camera.zoom(zoom)
    im = Image.fromarray(pl.screenshot(return_img=True))
    pl.close()
    return im


def orbit(az, el, r=275, up=(0, 0, 1), c=None):
    az, el = math.radians(az), math.radians(el)
    c = c or (bb.CX, bb.CY, bb.TOP / 2)
    return [(c[0] + r * math.cos(el) * math.sin(az), c[1] - r * math.cos(el) * math.cos(az), c[2] + r * math.sin(el)), c, up]


if __name__ == "__main__":
    F = lambda s: ImageFont.truetype("/System/Library/Fonts/STHeiti Medium.ttc", s)  # noqa: E731
    W, H = 1100, 1000
    sheet = Image.new("RGB", (2 * W, 2 * H), "#fff")
    cells = [(BLACK, orbit(-28, 48), "黑框 + 黑壳"), (WHITE, orbit(-28, 48), "白框 + 黑壳"),
             (WHITE, orbit(-58, 24, 125, c=(0, -27, 6)), "侧面：圆头按键"), (BLACK, orbit(24, -52, 290, (0, 1, 0)), "背面和 USB 口")]
    for i, (b, cam, t) in enumerate(cells):
        im = shot(b, cam, (W, H))
        ImageDraw.Draw(im).text((40, 34), t, font=F(42), fill="#222")
        sheet.paste(im, ((i % 2) * W, (i // 2) * H))
    sheet.save(os.path.join(D, "合体_效果图.png"))
    if "--gif" in sys.argv:
        fr = []
        n = 48
        pls = [scene((620, 520), b) for b in (BLACK, WHITE)]
        for pl in pls:
            pl.show(auto_close=False)
        for k in range(n):
            f = Image.new("RGB", (1240, 520))
            for j, pl in enumerate(pls):
                pl.camera_position = orbit(-30 + 360 * k / n, 35, 290)
                pl.camera.view_angle = 22
                pl.reset_camera_clipping_range()
                pl.render()
                f.paste(Image.fromarray(pl.screenshot(return_img=True)), (j * 620, 0))
            fr.append(f.convert("P", palette=Image.ADAPTIVE, colors=128))
        fr[0].save(os.path.join(D, "合体_转圈.gif"), save_all=True, append_images=fr[1:], duration=90, loop=0)
