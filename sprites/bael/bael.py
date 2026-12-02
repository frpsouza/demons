"""Bael — sprite de chefe em pixel art (estilo plataforma de terror arcade, 16 bits).

Desenho original feito por código: formas sem antisserrilhado, sombreamento de 4 tons
por material (luz do alto à esquerda), contorno escuro e animações.

Gera em sprites/bael/:
  frames/*.png            quadros no tamanho nativo (96x80)
  bael_spritesheet.png    todos os quadros numa linha + bael_spritesheet.json
  bael_andar_x4.gif       prévia animada (andar), ampliada 4x
  bael_folha_x4.png       todos os quadros ampliados 4x sobre fundo escuro
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw

W, H = 120, 80
XO = 12   # deslocamento horizontal do desenho dentro do quadro
OUT = 1
HERE = os.path.dirname(os.path.abspath(__file__))


def hx(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# materiais sombreados: rampa claro, base, sombra, sombra profunda
RAMPS = {
    10: ["#ffd8a8", "#e89a68", "#b05a44", "#6a2630"],   # rosto do rei (pele avermelhada)
    11: ["#fff6a0", "#f8c838", "#c08018", "#704010"],   # coroa de ouro
    12: ["#6a7cc0", "#3c4888", "#252a5a", "#12142e"],   # gato (pelo azul-noite)
    13: ["#c8f060", "#74c038", "#3c8030", "#1c4020"],   # sapo (verde ácido)
    14: ["#ff7a8a", "#d0304a", "#88183a", "#480a22"],   # patas de aranha (carmim)
    15: ["#a878c8", "#6a3a90", "#401c60", "#200a34"],   # carapaça (púrpura)
    16: ["#fff0a0", "#ecc060", "#b48038", "#6a4818"],   # papo do sapo
    17: ["#8a6aa8", "#5a3e78", "#3a2450", "#1e1030"],   # barba bifurcada
}
# cores fixas (sem sombreamento)
FIXED = {
    OUT: "#120814",
    30: "#e8f838",   # olho do gato
    32: "#ff2038",   # rubi
    33: "#38a0ff",   # safira
    34: "#4a0816",   # interior da boca
    35: "#fff8e8",   # dentes
    36: "#ff7a20",   # olho do sapo
    37: "#ff4a7a",   # língua
    38: "#ece2c4",   # osso (garras, bigodes)
    39: "#ffffff",   # brilho
    40: "#ff3a1a",   # olhos em brasa do rei
    41: "#2a1018",   # sobrancelhas
    42: "#f090b0",   # interior da orelha / focinho
    43: "#2c6a28",   # verrugas
    44: "#b8ff50",   # fogo verde na boca
}


def palette_rgb():
    pal = {k: hx(v) for k, v in FIXED.items()}
    return pal


def ell(d, cx, cy, rx, ry, mat, outline=True):
    if outline:
        d.ellipse((cx - rx - 1, cy - ry - 1, cx + rx + 1, cy + ry + 1), fill=OUT)
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=mat)


def poly(d, pts, mat, outline=True):
    if outline:
        d.polygon(pts, fill=mat, outline=OUT)
    else:
        d.polygon(pts, fill=mat)


def thick(d, pts, w, mat):
    d.line(pts, fill=OUT, width=w + 2, joint="curve")
    for p in pts:
        d.ellipse((p[0] - (w + 2) / 2, p[1] - (w + 2) / 2, p[0] + (w + 2) / 2, p[1] + (w + 2) / 2), fill=OUT)
    d.line(pts, fill=mat, width=w, joint="curve")
    for p in pts[1:-1]:
        d.ellipse((p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2), fill=mat)


class OffsetDraw:
    """ImageDraw que desloca todas as coordenadas x em ox."""
    def __init__(self, d, ox):
        self.d, self.ox = d, ox

    def _xy(self, p):
        if p and isinstance(p[0], (tuple, list)):
            return [(x + self.ox, y) for x, y in p]
        return tuple(v + self.ox if i % 2 == 0 else v for i, v in enumerate(p))

    def __getattr__(self, name):
        f = getattr(self.d, name)
        return lambda xy, *a, **k: f(self._xy(xy), *a, **k)


def draw_frame(phase=None, yb=0, mouth_open=False):
    """phase: 0..3 do ciclo de andar (None = parado). yb: deslocamento vertical do corpo."""
    img = Image.new("L", (W, H), 0)
    d = OffsetDraw(ImageDraw.Draw(img), XO)
    Y = lambda v: v + yb
    ground = H - 2

    # ---- patas de aranha (4 de cada lado), atrás de tudo
    for side in (-1, 1):
        roots = [(48 + side * dx, Y(ry)) for dx, ry in ((24, 56), (18, 60), (12, 62), (6, 63))]
        for i, (rx, ry) in enumerate(roots):
            grp = (i + (side == 1)) % 2
            lift, fdx = 0, 0
            if phase is not None:
                if (phase == 0 and grp == 0) or (phase == 2 and grp == 1):
                    lift, fdx = 4, -3
                elif (phase == 0 and grp == 1) or (phase == 2 and grp == 0):
                    fdx = 2
            knee = (rx + side * (26 - 3 * i), Y(30 + 4 * i) - lift // 2)
            ankle = (knee[0] + side * (5 - i) + fdx // 2, Y(56 + i) - lift)
            foot = (ankle[0] + side * 2 + fdx, ground - lift)
            thick(d, [(rx, ry), knee], 4, 14)
            thick(d, [knee, ankle], 3, 14)
            thick(d, [ankle, foot], 2, 14)
            # garra de osso
            d.line([foot, (foot[0] + side, foot[1] - 2)], fill=38, width=2)

    # ---- carapaça
    ell(d, 48, Y(60), 28, 8, 15)
    for x in range(26, 72, 7):                         # espinhos na borda inferior
        poly(d, [(x, Y(66)), (x + 4, Y(66)), (x + 2, Y(71))], 15)

    # ---- cabeça de gato (esquerda)
    poly(d, [(10, Y(34)), (12, Y(19)), (21, Y(29))], 12)
    poly(d, [(24, Y(29)), (32, Y(18)), (34, Y(34))], 12)
    poly(d, [(13, Y(30)), (13, Y(23)), (18, Y(29))], 42, outline=False)
    poly(d, [(27, Y(29)), (31, Y(23)), (32, Y(31))], 42, outline=False)
    ell(d, 22, Y(41), 13, 11, 12)
    for ex in (15, 27):                                # olhos de fenda
        d.ellipse((ex - 3, Y(37), ex + 3, Y(41)), fill=30)
        d.line([(ex, Y(37)), (ex, Y(41))], fill=OUT)
        d.point((ex - 2, Y(38)), fill=39)
    poly(d, [(19, Y(43)), (23, Y(43)), (21, Y(45))], 42, outline=False)
    mo = 3 if mouth_open else 1                         # sibilo
    poly(d, [(15, Y(47)), (27, Y(47)), (21, Y(47 + mo + 1))], 34, outline=False)
    for fx in (16, 26):
        d.line([(fx, Y(47)), (fx, Y(48 + mo // 2))], fill=35)
    for wy, wx in ((44, 3), (46, 2), (48, 4)):         # bigodes
        d.line([(10, Y(45)), (wx, Y(wy))], fill=38)

    # ---- cabeça de sapo (direita)
    ell(d, 74, Y(47), 15, 10, 13)
    d.pieslice((60, Y(44), 88, Y(58)), 0, 180, fill=16)
    ell(d, 80, Y(37), 5, 5, 13)
    d.ellipse((77, Y(34), 83, Y(40)), fill=36)
    d.line([(78, Y(37)), (82, Y(37))], fill=OUT)
    d.point((78, Y(35)), fill=39)
    for wx, wy in ((66, 43), (70, 41), (85, 44), (74, 44), (68, 46)):
        d.point((wx, Y(wy)), fill=43)
        d.point((wx + 1, Y(wy)), fill=43)
    d.line([(60, Y(49)), (74, Y(51)), (88, Y(48))], fill=OUT, width=1)
    # língua enrolada para fora
    tongue = [(87, Y(49)), (91, Y(51)), (93, Y(55)), (90, Y(58)), (87, Y(56)), (89, Y(54))]
    if mouth_open:
        tongue = [(87, Y(49)), (92, Y(50)), (95, Y(53)), (94, Y(58)), (90, Y(60))]
    d.line(tongue, fill=OUT, width=4, joint="curve")
    d.line(tongue, fill=37, width=2, joint="curve")

    # ---- rosto do rei (centro, à frente)
    ell(d, 48, Y(41), 14, 17, 10)
    # barba bifurcada
    poly(d, [(42, Y(54)), (54, Y(54)), (55, Y(63)), (50, Y(59)), (48, Y(64)), (46, Y(59)), (41, Y(63))], 17)
    # nariz adunco
    poly(d, [(47, Y(36)), (50, Y(36)), (53, Y(46)), (50, Y(49)), (46, Y(47))], 10)
    # sobrancelhas em V
    poly(d, [(37, Y(32)), (46, Y(35)), (46, Y(37)), (37, Y(35))], 41, outline=False)
    poly(d, [(59, Y(32)), (50, Y(35)), (50, Y(37)), (59, Y(35))], 41, outline=False)
    # olhos em brasa
    for ex in (41, 55):
        d.ellipse((ex - 3, Y(37), ex + 3, Y(41)), fill=OUT)
        d.ellipse((ex - 2, Y(38), ex + 2, Y(40)), fill=40)
        d.point((ex - 1, Y(38)), fill=39)
    # rugas
    d.line([(38, Y(44)), (41, Y(48))], fill=OUT)
    d.line([(58, Y(44)), (55, Y(48))], fill=OUT)
    # boca com presas
    mh = 7 if mouth_open else 2
    poly(d, [(40, Y(51)), (56, Y(51)), (53, Y(51 + mh + 1)), (43, Y(51 + mh + 1))], 34)
    d.line([(42, Y(51)), (54, Y(51))], fill=35)
    for fx in (43, 53):
        d.line([(fx, Y(52)), (fx, Y(52 + mh // 2 + 1))], fill=35)
    if mouth_open:
        d.ellipse((45, Y(54), 51, Y(58)), fill=44)
        d.point((47, Y(55)), fill=39)

    # ---- coroa
    peaks = (34, 41, 48, 55, 62)
    top = [(33, Y(26))]
    for j, px in enumerate(peaks):
        top += [(px, Y(13 if j != 2 else 10))]
        if j < len(peaks) - 1:
            top += [((px + peaks[j + 1]) // 2, Y(20))]
    top += [(63, Y(26))]
    poly(d, top, 11)
    for j, px in enumerate(peaks):
        ty = Y(13 if j != 2 else 10)
        d.ellipse((px - 2, ty - 2, px + 2, ty + 2), fill=OUT)
        d.ellipse((px - 1, ty - 1, px + 1, ty + 1), fill=32 if j % 2 == 0 else 33)
    d.rectangle((46, Y(22), 50, Y(24)), fill=32)
    d.point((47, Y(22)), fill=39)
    for jx in (38, 57):
        d.rectangle((jx - 1, Y(22), jx + 1, Y(24)), fill=33)
    return np.array(img)


def shift(m, dy, dx):
    """valor de m em (y+dy, x+dx), False fora da imagem."""
    out = np.zeros_like(m)
    h, w = m.shape
    ys, yd = (slice(dy, h), slice(0, h - dy)) if dy >= 0 else (slice(0, h + dy), slice(-dy, h))
    xs, xd = (slice(dx, w), slice(0, w - dx)) if dx >= 0 else (slice(0, w + dx), slice(-dx, w))
    out[yd, xd] = m[ys, xs]
    return out


def render(L):
    rgba = np.zeros((H, W, 4), np.uint8)
    pal = palette_rgb()
    for m, col in pal.items():
        sel = L == m
        rgba[sel, :3] = col
        rgba[sel, 3] = 255
    for m, ramp in RAMPS.items():
        M = L == m
        if not M.any():
            continue
        c = [hx(v) for v in ramp]
        light = M & ~shift(M, -1, -1)
        deep = M & ~shift(M, 1, 1)
        shadow = M & ~shift(M, 3, 3) & ~deep
        for sel, col in ((M, c[1]), (shadow, c[2]), (deep, c[3]), (light & ~deep, c[0])):
            rgba[sel, :3] = col
            rgba[sel, 3] = 255
    # contorno externo
    a = rgba[:, :, 3] > 0
    edge = (shift(a, 0, 1) | shift(a, 0, -1) | shift(a, 1, 0) | shift(a, -1, 0)) & ~a
    rgba[edge, :3] = pal[OUT]
    rgba[edge, 3] = 255
    return rgba


RAMPS[18] = ["#f8ffb0", "#a8f050", "#3ca040", "#14402c"]   # fogo verde demoníaco
PW, PH = 24, 16


def draw_projectile(f):
    img = Image.new("L", (PW, PH), 0)
    d = ImageDraw.Draw(img)
    tail = [(21, 3 + f), (23, 8), (21, 13 - f)] if f == 0 else [(22, 2), (19, 8), (22, 14)]
    poly(d, [(9, 2), (18, 3)] + tail + [(18, 13), (9, 14)], 18)
    ell(d, 8, 8, 6, 6, 18)
    d.ellipse((5, 6, 9, 10), fill=39)
    d.point((4 + f, 4), fill=44); d.point((14, 12 - f), fill=44)
    return np.array(img)


def render_small(L, w, h):
    global W, H
    ow, oh = W, H
    W, H = w, h
    try:
        return render(L)
    finally:
        W, H = ow, oh


BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def vanish(rgba, amount):
    """some com pontilhado ordenado (amount 0..1 = fração removida)."""
    out = rgba.copy()
    by = BAYER4[np.arange(H)[:, None] % 4, np.arange(W)[None, :] % 4]
    out[by < amount, 3] = 0
    return out


def flash(rgba):
    out = rgba.copy()
    sel = out[:, :, 3] > 0
    out[sel, :3] = (255, 255, 255)
    return out


def main():
    os.makedirs(os.path.join(HERE, "frames"), exist_ok=True)
    frames = []
    for p in range(4):
        frames.append((f"andar_{p}", render(draw_frame(p, yb=0 if p % 2 == 0 else 1))))
    frames.append(("parado", render(draw_frame(None))))
    frames.append(("ataque", render(draw_frame(None, yb=-1, mouth_open=True))))
    frames.append(("dano", flash(render(draw_frame(None)))))
    base = render(draw_frame(None))
    for i, amt in enumerate((0.25, 0.5, 0.75), 1):
        frames.append((f"invisivel_{i}", vanish(base, amt)))

    proj = [Image.fromarray(render_small(draw_projectile(f), PW, PH), "RGBA") for f in (0, 1)]
    psheet = Image.new("RGBA", (PW * 2, PH), (0, 0, 0, 0))
    for f, im in enumerate(proj):
        im.save(os.path.join(HERE, "frames", f"sopro_rouco_{f}.png"))
        psheet.paste(im, (f * PW, 0))
    psheet.save(os.path.join(HERE, "sopro_rouco_spritesheet.png"))

    meta = []
    sheet = Image.new("RGBA", (W * len(frames), H), (0, 0, 0, 0))
    for i, (name, arr) in enumerate(frames):
        im = Image.fromarray(arr, "RGBA")
        im.save(os.path.join(HERE, "frames", f"bael_{name}.png"))
        sheet.paste(im, (i * W, 0))
        meta.append(dict(nome=name, x=i * W, y=0, w=W, h=H))
    sheet.save(os.path.join(HERE, "bael_spritesheet.png"))
    json.dump(dict(demonio="Bael", quadro=[W, H], animacoes=dict(
        andar=["andar_0", "andar_1", "andar_2", "andar_3"], parado=["parado"], ataque=["ataque"],
        dano=["dano"], invisivel=["invisivel_1", "invisivel_2", "invisivel_3"]), quadros=meta),
        open(os.path.join(HERE, "bael_spritesheet.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    bg = (34, 24, 48, 255)
    big = [Image.fromarray(a, "RGBA").resize((W * 4, H * 4), Image.NEAREST) for _, a in frames]
    gif = []
    for im in big[:4]:
        b = Image.new("RGBA", im.size, bg); b.alpha_composite(im); gif.append(b.convert("P", palette=Image.ADAPTIVE))
    gif[0].save(os.path.join(HERE, "bael_andar_x4.gif"), save_all=True, append_images=gif[1:], duration=160, loop=0)
    fol = Image.new("RGBA", (W * 4 * 5, H * 4 * 2 + PH * 4 + 32), bg)
    for i, im in enumerate(big):
        fol.alpha_composite(im, ((i % 5) * W * 4, (i // 5) * H * 4))
    for f, im in enumerate(proj):
        fol.alpha_composite(im.resize((PW * 4, PH * 4), Image.NEAREST), (16 + f * (PW * 4 + 16), H * 4 * 2 + 16))
    fol.save(os.path.join(HERE, "bael_folha_x4.png"))
    print(len(frames), "quadros")


if __name__ == "__main__":
    main()
