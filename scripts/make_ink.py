"""提出节气页首屏用的“墨影”public/ink/*.webp。

两种：{slug}.webp 是主画，取自该节气配的古画（public/album/）；
{slug}-p1..3.webp 是三候的景物，取自该节气的三候小图（public/illust/），挂在首屏对应的那一栏下面。
古画里本来就画了的那一候（白露的雁、寒露的菊），宽屏上用古画里的，手机和窄屏上用小图里的。-far 是陪衬的远景。

墨影是一张只有透明度的图：画里墨越浓的地方越不透明，绢和纸的底子完全透明。
页面拿它当 CSS mask，用当前节气的文字色去填，所以同一张图在浅底上是浓墨，在深底上是亮纸色。

做法：
  1. 裁掉题跋一侧，放大两倍（先放大再提墨，笔画边缘才不发虚）；
  2. 估出底子的明暗。纸本拟合一张二次曲面，淡墨烘染留得住；旧绢有一道道污痕，改用邻近的中位数；
  3. 比底子暗的是墨，按 (lo, hi) 拉成 0–1；
  4. 深底上直接反相会把人画成底片（白眼珠、黑脸），花也会比叶子暗，所以深底的两幅另外处理：
     人物按轮廓铺一层亮色，衣纹眉眼留成底色；梅花、月亮、菊花取得比枝叶更亮；
  5. 题款、印章按框擦掉，中缝折痕补上，零星墨点滤掉；四边羽化，画才能融进色块而不露出纸边。

每幅的参数在 ink_jobs.py。用法：npm run ink   （需要 Pillow、numpy、opencv-python）
加 --preview 目录：另存叠在节气色上的预览图。
裁切后的宽高比、画中景物的位置要和 src/data/ink.ts 对上。
"""
import argparse
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from ink_jobs import JOBS

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "public" / "album"
OUT = ROOT / "public" / "ink"
SCALE = 2
WIDTH = 1400  # 成图最宽这么多，首屏上最多铺到 1100 像素左右
SMALL = 560  # 三候景物最宽这么多，首屏上约 100–280 像素

