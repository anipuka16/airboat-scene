"""Загрузка OBJ: вершины, треугольники (веер для многоугольников) и цвет грани по usemtl."""
import os
import numpy as np

# Запасная палитра (файл vp.mtl из airboat.obj в архиве отсутствует)
PALETTE = {
    "bluteal": (0.16, 0.47, 0.55), "dkteal": (0.08, 0.31, 0.36),
    "black": (0.12, 0.12, 0.13), "silver": (0.75, 0.76, 0.80),
    "dkdkgrey": (0.24, 0.24, 0.26), "dkgrey": (0.35, 0.35, 0.37),
    "bronze": (0.69, 0.55, 0.34), "red": (0.80, 0.16, 0.16),
}
DEFAULT_COLOR = (0.7, 0.7, 0.7)


def load_mtl(path):
    """Читает Kd из .mtl, если файл существует."""
    mats, cur = {}, None
    if not os.path.exists(path):
        return mats
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            if p[0] == "newmtl":
                cur = p[1]
            elif p[0] == "Kd" and cur:
                mats[cur] = tuple(float(v) for v in p[1:4])
    return mats


def load_obj(filename):
    """Возвращает (V[N,3], T[M,3] индексы, C[M,3] цвета граней)."""
    verts, tris, cols = [], [], []
    mats = dict(PALETTE)
    cur = DEFAULT_COLOR
    base = os.path.dirname(filename)
    with open(filename, encoding="utf-8", errors="ignore") as f:
        for line in f:
            p = line.split()
            if not p or p[0].startswith("#"):
                continue
            if p[0] == "mtllib":
                mats.update(load_mtl(os.path.join(base, os.path.basename(p[1]))))
            elif p[0] == "usemtl":
                cur = mats.get(p[1], DEFAULT_COLOR)
            elif p[0] == "v":
                verts.append([float(p[1]), float(p[2]), float(p[3])])
            elif p[0] == "f":
                idx = [int(s.split("/")[0]) for s in p[1:]]
                idx = [i - 1 if i > 0 else len(verts) + i for i in idx]
                for k in range(1, len(idx) - 1):      # триангуляция веером
                    tris.append([idx[0], idx[k], idx[k + 1]])
                    cols.append(cur)
    return (np.array(verts, float), np.array(tris, int), np.array(cols, float))
