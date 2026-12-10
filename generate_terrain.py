"""Генерация ландшафта для лодки-аэроглиссера: озеро, берег, причал, домики, деревья, камни.
Результат: models/terrain.obj + models/terrain.mtl  (Y — вверх)."""
import math
import random

random.seed(7)

LAKE_RX, LAKE_RZ = 75.0, 48.0      # полуоси озера
WATER_Y = 0.05

verts, faces = [], []      # faces: (materials, [idx...])
MATS = {
    "grass1": (0.30, 0.55, 0.22), "grass2": (0.36, 0.60, 0.26), "sand": (0.80, 0.72, 0.50),
    "water": (0.14, 0.42, 0.62), "wood": (0.50, 0.33, 0.18), "wood_dark": (0.35, 0.22, 0.12),
    "roof": (0.65, 0.20, 0.15), "wall": (0.85, 0.80, 0.68), "trunk": (0.38, 0.25, 0.14),
    "leaves1": (0.12, 0.40, 0.15), "leaves2": (0.18, 0.48, 0.18), "rock": (0.50, 0.50, 0.52),
}


def v(x, y, z):
    verts.append((x, y, z))
    return len(verts)          # индексы в OBJ с 1


def quad(a, b, c, d, mat):
    faces.append((mat, [a, b, c, d]))


def tri(a, b, c, mat):
    faces.append((mat, [a, b, c]))


def box(cx, y0, cz, sx, sy, sz, mat):
    x0, x1, z0, z1, y1 = cx - sx / 2, cx + sx / 2, cz - sz / 2, cz + sz / 2, y0 + sy
    p = [v(x0, y0, z0), v(x1, y0, z0), v(x1, y0, z1), v(x0, y0, z1),
         v(x0, y1, z0), v(x1, y1, z0), v(x1, y1, z1), v(x0, y1, z1)]
    for f in [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        quad(*[p[i] for i in f], mat)


def cone(cx, y0, cz, r, h, n, mat):
    apex = v(cx, y0 + h, cz)
    ring = [v(cx + r * math.cos(2 * math.pi * i / n), y0, cz + r * math.sin(2 * math.pi * i / n))
            for i in range(n)]
    for i in range(n):
        tri(apex, ring[i], ring[(i + 1) % n], mat)
    faces.append((mat, ring))


def cylinder(cx, y0, cz, r, h, n, mat):
    lo = [v(cx + r * math.cos(2 * math.pi * i / n), y0, cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    hi = [v(cx + r * math.cos(2 * math.pi * i / n), y0 + h, cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        quad(lo[i], lo[j], hi[j], hi[i], mat)
    faces.append((mat, hi))


def roof(cx, y0, cz, sx, sz, h, mat):
    """Четырёхскатная крыша (пирамида на прямоугольнике)."""
    a = v(cx, y0 + h, cz)
    p = [v(cx - sx / 2, y0, cz - sz / 2), v(cx + sx / 2, y0, cz - sz / 2),
         v(cx + sx / 2, y0, cz + sz / 2), v(cx - sx / 2, y0, cz + sz / 2)]
    for i in range(4):
        tri(a, p[i], p[(i + 1) % 4], mat)


def lake_k(x, z):
    return (x / LAKE_RX) ** 2 + (z / LAKE_RZ) ** 2


# ---- земля: сетка квадратов 20x20 ----
SIZE, CELL = 160, 20
for gx in range(-SIZE, SIZE, CELL):
    for gz in range(-SIZE, SIZE, CELL):
        k = lake_k(gx + CELL / 2, gz + CELL / 2)
        mat = "sand" if k < 1.5 else random.choice(["grass1", "grass2"])
        quad(v(gx, 0, gz), v(gx + CELL, 0, gz), v(gx + CELL, 0, gz + CELL), v(gx, 0, gz + CELL), mat)

# ---- вода: кольца эллипса, чтобы не было гигантских треугольников ----
N, R = 72, 4
rings = [[v(0, WATER_Y, 0)]] + [
    [v(LAKE_RX * (r / R) * math.cos(2 * math.pi * i / N), WATER_Y,
       LAKE_RZ * (r / R) * math.sin(2 * math.pi * i / N)) for i in range(N)] for r in range(1, R + 1)]
for i in range(N):
    tri(rings[0][0], rings[1][i], rings[1][(i + 1) % N], "water")
for r in range(1, R):
    for i in range(N):
        j = (i + 1) % N
        quad(rings[r][i], rings[r][j], rings[r + 1][j], rings[r + 1][i], "water")

# ---- причал на западном берегу ----
box(-66, 0.9, 0, 26, 0.5, 6, "wood")
for px in range(-76, -53, 5):
    for pz in (-2.6, 2.6):
        box(px, 0, pz, 0.8, 1.4, 0.8, "wood_dark")
# ---- домики ----
for (hx, hz, s) in [(-92, 14, 1.0), (-100, -16, 1.2), (100, 80, 1.0), (-30, 100, 1.3)]:
    box(hx, 0, hz, 12 * s, 7 * s, 10 * s, "wall")
    roof(hx, 7 * s, hz, 14 * s, 12 * s, 5 * s, "roof")
# ---- деревья ----
placed = 0
while placed < 70:
    x, z = random.uniform(-150, 150), random.uniform(-150, 150)
    if lake_k(x, z) < 1.7 or (abs(x + 90) < 18 and abs(z) < 30):
        continue
    h = random.uniform(5, 9)
    cylinder(x, 0, z, 0.6, h * 0.35, 6, "trunk")
    cone(x, h * 0.3, z, h * 0.38, h, 8, random.choice(["leaves1", "leaves2"]))
    placed += 1
# ---- камни у берега ----
for i in range(14):
    a = random.uniform(0, 2 * math.pi)
    x, z = LAKE_RX * 1.08 * math.cos(a), LAKE_RZ * 1.08 * math.sin(a)
    if x < -50 and abs(z) < 8:
        continue
    box(x, 0, z, random.uniform(2, 4), random.uniform(1.5, 3), random.uniform(2, 4), "rock")

# ---- запись файлов ----
with open("models/terrain.mtl", "w") as f:
    for name, (r, g, b) in MATS.items():
        f.write(f"newmtl {name}\nKd {r} {g} {b}\n\n")
with open("models/terrain.obj", "w") as f:
    f.write("# Ландшафт: озеро, берег, причал, домики, деревья, камни\nmtllib terrain.mtl\n")
    for x, y, z in verts:
        f.write(f"v {x:.4f} {y:.4f} {z:.4f}\n")
    cur = None
    for mat, idx in faces:
        if mat != cur:
            f.write(f"usemtl {mat}\n")
            cur = mat
        f.write("f " + " ".join(map(str, idx)) + "\n")
print("terrain.obj:", len(verts), "вершин,", len(faces), "граней")
