"""Собственный софтверный рендер: матрицы поворота, камера, перспектива,
отсечение по ближней плоскости, растеризация с z-буфером (полуплоскости + уравнение плоскости),
модель освещения Ламберта от точечного источника и плоские тени на землю.
Из библиотек используется только numpy (и PIL для сохранения картинки)."""
import math
import numpy as np

NEAR = 0.5


# ---------- повороты ----------
def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def model_matrix(yaw, pitch, roll):
    """Объект: yaw — вокруг вертикали Y, pitch — вокруг поперечной оси Z, roll — вокруг продольной X
    (нос модели смотрит вдоль +X). Углы в градусах."""
    y, p, r = map(math.radians, (yaw, pitch, roll))
    return rot_y(y) @ rot_z(p) @ rot_x(r)


def camera_basis(yaw, pitch, roll):
    """Камера: взгляд по умолчанию вдоль -Z. Возвращает (right, up, forward) в мировых координатах."""
    y, p, r = map(math.radians, (yaw, pitch, roll))
    R = rot_y(y) @ rot_x(p) @ rot_z(r)
    return R[:, 0], R[:, 1], -R[:, 2]


# ---------- освещение ----------
def shade(P, base, cam_pos, light_pos, ambient=0.32):
    """P[M,3,3] — треугольники в мире. Ламберт: I = ambient + (1-ambient)*max(0, n·l).
    Нормаль разворачивается к наблюдателю, поэтому порядок обхода вершин не важен."""
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    c = P.mean(axis=1)
    flip = np.sum(n * (cam_pos - c), axis=1) < 0
    n[flip] *= -1
    l = light_pos - c
    l /= np.maximum(np.linalg.norm(l, axis=1, keepdims=True), 1e-12)
    diff = np.clip(np.sum(n * l, axis=1), 0, 1)
    return np.clip(base * (ambient + (1 - ambient) * diff)[:, None], 0, 1)


def planar_shadow(P, light_pos, plane_y):
    """Проекция треугольников из точечного источника на плоскость y = plane_y."""
    L = light_pos
    t = (L[1] - plane_y) / np.maximum(L[1] - P[..., 1], 1e-6)
    return L + (P - L) * t[..., None]


# ---------- камера + отсечение ----------
def to_camera(P, cam_pos, basis):
    right, up, fwd = basis
    d = P - cam_pos
    return np.stack([d @ right, d @ up, d @ fwd], axis=-1)


def clip_near(Pc, colors):
    """Отсечение треугольников плоскостью z = NEAR (Сазерленд-Ходжман)."""
    inside = Pc[..., 2] >= NEAR
    cnt = inside.sum(axis=1)
    keep_t, keep_c = [Pc[cnt == 3]], [colors[cnt == 3]]
    extra_t, extra_c = [], []
    for k in np.nonzero((cnt > 0) & (cnt < 3))[0]:
        poly = []
        tri = Pc[k]
        for i in range(3):
            a, b = tri[i], tri[(i + 1) % 3]
            ina, inb = a[2] >= NEAR, b[2] >= NEAR
            if ina:
                poly.append(a)
            if ina != inb:
                t = (NEAR - a[2]) / (b[2] - a[2])
                poly.append(a + t * (b - a))
        for i in range(1, len(poly) - 1):
            extra_t.append([poly[0], poly[i], poly[i + 1]])
            extra_c.append(colors[k])
    if extra_t:
        keep_t.append(np.array(extra_t))
        keep_c.append(np.array(extra_c))
    return np.concatenate(keep_t), np.concatenate(keep_c)


def project(Pc, f, W, H):
    """Перспектива: (x,y,w), где w = 1/z. 1/z линейна в экранных координатах,
    поэтому z-буфер хранит w (больше w — ближе)."""
    z = Pc[..., 2]
    sx = W / 2 + f * Pc[..., 0] / z
    sy = H / 2 - f * Pc[..., 1] / z
    return np.stack([sx, sy, 1.0 / z], axis=-1)


