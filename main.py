"""Рендер всех отсчётов временной сетки и сборка GIF.
Запуск:  python main.py            (полный рендер)
         python main.py --test 5   (один кадр №5 -> test.png)"""
import argparse
import json
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

from obj_io import load_obj
from render import render_scene

W, H, SS = 640, 400, 2


def to_image(img, frame):
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    im = im.resize((W, H), Image.LANCZOS)                 # сглаживание (суперсэмплинг)
    ImageDraw.Draw(im).text((8, 6), f"t = {frame['t']:.2f} s   frame {frame['i']}", fill=(255, 255, 255))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", type=int, default=None)
    ap.add_argument("--model", default="models/airboat.obj")
    ap.add_argument("--terrain", default="models/terrain.obj")
    ap.add_argument("--out", default="result.gif")
    a = ap.parse_args()

    boat, terrain = load_obj(a.model), load_obj(a.terrain)
    tl = json.load(open("timeline.json", encoding="utf-8"))
    frames = tl["frames"]

    if a.test is not None:
        t0 = time.time()
        im = to_image(render_scene(terrain, boat, frames[a.test], W, H, ss=SS), frames[a.test])
        im.save("test.png")
        print("кадр за", round(time.time() - t0, 1), "с")
        return

    os.makedirs("frames", exist_ok=True)
    ims = []
    t0 = time.time()
    for fr in frames:
        im = to_image(render_scene(terrain, boat, fr, W, H, ss=SS), fr)
        im.save(f"frames/frame_{fr['i']:03d}.png")
        ims.append(im)
        print(f"кадр {fr['i'] + 1}/{len(frames)}  ({time.time() - t0:.0f} c)", flush=True)
    ims[0].save(a.out, save_all=True, append_images=ims[1:], duration=int(1000 / tl["fps"]), loop=0, optimize=True)
    print("готово:", a.out)


if __name__ == "__main__":
    main()
