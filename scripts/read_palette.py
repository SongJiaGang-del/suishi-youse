"""画中五色：读出每幅画里“物候”那一块用了哪几种颜色。

做法：
1. 区域：每个节气框出画里的物候主体（REGIONS，坐标为画面百分比；没写的沿用 pick_subject.py 的取色框）；
2. 剔底子：与整幅画中位色的 CIEDE2000 色差不足 GROUND_DE 的像素当作绢和纸，不算（雪景留白除外）；
3. 聚类：剩下的像素在 Lab 空间里做 k-means，先分 8 类；
4. 合并：两类的平均色差不到 MERGE_DE（CIEDE2000）就并成一类，直到两两都分得开；
   不到 MIN_SHARE% 的零碎颜色不要，最后按所占比例从大到小，最多留 5 种。
   画里本来就只有两三种颜色的（水墨、淡设色），就只列两三种，不凑数。

用法：python scripts/read_palette.py   （需要 Pillow、numpy、scikit-image）
输出每个节气的 paletteOf（画的是什么）与 palette（[{hex, share}]），贴进 src/data/paintings.ts。
"""
import json

import numpy as np
from PIL import Image
from skimage.color import deltaE_ciede2000, rgb2lab

from pick_subject import GROUND_DE, ROOT, SUBJECTS, W

K = 8
KEEP = 5
MERGE_DE = 8.0
MIN_SHARE = 3
SEED = 7

# 节气 → （画的是什么，框；None 表示沿用取色框）
REGIONS = {
    1: ("早春的山坡", None),
    2: ("汀洲与归雁", [[40, 62, 100, 98], [25, 15, 50, 35]]),
    3: ("蔷薇", None),
    4: ("柳下的花鸟", [[0, 0, 100, 98]]),
    5: ("雨后的山与柳", [[5, 48, 100, 95], [45, 5, 100, 50]]),
    6: ("牡丹的花与叶", None),
    7: ("芍药的花与叶", [[0, 44, 46, 60], [48, 58, 96, 90], [13, 25, 26, 29], [22, 33, 40, 40], [64, 43, 94, 51], [33, 67, 46, 73]]),
    8: ("石竹", None),
    9: ("枇杷", None),
    10: ("石榴花", None),
    11: ("锦葵", None),
    12: ("风雨中的树", None),
    13: ("秋柳", None),
    14: ("将熟的稻子", None),
    15: ("芦荡", None),
    16: ("丹桂", None),
    17: ("篱下的菊丛", [[40, 80, 84, 96]]),
    18: ("经霜的红树", None),
    19: ("冬日的山与松", None),
    20: ("雪地", None),
    21: ("雪竹与白鹭", None),
    22: ("墨梅", None),
    23: ("梅枝", None),
    24: ("寒鸦", None),
}


def kmeans(x, k, rng, iters=40):
    # k-means++ 选初值
    c = [x[rng.integers(len(x))]]
    for _ in range(1, k):
        d = np.min([((x - ci) ** 2).sum(1) for ci in c], axis=0)
        c.append(x[rng.choice(len(x), p=d / d.sum())])
    c = np.array(c)
    for _ in range(iters):
        lab = np.argmin(((x[:, None, :] - c[None]) ** 2).sum(2), axis=1)
        nc = np.array([x[lab == i].mean(0) if (lab == i).any() else c[i] for i in range(k)])
        if np.allclose(nc, c):
            break
        c = nc
    return lab


def read(term):
    acc, _, allow_ground, subjects = SUBJECTS[term]
    label, boxes = REGIONS[term]
    if boxes is None:
        boxes = [b for _, bs in subjects for b in bs]
    im = Image.open(ROOT / "public" / "album" / f"{acc}_web.jpg").convert("RGB")
    H = round(im.height * W / im.width)
    im = im.resize((W, H), Image.LANCZOS)
    rgb = np.asarray(im, dtype=float) / 255
    lab = rgb2lab(rgb)

    ground = np.median(lab.reshape(-1, 3), axis=0)
    de_ground = deltaE_ciede2000(lab, np.broadcast_to(ground, lab.shape))
    keep = np.ones((H, W), bool) if allow_ground else de_ground >= GROUND_DE
    inside = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in boxes:
        inside[round(H * y0 / 100) : round(H * y1 / 100), round(W * x0 / 100) : round(W * x1 / 100)] = True
    m = keep & inside
    px_lab, px_rgb = lab[m], rgb[m]
    if len(px_lab) < 200:
        raise SystemExit(f"{term}: 区域里只有 {len(px_lab)} 个主体像素")

    groups = kmeans(px_lab, K, np.random.default_rng(SEED))
    # 每类：[像素数, Lab 之和, RGB 之和]
    cl = [[int((groups == i).sum()), px_lab[groups == i].sum(0), px_rgb[groups == i].sum(0)] for i in range(K)]
    cl = [c for c in cl if c[0]]
    while len(cl) > 1:
        means = [c[1] / c[0] for c in cl]
        best = None
        for i in range(len(cl)):
            for j in range(i + 1, len(cl)):
                d = float(deltaE_ciede2000(means[i][None, None], means[j][None, None])[0, 0])
                if best is None or d < best[0]:
                    best = (d, i, j)
        if best[0] >= MERGE_DE:
            break
        _, i, j = best
        cl[i] = [cl[i][0] + cl[j][0], cl[i][1] + cl[j][1], cl[i][2] + cl[j][2]]
        del cl[j]
    total = sum(c[0] for c in cl)
    out = []
    for n, _, rgb_sum in sorted(cl, key=lambda c: -c[0]):
        share = n / total * 100
        if share < MIN_SHARE:
            continue
        c = rgb_sum / n
        out.append({"hex": "#" + "".join(f"{round(v * 255):02X}" for v in c), "share": round(share)})
    out = out[:KEEP]
    # 丢掉零碎颜色之后，比例重新归一到 100
    t = sum(s["share"] for s in out)
    for s in out:
        s["share"] = round(s["share"] * 100 / t)
    return {"term": term, "paletteOf": label, "pixels": int(m.sum()), "palette": out}


if __name__ == "__main__":
    print(json.dumps([read(t) for t in sorted(SUBJECTS)], ensure_ascii=False, indent=1))