# ---------- растеризация одного треугольника ----------
def tri_pixels(S, W, H):
    (x1, y1, w1), (x2, y2, w2), (x3, y3, w3) = S
    minx = max(0, int(math.floor(min(x1, x2, x3))))
    maxx = min(W - 1, int(math.ceil(max(x1, x2, x3))))
    miny = max(0, int(math.floor(min(y1, y2, y3))))
    maxy = min(H - 1, int(math.ceil(max(y1, y2, y3))))
    if minx > maxx or miny > maxy:
        return None
    # коэффициенты плоскости Ax+By+Cw+D=0 через три точки (x,y,w) — аналог getZ
    ux, uy, uw = x2 - x1, y2 - y1, w2 - w1
    vx, vy, vw = x3 - x1, y3 - y1, w3 - w1
    A = uy * vw - uw * vy
    B = uw * vx - ux * vw
    C = ux * vy - uy * vx
    if abs(C) < 1e-9:
        return None
    D = -(A * x1 + B * y1 + C * w1)
    X = (np.arange(minx, maxx + 1) + 0.5)[None, :]
    Y = (np.arange(miny, maxy + 1) + 0.5)[:, None]
    # нормали рёбер N=(-dy,dx); точка внутри, если все знаки совпадают (is_Inner)
    d1 = -(y2 - y1) * (X - x1) + (x2 - x1) * (Y - y1)
    d2 = -(y3 - y2) * (X - x2) + (x3 - x2) * (Y - y2)
    d3 = -(y1 - y3) * (X - x3) + (x1 - x3) * (Y - y3)
    inside = ((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))
    r, c = np.nonzero(inside)
    if r.size == 0:
        return None
    Wv = -(A * (c + minx + 0.5) + B * (r + miny + 0.5) + D) / C
    return r + miny, c + minx, Wv


def screen_cull(S, W, H):
    mn = S[..., :2].min(axis=1)
    mx = S[..., :2].max(axis=1)
    ok = (mx[:, 0] >= 0) & (mn[:, 0] <= W) & (mx[:, 1] >= 0) & (mn[:, 1] <= H)
    return ok


def draw_triangles(S, colors, img, zbuf):
    H, W = zbuf.shape
    ok = screen_cull(S, W, H)
    for tri, col in zip(S[ok], colors[ok]):
        res = tri_pixels(tri, W, H)
        if res is None:
            continue
        r, c, w = res
        m = w > zbuf[r, c]
        r, c, w = r[m], c[m], w[m]
        zbuf[r, c] = w
        img[r, c] = col


def mark_shadow(S, zbuf, mask):
    """Тень: пиксель затемняется, если плоскость тени не закрыта более близкой геометрией."""
    H, W = zbuf.shape
    ok = screen_cull(S, W, H)
    for tri in S[ok]:
        res = tri_pixels(tri, W, H)
        if res is None:
            continue
        r, c, w = res
        zb = zbuf[r, c]
        m = (zb > 0) & (w >= zb * (1 - 2e-3))
        mask[r[m], c[m]] = True


# ---------- сцена ----------
def sky(W, H):
    t = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array([0.35, 0.60, 0.90]), np.array([0.80, 0.90, 0.97])
    return np.broadcast_to(top * (1 - t) + bot * t, (H, W, 3)).copy()


def render_scene(terrain, boat, frame, W=640, H=400, fov_deg=60, ss=2):
    """terrain/boat: (V, T, C). frame: запись из timeline.json. Возвращает float-изображение H x W x 3."""
    W, H = W * ss, H * ss
    f = (W / 2) / math.tan(math.radians(fov_deg) / 2)

    cam = np.array(frame["camera"]["pos"], float)
    basis = camera_basis(*frame["camera"]["angles"])
    light = np.array(frame["light"]["pos"], float)

    # положение объекта в мире
    Vb, Tb, Cb = boat
    Rm = model_matrix(*frame["object"]["angles"])
    Vw = (Vb @ Rm.T) * frame["object"].get("scale", 1.0) + np.array(frame["object"]["pos"], float)
    Pboat = Vw[Tb]
    Vt, Tt, Ct = terrain
    Pter = Vt[Tt]

    P = np.concatenate([Pter, Pboat])
    base = np.concatenate([Ct, Cb])
    col = shade(P, base, cam, light)

    img = sky(W, H)
    zbuf = np.zeros((H, W))
    Pc, colc = clip_near(to_camera(P, cam, basis), col)
    draw_triangles(project(Pc, f, W, H), colc, img, zbuf)

    # тень лодки на воде
    sh = planar_shadow(Pboat, light, 0.12)
    shc, _ = clip_near(to_camera(sh, cam, basis), np.zeros((len(sh), 3)))
    mask = np.zeros((H, W), bool)
    mark_shadow(project(shc, f, W, H), zbuf, mask)
    img[mask] *= 0.55

    # источник света — жёлтый кружок
    lc = to_camera(light[None], cam, basis)[0]
    if lc[2] > NEAR:
        s = project(lc[None], f, W, H)[0]
        rad = max(4 * ss, 900 * ss / lc[2])
        yy, xx = np.ogrid[:H, :W]
        x0, y0 = int(s[0]), int(s[1])
        if -rad < x0 < W + rad and -rad < y0 < H + rad:
            disk = (xx - s[0]) ** 2 + (yy - s[1]) ** 2 <= rad ** 2
            img[disk] = (1.0, 0.85, 0.1)
    return img
