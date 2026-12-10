"""Временная сетка: для каждого отсчёта t считаем
  - центр лодки (x,y,z) и ориентацию (yaw, pitch, roll),
  - положение подвижного источника света (солнце, движется по дуге),
  - положение наблюдателя и направление взгляда (yaw, pitch, roll камеры).
Результат: timeline.json (и timeline.csv для удобства)."""
import csv
import json
import math

N_FRAMES = 72
FPS = 12
BOAT_RX, BOAT_RZ = 42.0, 26.0     # траектория лодки — эллипс внутри озера
BOAT_Y = 2.2                      # центр модели над водой (дно модели на y = -2.4)


def look_angles(cam, target):
    """Углы (yaw, pitch) камеры, смотрящей из cam в target. Взгляд = (-cos p sin y, sin p, -cos p cos y)."""
    dx, dy, dz = (target[i] - cam[i] for i in range(3))
    n = math.sqrt(dx * dx + dy * dy + dz * dz)
    fx, fy, fz = dx / n, dy / n, dz / n
    return math.degrees(math.atan2(-fx, -fz)), math.degrees(math.asin(fy))


frames = []
for i in range(N_FRAMES):
    u = i / N_FRAMES                       # 0..1 — один полный круг
    t = i / FPS
    a = 2 * math.pi * u

    # --- лодка ---
    x, z = BOAT_RX * math.cos(a), BOAT_RZ * math.sin(a)
    vx, vz = -BOAT_RX * math.sin(a), BOAT_RZ * math.cos(a)     # скорость
    yaw = math.degrees(math.atan2(-vz, vx))                    # нос (+X модели) вдоль скорости
    curv = BOAT_RX * BOAT_RZ / (vx * vx + vz * vz) ** 1.5      # кривизна траектории
    roll = max(-12.0, min(12.0, -150 * curv))                 # наклон в повороте
    pitch = 3.0 * math.sin(3 * a)                              # лёгкая качка
    y = BOAT_Y + 0.25 * math.sin(4 * a)
    obj = {"pos": [round(x, 3), round(y, 3), round(z, 3)],
           "angles": [round(yaw, 3), round(pitch, 3), round(roll, 3)], "scale": 1.0}

    # --- свет: солнце идёт по дуге над озером ---
    b = math.radians(25 + 130 * u)
    light = {"pos": [round(95 * math.cos(b), 3), round(30 + 60 * math.sin(b), 3), round(-55 + 20 * math.cos(2 * b), 3)]}

    # --- наблюдатель: облетает озеро и смотрит на лодку ---
    c_ang = math.radians(-70 + 220 * u)
    cam = [x + 58 * math.sin(c_ang), 22 + 6 * math.sin(2 * a), z + 58 * math.cos(c_ang)]
    target = [x, 1.0, z]
    cyaw, cpitch = look_angles(cam, target)
    croll = 3.0 * math.sin(a)                                  # небольшой крен камеры
    camera = {"pos": [round(c, 3) for c in cam],
              "angles": [round(cyaw, 3), round(cpitch, 3), round(croll, 3)]}

    frames.append({"i": i, "t": round(t, 3), "object": obj, "light": light, "camera": camera})

with open("timeline.json", "w", encoding="utf-8") as f:
    json.dump({"fps": FPS, "frames": frames}, f, indent=1)

with open("timeline.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["i", "t", "obj_x", "obj_y", "obj_z", "obj_yaw", "obj_pitch", "obj_roll",
                "light_x", "light_y", "light_z", "cam_x", "cam_y", "cam_z", "cam_yaw", "cam_pitch", "cam_roll"])
    for fr in frames:
        w.writerow([fr["i"], fr["t"], *fr["object"]["pos"], *fr["object"]["angles"],
                    *fr["light"]["pos"], *fr["camera"]["pos"], *fr["camera"]["angles"]])
print("timeline:", len(frames), "отсчётов")
