"""Gera sprites estilo 16 bits a partir das ilustrações dos demônios.

Uso:
    python sprites/gerar_sprites.py [--size 96] [--fonte dominio_publico]

Para cada ilustração em <fonte>/ilustracoes/NN-nome.ext:
  1. separa a figura do fundo (densidade de traço + morfologia);
  2. reduz para o tamanho do sprite;
  3. quantiza numa rampa de 6 cores do metal do demônio, com dithering Bayer 4x4;
  4. aplica contorno de 1 px e fundo transparente.

Saídas em sprites/<fonte>/:
  NN-nome.png          sprite no tamanho nativo (ex.: 96x96)
  x4/NN-nome.png       ampliação 4x (vizinho mais próximo) para visualizar
  spritesheet.png      todos os sprites numa grade
  spritesheet.json     coordenadas de cada sprite na folha
"""
import argparse, json, os, re
import numpy as np
import cv2
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Rampa escuro -> claro (6 cores) por metal da Goetia
RAMPS = {
    "GOLD":    ["#1a0f05", "#4a2a0a", "#8a5a12", "#c9922a", "#f0cc5a", "#fff2b0"],
    "SILVER":  ["#0e1018", "#2c3344", "#5a6478", "#8f9ab0", "#c4cddc", "#f2f5fa"],
    "IRON":    ["#140808", "#3d1212", "#6e2418", "#a3402a", "#d0744a", "#f2b98a"],
    "MERCURY": ["#0a0f1a", "#16304f", "#2a5a8a", "#4a90c0", "#8cc8e8", "#e0f6ff"],
    "TIN":     ["#0f1412", "#28352f", "#4a5e54", "#77907f", "#a9c2b0", "#e2efe6"],
    "COPPER":  ["#120a06", "#3a1a0c", "#6e3417", "#a85a2a", "#d98e4f", "#f7c99a"],
    "LEAD":    ["#0b0a12", "#231f33", "#433a5c", "#6a5e8a", "#9a8fb8", "#d2cbe6"],
}
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16.0


def hex2rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def figure_mask(gray):
    """Máscara da figura: regiões de traço denso, sem hachura rala de fundo."""
    h, w = gray.shape
    k = max(5, int(round(max(h, w) * 0.025)) | 1)
    ink = (gray < 150).astype(np.float32)
    dens = cv2.GaussianBlur(ink, (k, k), 0)
    d8 = (np.clip(dens, 0, 1) * 255).astype(np.uint8)
    thr, _ = cv2.threshold(d8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    fg = (d8 > max(thr, 70)).astype(np.uint8)
    ck = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, ck, iterations=2)
    # preenche buracos
    inv = (1 - fg).astype(np.uint8)
    ff = inv.copy()
    msk = np.zeros((h + 2, w + 2), np.uint8)
    for x, y in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if ff[y, x]:
            cv2.floodFill(ff, msk, (x, y), 0)
    fg = fg | ff
    # componentes: maior + os que tiverem >= 12% da área do maior
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg, 8)
    if n <= 1:
        return np.ones_like(fg)
    areas = st[1:, cv2.CC_STAT_AREA]
    big = areas.max()
    keep = [i + 1 for i, a in enumerate(areas) if a >= 0.12 * big]
    out = np.isin(lab, keep).astype(np.uint8)
    out = cv2.morphologyEx(out, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    return out


def make_sprite(path, metal, size):
    rgb = np.array(Image.open(path).convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    # normaliza escala de trabalho (lado maior 700 px)
    s = 700 / max(gray.shape)
    gray = cv2.resize(gray, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    mask = figure_mask(gray)
    ys, xs = np.where(mask > 0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    g, m = gray[y0:y1, x0:x1], mask[y0:y1, x0:x1]
    # cabe em size x size, deixando 2 px para contorno
    inner = size - 4
    sc = inner / max(g.shape)
    tw, th = max(1, round(g.shape[1] * sc)), max(1, round(g.shape[0] * sc))
    gs = cv2.resize(g, (tw, th), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    ms = cv2.resize(m.astype(np.float32), (tw, th), interpolation=cv2.INTER_AREA) > 0.5
    # contraste dentro da figura
    vals = gs[ms] if ms.any() else gs.ravel()
    lo, hi = np.percentile(vals, 3), np.percentile(vals, 97)
    gs = np.clip((gs - lo) / max(hi - lo, 1e-3), 0, 1) ** 0.9
    # quantização com dithering ordenado
    ramp = np.array([hex2rgb(c) for c in RAMPS.get(metal, RAMPS["LEAD"])], np.uint8)
    nlev = len(ramp)
    by = BAYER4[np.arange(th)[:, None] % 4, np.arange(tw)[None, :] % 4]
    idx = np.clip(np.floor(gs * (nlev - 1) + by * 0.85 + 0.075), 1, nlev - 1).astype(int)
    # canvas: centrado na horizontal, apoiado na base
    canvas = np.zeros((size, size, 4), np.uint8)
    ox, oy = (size - tw) // 2, size - 2 - th
    sub = canvas[oy:oy + th, ox:ox + tw]
    sub[ms, :3] = ramp[idx[ms]]
    sub[ms, 3] = 255
    # contorno de 1 px (cor mais escura da rampa)
    a = canvas[:, :, 3] > 0
    dil = cv2.dilate(a.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)) > 0
    edge = dil & ~a
    canvas[edge, :3] = ramp[0]
    canvas[edge, 3] = 255
    return Image.fromarray(canvas, "RGBA")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=96)
    ap.add_argument("--fonte", default="dominio_publico")
    args = ap.parse_args()
    data = {d["n"]: d for d in json.load(open(os.path.join(ROOT, "demonios.json"), encoding="utf-8"))}
    src = os.path.join(ROOT, args.fonte, "ilustracoes")
    out = os.path.join(ROOT, "sprites", args.fonte)
    os.makedirs(os.path.join(out, "x4"), exist_ok=True)
    files = sorted(f for f in os.listdir(src) if re.match(r"\d\d-", f))
    sprites, meta = [], []
    for f in files:
        n = int(f[:2]); d = data[n]
        metal = d["planets"][0].split("—")[1] if d.get("planets") else "LEAD"
        spr = make_sprite(os.path.join(src, f), metal, args.size)
        name = os.path.splitext(f)[0] + ".png"
        spr.save(os.path.join(out, name))
        spr.resize((args.size * 4, args.size * 4), Image.NEAREST).save(os.path.join(out, "x4", name))
        sprites.append(spr)
        meta.append(dict(n=n, nome=d["name"], hierarquia=d.get("rank_pt"), metal=metal, arquivo=name))
    cols = 8
    rows = (len(sprites) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * args.size, rows * args.size), (0, 0, 0, 0))
    for i, (spr, m) in enumerate(zip(sprites, meta)):
        x, y = (i % cols) * args.size, (i // cols) * args.size
        sheet.paste(spr, (x, y))
        m.update(x=x, y=y, w=args.size, h=args.size)
    sheet.save(os.path.join(out, "spritesheet.png"))
    json.dump(dict(tamanho=args.size, colunas=cols, sprites=meta), open(os.path.join(out, "spritesheet.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(len(sprites), "sprites em", out)


if __name__ == "__main__":
    main()