def term_colors():
    """各节气的底色和文字色（与 src/utils/color.ts 的 onColor 同一个取法），预览和判断深浅底用。"""
    rows = (ROOT / "src" / "data" / "terms.ts").read_text(encoding="utf-8")
    slugs = "lichun yushui jingzhe chunfen qingming guyu lixia xiaoman mangzhong xiazhi xiaoshu dashu liqiu chushu bailu qiufen hanlu shuangjiang lidong xiaoxue daxue dongzhi xiaohan dahan".split()

    def lum(h):
        c = [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    ink, paper = "#1A1917", "#FBF8F1"
    out = {}
    for slug, bg in zip(slugs, re.findall(r"'(#[0-9A-F]{6})'", rows)):
        light_ink = (lum(paper) + 0.05) / (lum(bg) + 0.05) >= (lum(bg) + 0.05) / (lum(ink) + 0.05)
        out[slug] = (bg, paper if light_ink else ink)
    return out


COLORS = term_colors()


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def ground(gray):
    """纸本的底子：二次曲面，反复剔掉偏离大的像素（墨、花、印）再拟合。"""
    h, w = gray.shape
    small = cv2.resize(gray, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    sh, sw = small.shape
    y, x = np.mgrid[0:sh, 0:sw]
    x, y = x / sw - 0.5, y / sh - 0.5
    A = np.stack([np.ones_like(x), x, y, x * y, x * x, y * y], -1).reshape(-1, 6)
    b = small.reshape(-1)
    keep = b > np.percentile(b, 40)
    for _ in range(8):
        coef, *_ = np.linalg.lstsq(A[keep], b[keep], rcond=None)
        r = b - A @ coef
        s = np.median(np.abs(r[keep])) * 1.48 + 1
        keep = np.abs(r) < 1.8 * s
    Y, X = np.mgrid[0:h, 0:w]
    X, Y = X / w - 0.5, Y / h - 0.5
    B = np.stack([np.ones_like(X), X, Y, X * Y, X * X, Y * Y], -1)
    return B @ coef


def silk_ground(gray, size):
    """旧绢的底子：先用曲面认出大块的墨并填平，再取邻近的中位数，横向的污痕也就算进底子里了。"""
    base = ground(gray)
    flat = np.where(base - gray > 22, base, gray)
    small = cv2.resize(flat, None, fx=1 / SCALE, fy=1 / SCALE, interpolation=cv2.INTER_AREA)
    # 污痕是横向的：取样窗横长竖短
    squeezed = cv2.resize(small, (small.shape[1] // 3, small.shape[0]), interpolation=cv2.INTER_AREA)
    med = cv2.medianBlur(np.uint8(np.clip(squeezed, 0, 255)), max(3, size // 3 | 1)).astype(np.float32)
    return cv2.GaussianBlur(cv2.resize(med, (gray.shape[1], gray.shape[0])), (0, 0), 4 * SCALE)


def unfold(rgb, l, r):
    """中缝折痕：那几列的墨磨淡了，笔画还在。按两侧的平均墨量逐列补回去，不改笔画的走向。"""
    px = rgb.astype(np.float32)
    paper = np.percentile(px[:, l - 12 : r + 12], 85, axis=(0, 1))
    ink = paper - px
    rows = ink[:, l - 8 : r + 8].mean((1, 2)) > 12  # 只用有墨的行估
    col = ink[rows].mean((0, 2))
    want = np.interp(np.arange(l, r), [l - 3, r + 2], [col[l - 6 : l].mean(), col[r : r + 6].mean()])
    gain = np.clip(want / np.maximum(col[l:r], 1), 0.7, 2.6)
    band = ink[:, l:r] * gain[None, :, None]
    ink[:, l:r] = band
    soft = cv2.GaussianBlur(ink, (3, 3), 0.8)
    ink[:, l - 1 : r + 1] = soft[:, l - 1 : r + 1]
    return np.uint8(np.clip(paper - ink, 0, 255))


def within(polys, size, origin, soft):
    """多边形里是 1，外面是 0，边上化开 soft 像素（原图像素）。"""
    m = np.zeros(size, np.uint8)
    for p in polys:
        cv2.fillPoly(m, np.int32([[((x - origin[0]) * SCALE, (y - origin[1]) * SCALE) for x, y in p]]), 1)
    return cv2.GaussianBlur(np.float32(m), (0, 0), soft * SCALE / 2)


def ink_of(name, job):
    im = Image.open(ROOT / "public" / job["src"] if "src" in job else SRC / f"{job['acc']}_web.jpg").convert("RGB")
    patches = [np.asarray(im.crop((x - 8, y - 8, x + 8, y + 8))).reshape(-1, 3) for x, y in job.get("paper", ())]
    x0, y0, x1, y1 = job["crop"]
    im = im.crop((x0, y0, x1, y1))
    w, h = im.size
    if "fold" in job:
        im = Image.fromarray(unfold(np.asarray(im), *job["fold"]))
    rgb = np.asarray(im.resize((w * SCALE, h * SCALE), Image.LANCZOS))
    if job.get("denoise"):
        rgb = cv2.bilateralFilter(rgb, job["denoise"], 26, 5)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    H, W = gray.shape
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    X, Y = X / SCALE + x0, Y / SCALE + y0

    if patches:
        paper = np.median(np.concatenate(patches), 0)
        base = np.full_like(gray, float(paper @ (0.299, 0.587, 0.114)))
    else:
        base = silk_ground(gray, job["local"]) if "local" in job else ground(gray)
    lo, hi = job.get("ink", (300, 400))
    ink = np.clip((base - gray - lo) / (hi - lo), 0, 1) ** job.get("gamma", 1)

    lines = ink.copy()  # 人物的眉眼很小，要在滤墨点之前留一份

    # 零星墨点：太小的连通块不要
    n, lab, stats, _ = cv2.connectedComponentsWithStats(np.uint8(ink > 0.06), connectivity=8)
    ink *= (stats[:, cv2.CC_STAT_AREA] >= job.get("speck", 60))[lab] & (lab > 0)
    a = ink * job.get("top", 1)

    if "wash" in job:
        white, black = job["wash"]
        a = np.clip((white - gray) / (white - black), 0, 1) ** job.get("gamma", 1) * job.get("top", 1)
    if "shape" in job:
        lo, hi, floor = job["shape"]
        lab = cv2.cvtColor(np.float32(rgb) / 255, cv2.COLOR_RGB2LAB)
        if patches:
            zero = cv2.cvtColor(np.float32(paper / 255).reshape(1, 1, 3), cv2.COLOR_RGB2LAB)
        else:
            zero = np.stack([silk_ground(lab[..., k] + 128, job["local"]) - 128 if "local" in job else ground(lab[..., k]) for k in range(3)], -1)
        m = smooth((np.sqrt(((lab - zero) ** 2).sum(-1)) - lo) / (hi - lo))
        n, tag, stats, _ = cv2.connectedComponentsWithStats(np.uint8(m > 0.1), connectivity=8)
        m = m * ((stats[:, cv2.CC_STAT_AREA] >= job.get("speck", 60))[tag] & (tag > 0))
        if "solid" in job:
            m = within(job["solid"], (H, W), (x0, y0), 0.8)
        L = lab[..., 0]
        dim, lit = np.percentile(L[m > 0.5], (3, 97))
        tone = np.clip((L - dim) / (lit - dim), 0, 1)
        tone = tone if COLORS[name.split("-")[0]][1] == "#FBF8F1" else 1 - tone
        form = m * (floor + (1 - floor) * tone ** job.get("gamma", 1)) * job.get("top", 1)
        if "shape_in" in job:
            inside = within(job["shape_in"], (H, W), (x0, y0), 0.8)
            a = a * (1 - inside) + form * inside
        else:
            a = np.maximum(a, form)
    if "arc" in job:
        cx, cy, r, w = job["arc"]
        t = (r - np.hypot(X - cx, Y - cy)) / w  # 0 在外缘，1 在内缘
        # 虹的七色化成三道浓淡：外缘的红、里侧的紫浓，中间的黄绿淡
        band = smooth(t / 0.18) * smooth((1 - t) / 0.3) * (0.1 + 0.3 * np.cos(np.clip(t, 0, 1) * 2 * np.pi) ** 2)
        a = np.maximum(a * smooth((t - 1) / 0.2), band)

    if "cut" in job:
        # 底子和禽兽的颜色分得很开，给一个框就能抠准；抠完补洞，只留最大的一块
        m = np.zeros((H, W), np.uint8)
        cv2.setRNGSeed(job.get("seed", 0))  # 抠图的初始分类是随机的，定住才能每次一样
        cv2.grabCut(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), m, (6, 6, W - 12, H - 12), np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_RECT)
        m = np.uint8((m == 1) | (m == 3))
        # 被翅膀和脖子围住的一片底子会漏进来：又平又和底子一样亮的，去掉
        dev = np.sqrt(np.maximum(cv2.blur(gray * gray, (9, 9)) - cv2.blur(gray, (9, 9)) ** 2, 0))
        flat = cv2.morphologyEx(np.uint8((np.abs(gray - base) < 16) & (dev < 5)), cv2.MORPH_OPEN, np.ones((11, 11), np.uint8))
        m &= 1 - cv2.dilate(flat, np.ones((7, 7), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, lab, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
        m = np.uint8(lab == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        inside = cv2.GaussianBlur(np.float32(m), (0, 0), 1.0)
        if "solid" in job:
            inside = np.maximum(inside, within(job["solid"], (H, W), (x0, y0), 0.8))
        tone = np.clip((gray - 25) / 190, 0, 1)
        a = a * (1 - inside) * job["cut_out"] + inside * (job["cut"] + (1 - job["cut"]) * tone) * 0.92
    if "bright" in job:
        lo, hi = job["bright"]
        small = cv2.resize(gray, None, fx=1 / 4, fy=1 / 4, interpolation=cv2.INTER_AREA)
        near = cv2.resize(cv2.medianBlur(np.uint8(small), 41).astype(np.float32), (W, H))
        b = np.clip((gray - near - lo) / (hi - lo), 0, 1)
        n, lab, stats, _ = cv2.connectedComponentsWithStats(np.uint8(b > 0.08), connectivity=8)
        b *= (stats[:, cv2.CC_STAT_AREA] >= job.get("speck", 60))[lab] & (lab > 0)
        a = np.maximum(a, b ** 0.85 * 0.95)

    if "blossom" in job:
        lo, hi = job["blossom"]
        near = np.uint8(ink > 0.35)
        n, lab, stats, _ = cv2.connectedComponentsWithStats(near, connectivity=8)
        near = np.uint8((stats[:, cv2.CC_STAT_AREA] >= 60)[lab] & (lab > 0))
        reach = cv2.distanceTransform(1 - near, cv2.DIST_L2, 5) / SCALE
        # 花瓣有五六个像素大，绢的经纬只有一两个：抹平经纬再取亮处，花才成瓣，不成网点
        petal = cv2.GaussianBlur(gray, (0, 0), 1.0)
        b = smooth((petal - base - lo) / (hi - lo)) * smooth((job["reach"] - reach) / 6 + 0.5)
        for sx0, sy0, sx1, sy1 in job.get("stain", ()):
            d = np.maximum(np.maximum(sx0 - X, X - sx1), np.maximum(sy0 - Y, Y - sy1))
            b = b * smooth(d / 6)
        a = np.maximum(a, b * job["blossom_top"])
    if "moon" in job:
        mx, my, r, t = job["moon"]
        disc = smooth((r - np.hypot(X - mx, Y - my)) / 1.5 + 0.5)
        # 月面留一点绢上的横纹
        a = np.maximum(a, disc * np.clip(t + (gray - base) / 90, 0, 1))
    if "red" in job:
        c = rgb.astype(np.float32)
        a = np.maximum(a, smooth((c[..., 0] - c[..., 1] - 30) / 45) * job["red"])
    if "figure" in job:
        poly = np.int32([[((x - x0) * SCALE, (y - y0) * SCALE) for x, y in job["figure"]]])
        inside = cv2.GaussianBlur(np.float32(cv2.fillPoly(np.zeros((H, W), np.uint8), poly, 1)), (0, 0), 1.2)
        a = a * (1 - inside) + inside * job["figure_top"] * (1 - np.clip(lines * 1.9, 0, 1))

    if "crease" in job:
        # 册页中缝：那几列不要，拿两边的接上
        l, r = ((v - x0) * SCALE for v in job["crease"])
        left, right = a[:, l - 3 : l].mean(1), a[:, r : r + 3].mean(1)
        t = np.linspace(0, 1, r - l)[None]
        a[:, l:r] = left[:, None] * (1 - t) + right[:, None] * t
    if "keep" in job:
        rest = job.get("keep_rest", 0)
        a = a * (rest + (1 - rest) * within(job["keep"], (H, W), (x0, y0), job.get("keep_f", 1.5)))
    if "under" in job:
        limit, soft = job["under"]
        a = a * smooth((limit - cv2.GaussianBlur(gray, (0, 0), 1.6 * SCALE)) / soft + 0.5)
    for ex0, ey0, ex1, ey1, f in job.get("erase", ()):
        d = np.maximum(np.maximum(ex0 - X, X - ex1), np.maximum(ey0 - Y, Y - ey1))
        a = a * smooth(d / f)
    l, t, r, b = job.get("feather", (2, 2, 2, 2))
    for dist, f in ((X - x0, l), (Y - y0, t), (x1 - X, r), (y1 - Y, b)):
        if f:
            a = a * smooth(dist / f)
    if "oval" in job:
        r = np.hypot((X - (x0 + x1) / 2) / ((x1 - x0) / 2), (Y - (y0 + y1) / 2) / ((y1 - y0) / 2))
        a = a * smooth((1 - r) / job["oval"])
    return a[:, ::-1] if job.get("flip") else a


def make(name, preview):
    job = JOBS[name]
    a = ink_of(name, job)
    a = np.where(a < 0.025, 0, a)  # 看不见的底噪清零，文件小一半
    alpha = Image.fromarray(np.uint8(np.round(a * 255)))
    wide = SMALL if "src" in job else WIDTH
    k = wide / alpha.width
    alpha = alpha.resize((wide, round(alpha.height * k)), Image.LANCZOS) if k < 1 else alpha
    im = Image.new("RGBA", alpha.size, (0, 0, 0, 0))
    im.putalpha(alpha)
    dst = OUT / f"{name}.webp"
    im.save(dst, "WEBP", quality=60, alpha_quality=85 if "src" in job else 72 if "wash" in job else 60, method=6)
    if preview:
        bg, fg = COLORS[name.split("-")[0]]
        p = Image.new("RGB", alpha.size, bg)
        p.paste(Image.new("RGB", alpha.size, fg), mask=Image.open(dst).getchannel("A"))
        p.save(Path(preview) / f"ink-{name}.png")
    return f"{name:16} {im.size[0]}x{im.size[1]}  {dst.stat().st_size // 1024} KB"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="另存叠在节气色上的预览图")
    ap.add_argument("names", nargs="*", help="只做这几幅；写节气名就是这个节气的全部")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    names = [n for n in JOBS if not args.names or n in args.names or n.split("-")[0] in args.names]
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(make, names, [args.preview] * len(names)):
            print(line)


if __name__ == "__main__":
    main()
