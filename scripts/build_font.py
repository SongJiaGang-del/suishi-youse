"""
岁时宋（Suishi Song）：本站自用的字体，只含站内用到的字。

    python scripts/build_font.py            生成 src/assets/fonts/suishi-song-*.woff2 和 fonts.css（按页面分包）
    python scripts/build_font.py --ttf DIR  另存一份 .ttf（预览用）

设计：以思源宋体（Noto Serif SC，OFL）为骨架，用脚本统一改造每一笔，取“铅字压印”的墨感：

  1. 骨架取得比目标字重细一档（正文用 300，粗体用 800）；
  2. 积墨：先把轮廓向外扩一圈再收回同样的量（形态学闭运算），笔画相交、转折的内角
     被填成小圆弧，像墨在交接处积起来；
  3. 晕开：再整体向外扩一小圈，所有外凸的角——宋体的三角饰脚、起笔收笔、点的尖——
     都变成同一半径的圆角，笔画略粗，横竖对比被拉近一点；
  4. 汉字字面横向收窄到 96%（字宽不变），字距略松，适合长段的诗和说明；
  5. 西文、数字取同一骨架、同样处理，所以全站只有这一个字族、两个字重。

只要站内文字改了，就重跑本脚本：它会重新扫描 src 下的文字，生成新的子集。
"""

from __future__ import annotations

import argparse
import io
import json
import math
import re
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import sys
from pathlib import Path

import numpy as np
import pathops
from fontTools import subset
from fontTools.pens.basePen import BasePen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.qu2cuPen import Qu2CuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
NM = ROOT / "node_modules" / "@fontsource" / "noto-serif-sc"
OUT_DIR = ROOT / "src" / "assets" / "fonts"
CHARS_JSON = ROOT / "scripts" / "font-chars.json"
FAMILY = "Suishi Song"

# 字重：(CSS 字重, 骨架字重, 晕开半径, 积墨半径, 文件名)
STYLES = [
    (400, 300, 7, 14, "suishi-song-400"),
    (900, 800, 10, 22, "suishi-song-900"),
]
CONIC_TOL = 1.0  # 圆弧转二次曲线的容差（字体单位）
CURVE_ERR = 2.0  # 输出时把一串短曲线重新拟合的容差：越大点越少、文件越小，2 单位在 1000 的字身里看不出
HAN_SQUEEZE = 0.96  # 汉字字面横向收窄

# ───────────────────────────── 站内用字 ─────────────────────────────


def site_chars() -> set[int]:
    files = list((ROOT / "src").rglob("*.ts")) + list((ROOT / "src").rglob("*.vue")) + [ROOT / "index.html"]
    text = ""
    for f in files:
        s = f.read_text(encoding="utf8")
        s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
        s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
        s = re.sub(r"(?m)^\s*//.*$", "", s)
        text += s
    cps = {ord(c) for c in text if ord(c) > 0x7F}
    cps |= set(range(0x20, 0x7F))  # 整段 ASCII：日期、数字、网址
    cps |= {0xA0, 0x2014, 0x2026, 0x3000, 0x3001, 0x3002, 0xFF0C, 0xFF1A, 0xFF1B, 0xFF01, 0xFF1F}
    cps -= {0xFEFF, 0x2060, 0x200B}
    return cps


# ───────────────────────────── 源字形 ─────────────────────────────


def slices_for(weight: int) -> list[tuple[Path, list[tuple[int, int]]]]:
    css = (NM / f"{weight}.css").read_text(encoding="utf8")
    out = []
    for block in re.findall(r"@font-face\s*\{[^}]*\}", css):
        url = re.search(r"url\(['\"]?\./files/([^)'\"]+\.woff2)", block)
        rng = re.search(r"unicode-range:\s*([^;}]+)", block)
        if not (url and rng and "normal" in url.group(1)):
            continue
        ranges = []
        for part in rng.group(1).split(","):
            part = part.strip().upper().removeprefix("U+")
            a, _, b = part.partition("-")
            ranges.append((int(a, 16), int(b or a, 16)))
        out.append((NM / "files" / url.group(1), ranges))
    return out


class Source:
    """按需打开思源宋体的切片，取某个字的字形和竖排替换字形"""

    def __init__(self, weight: int):
        self.slices = slices_for(weight)
        self.fonts: dict[Path, TTFont] = {}
        self.vert: dict[Path, dict[str, str]] = {}

    def _font(self, path: Path) -> TTFont:
        if path not in self.fonts:
            f = TTFont(path)
            self.fonts[path] = f
            m: dict[str, str] = {}
            if "GSUB" in f:
                gsub = f["GSUB"].table
                idx = {i for fr in gsub.FeatureList.FeatureRecord if fr.FeatureTag in ("vert", "vrt2") for i in fr.Feature.LookupListIndex}
                for i in sorted(idx):
                    for st in gsub.LookupList.Lookup[i].SubTable:
                        st = getattr(st, "ExtSubTable", st)
                        if hasattr(st, "mapping"):
                            m.update(st.mapping)
            self.vert[path] = m
        return self.fonts[path]

    def find(self, cp: int):
        for path, ranges in self.slices:
            if any(a <= cp <= b for a, b in ranges):
                f = self._font(path)
                g = f.getBestCmap().get(cp)
                if g:
                    return f, g, self.vert[path].get(g)
        return None


# ───────────────────────────── 改造 ─────────────────────────────


def to_path(glyphset, name: str, squeeze: float, adv: int) -> pathops.Path:
    p = pathops.Path()
    pen = p.getPen()
    if squeeze != 1:
        cx = adv / 2
        pen = TransformPen(pen, (squeeze, 0, 0, 1, cx * (1 - squeeze), 0))
    glyphset[name].draw(pen)
    return p


def _ring(p: pathops.Path, r: float, flat: bool = False) -> pathops.Path:
    ring = pathops.Path()
    p.draw(ring.getPen())
    ring.stroke(r * 2, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    ring.convertConicsToQuads(FLAT_TOL if flat else CONIC_TOL)
    return flatten(ring) if flat else ring


def grow(p: pathops.Path, r: float, flat: bool = False) -> pathops.Path:
    out = pathops.op(p, _ring(p, r, flat), pathops.PathOp.UNION, fix_winding=True, clockwise=False)
    out.convertConicsToQuads(CONIC_TOL)
    return out


def shrink(p: pathops.Path, r: float, flat: bool = False) -> pathops.Path:
    out = pathops.op(p, _ring(p, r, flat), pathops.PathOp.DIFFERENCE, fix_winding=True, clockwise=False)
    out.convertConicsToQuads(CONIC_TOL)
    return out


def _morph(base: pathops.Path, radius: float, pool: float, flat: bool) -> pathops.Path:
    """积墨 + 晕开。某一步失败时把半径挪动一点点再试（收回的半径和刚晕开的半径恰好相等时，
    圆角正好缩成一个点，Skia 常在这种退化处失败）；四次都失败就抛出 PathOpsError，由 ink() 处理。"""

    def step(fn, q, r):
        for k in (1, 1.013, 0.987, 1.031):
            try:
                return fn(q, r * k, flat)
            except pathops.PathOpsError:
                continue
        raise pathops.PathOpsError(f"{fn.__name__}({r}) 四次都失败")

    if pool > 0:
        base = step(shrink, step(grow, base, pool), pool)
    if radius > 0:
        base = step(grow, base, radius)
    return base


def ink(p: pathops.Path, radius: float, pool: float = 0) -> tuple[pathops.Path, bool]:
    """
    pool：先晕开再收回同样的量（形态学“闭运算”），笔画相交的内角被填成圆弧，像墨在交接处积起来；
    radius：再整体晕开，外凸的角变圆、笔画加粗。
    返回 (轮廓, 是否为折线)。

    Skia 的布尔运算对“曲线 + 描边圆环”并不可靠：描边的内侧轮廓在凹处会打出许多小圈，收回时圆角又恰好
    缩成一点，这些退化的几何会让它要么抛错，要么不报错却算错（化的竖笔没了、偏只剩一半、桃糊成一团）；
    旧版在抛错时直接跳过这一步，南就只晕开没收回，粗了一圈。
    同一套运算在折线上是稳的，所以每个字都在折线上再算一遍作为对照：两者一致就用曲线版（点少、文件小），
    不一致或曲线版失败就用折线版，再由 refit() 重新拟合成曲线。
    """
    base = pathops.simplify(p, fix_winding=True, clockwise=False)
    if not list(base.segments):
        return base, False
    try:
        exact = _morph(flatten(base), radius, pool, flat=True)
    except pathops.PathOpsError:
        exact = None
    try:
        fast = _morph(base, radius, pool, flat=False)
    except pathops.PathOpsError:
        fast = None
    if fast is not None and (exact is None or _agree(fast, exact)):
        return fast, False
    if exact is None:
        raise pathops.PathOpsError("曲线、折线两种算法都失败")
    return exact, True


# ───────────────────────────── 折线 ─────────────────────────────

FLAT_TOL = 0.2  # 曲线拍成折线的容差（字体单位）
FIT_ERR = 1.5  # 折线重新拟合成三次曲线的容差
LINE_TOL, LINE_MIN = 0.2, 60  # 偏离不超过 LINE_TOL、长度不少于 LINE_MIN 的一串折线当作直线
SEG_MAX = 6.0  # 拟合前把长线段加密到这个长度以内，免得曲线在两点之间鼓出去
CORNER = math.radians(40)


class _FlattenPen(BasePen):
    def __init__(self, out):
        super().__init__(None)
        self.out = out

    def _moveTo(self, p):
        self.out.moveTo(p)
        self.cur = p

    def _lineTo(self, p):
        self.out.lineTo(p)
        self.cur = p

    def _qCurveToOne(self, p1, p2):
        p0 = self.cur
        d = math.hypot(p0[0] - 2 * p1[0] + p2[0], p0[1] - 2 * p1[1] + p2[1])
        n = max(1, math.ceil(math.sqrt(d / (4 * FLAT_TOL))))
        for i in range(1, n + 1):
            t = i / n
            s = 1 - t
            self.out.lineTo((s * s * p0[0] + 2 * s * t * p1[0] + t * t * p2[0], s * s * p0[1] + 2 * s * t * p1[1] + t * t * p2[1]))
        self.cur = p2

    def _curveToOne(self, p1, p2, p3):
        p0 = self.cur
        d = max(math.hypot(p0[0] - 2 * p1[0] + p2[0], p0[1] - 2 * p1[1] + p2[1]), math.hypot(p1[0] - 2 * p2[0] + p3[0], p1[1] - 2 * p2[1] + p3[1]))
        n = max(1, math.ceil(math.sqrt(3 * d / (4 * FLAT_TOL))))
        for i in range(1, n + 1):
            t = i / n
            s = 1 - t
            a, b, c, e = s**3, 3 * s * s * t, 3 * s * t * t, t**3
            self.out.lineTo((a * p0[0] + b * p1[0] + c * p2[0] + e * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + e * p3[1]))
        self.cur = p3

    def _closePath(self):
        self.out.closePath()

    def _endPath(self):
        self.out.endPath()


def flatten(p: pathops.Path) -> pathops.Path:
    q = pathops.Path()
    p.draw(_FlattenPen(q.getPen()))
    return q


def _polylines(p: pathops.Path) -> list[np.ndarray]:
    """折线路径 → 每个闭合轮廓一组点（去掉重复点和首尾重合点）"""
    out = []
    for c in p.contours:
        pts = []
        for verb, seg in c.segments:
            if verb in ("moveTo", "lineTo"):
                q = seg[0]
                if not pts or math.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) > 1e-6:
                    pts.append(q)
        while len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 1e-6:
            pts.pop()
        if len(pts) >= 3:
            out.append(np.array(pts, float))
    return out


def _agree(fast: pathops.Path, exact: pathops.Path) -> bool:
    """曲线版和折线版是否一致：取两者的异或，每一块的平均宽度（面积 ÷ 半周长）都在 1 个单位以内，
    就只是拍成折线、半径微调带来的细缝；宽过 1 个单位、面积过 30 的就是算错了。"""
    try:
        x = pathops.op(flatten(fast), exact, pathops.PathOp.XOR, fix_winding=True, clockwise=False)
    except pathops.PathOpsError:
        return False
    for pts in _polylines(flatten(x)):
        area = abs(0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
        perim = np.sum(np.linalg.norm(np.roll(pts, -1, 0) - pts, axis=1))
        if area > 30 and area / (perim / 2) > 1.0:
            return False
    return True


# 折线 → 三次曲线：先认出直线段，其余每段用 Schneider 的方法（Graphics Gems, 1990）拟合


def _cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def _unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def _bez(ctrl, t):
    s = 1 - t
    return (s**3)[:, None] * ctrl[0] + (3 * s * s * t)[:, None] * ctrl[1] + (3 * s * t * t)[:, None] * ctrl[2] + (t**3)[:, None] * ctrl[3]


def _chord_dev(pts):
    v = pts[-1] - pts[0]
    L = np.linalg.norm(v)
    if L < 1e-9:
        return np.linalg.norm(pts - pts[0], axis=1)
    return np.abs(_cross(v, pts - pts[0])) / L


def _bez_fit(pts, u, t1, t2):
    p0, p3 = pts[0], pts[-1]
    s = 1 - u
    A1 = (3 * s * s * u)[:, None] * t1
    A2 = (3 * s * u * u)[:, None] * t2
    c00, c01, c11 = np.sum(A1 * A1), np.sum(A1 * A2), np.sum(A2 * A2)
    tmp = pts - ((s**3 + 3 * s * s * u)[:, None] * p0 + (3 * s * u * u + u**3)[:, None] * p3)
    x0, x1 = np.sum(A1 * tmp), np.sum(A2 * tmp)
    det = c00 * c11 - c01 * c01
    seg = np.linalg.norm(p3 - p0)
    a1 = a2 = -1.0
    if abs(det) > 1e-12:
        a1 = (x0 * c11 - x1 * c01) / det
        a2 = (c00 * x1 - c01 * x0) / det
    if a1 < 1e-6 * seg or a2 < 1e-6 * seg or a1 > 2 * seg or a2 > 2 * seg:
        a1 = a2 = seg / 3
    return np.array([p0, p0 + t1 * a1, p3 + t2 * a2, p3])


def _reparam(ctrl, pts, u):
    d1 = 3 * (ctrl[1:] - ctrl[:-1])
    d2 = 2 * (d1[1:] - d1[:-1])
    s = 1 - u
    q = _bez(ctrl, u)
    q1 = (s * s)[:, None] * d1[0] + (2 * s * u)[:, None] * d1[1] + (u * u)[:, None] * d1[2]
    q2 = s[:, None] * d2[0] + u[:, None] * d2[1]
    num = np.sum((q - pts) * q1, 1)
    den = np.sum(q1 * q1, 1) + np.sum((q - pts) * q2, 1)
    ok = np.abs(den) > 1e-12
    nu = np.clip(u - np.where(ok, num / np.where(ok, den, 1), 0), 0, 1)
    nu[0], nu[-1] = 0, 1
    return np.maximum.accumulate(nu)


def _fit(pts, t1, t2, out):
    if len(pts) == 2 or _chord_dev(pts).max() <= FIT_ERR * 0.35:
        out.append(("line", pts[-1]))
        return
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    u = d / d[-1]
    for it in range(6):
        ctrl = _bez_fit(pts, u, t1, t2)
        e = np.linalg.norm(_bez(ctrl, u) - pts, axis=1)
        if e.max() <= FIT_ERR:
            out.append(("curve", ctrl[1], ctrl[2], ctrl[3]))
            return
        if e.max() > FIT_ERR * 8:
            break
        u = _reparam(ctrl, pts, u)
    k = min(max(int(np.argmax(e[1:-1])) + 1, 1), len(pts) - 2)
    tc = _unit(pts[k - 1] - pts[k + 1])
    _fit(pts[: k + 1], t1, tc, out)
    _fit(pts[k:], -tc, t2, out)


def _straights(P):
    """闭合折线上尽量长的直线段 [(i, j)]，下标可越过末尾（对 P 重复两遍取）"""
    n = len(P)
    Q = np.vstack([P, P])
    out = []
    i = 0
    while i < n:
        best = None
        j = i + 1
        while j - i < n:
            v = Q[j] - Q[i]
            L = math.hypot(*v)
            if j > i + 1 and L > 1e-9 and (np.abs(_cross(v, Q[i + 1 : j] - Q[i])) / L).max() > LINE_TOL:
                break
            if L >= LINE_MIN:
                best = j
            j += 1
        if best is None:
            i += 1
        else:
            out.append((i, best))
            i = best
    return out


def _densify(pts):
    out = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        k = max(1, math.ceil(np.linalg.norm(b - a) / SEG_MAX))
        out += [a + (b - a) * (j / k) for j in range(1, k + 1)]
    return np.array(out)


def refit(p: pathops.Path, pen):
    """把折线路径重新拟合成直线 + 三次曲线，画到 pen 上"""
    for P in _polylines(p):
        n = len(P)
        P = np.roll(P, -int(np.argmax(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1))), 0)  # 从最长的一段起头
        Q = np.vstack([P, P, P])  # 直线段的下标可越过末尾，最后一段还要接回第一段
        lines = _straights(P)
        segs = []
        if not lines:
            pts = _densify(np.vstack([P, P[:1]]))
            t = _unit(pts[1] - pts[-2])
            start = pts[0]
            _fit(pts, t, -t, segs)
        else:
            start = Q[lines[0][0]]
            for k, (i, j) in enumerate(lines):
                ni, nj = lines[k + 1] if k + 1 < len(lines) else (lines[0][0] + n, lines[0][1] + n)
                j = min(j, ni)
                segs.append(("line", Q[j]))
                if ni > j:
                    run = _densify(Q[j : ni + 1])
                    dl, dn = _unit(Q[j] - Q[i]), _unit(Q[nj] - Q[ni])
                    c1, c2 = _unit(run[1] - run[0]), _unit(run[-1] - run[-2])
                    # 和相邻直线相切（积墨、晕开之后理论上处处光滑）；真有尖角时就按折线自己的方向
                    t1 = dl if np.dot(dl, c1) > math.cos(CORNER) else c1
                    t2 = -dn if np.dot(dn, c2) > math.cos(CORNER) else -c2
                    _fit(run, t1, t2, segs)
        # 拟合时切碎的、几乎共线的相邻直线并成一条
        merged = []
        for s in segs:
            if s[0] == "line" and merged and merged[-1][0] == "line":
                a = merged[-2][-1] if len(merged) > 1 else start
                v = s[1] - a
                L = np.linalg.norm(v)
                if L > 1e-9 and abs(_cross(v, merged[-1][1] - a)) / L <= 0.3:
                    merged[-1] = s
                    continue
            merged.append(s)
        if merged and merged[-1][0] == "line":
            merged.pop()  # 最后一条直线由 closePath 补上
        pen.moveTo(tuple(start))
        for s in merged:
            if s[0] == "line":
                pen.lineTo(tuple(s[1]))
            else:
                pen.curveTo(tuple(s[1]), tuple(s[2]), tuple(s[3]))
        pen.closePath()


def to_glyph(p: pathops.Path, polyline: bool = False):
    tt = TTGlyphPen(None)
    if polyline:
        refit(p, Cu2QuPen(tt, max_err=CURVE_ERR, reverse_direction=True))
        return tt.glyph(dropImpliedOnCurves=True)
    # 圆角是由许多段很短的二次曲线拼成的：先合并重拟合成三次曲线，再转回二次，点数少三成左右
    try:
        p.draw(Qu2CuPen(Cu2QuPen(tt, max_err=CURVE_ERR, reverse_direction=True), max_err=CURVE_ERR * 0.75, all_cubic=True))
    except NotImplementedError:  # 没有落在线上的点的闭合曲线（如句号的小圈）不能重拟合，原样输出
        tt = TTGlyphPen(None)
        p.draw(Cu2QuPen(tt, max_err=CURVE_ERR, reverse_direction=True))
    return tt.glyph(dropImpliedOnCurves=True)


def is_han(cp: int) -> bool:
    return 0x2E80 <= cp <= 0x9FFF or 0xF900 <= cp <= 0xFAFF or 0x20000 <= cp


def gname(cp: int) -> str:
    return f"uni{cp:04X}" if cp <= 0xFFFF else f"u{cp:05X}"


_SOURCES: dict[int, Source] = {}


def _make_glyph(job):
    """（在子进程里）取源字形、积墨晕开、转成 TrueType 字形"""
    src_weight, cp, srcname, squeeze, adv, radius, pool = job
    if src_weight not in _SOURCES:
        _SOURCES[src_weight] = Source(src_weight)
    f, _, _ = _SOURCES[src_weight].find(cp)
    path, polyline = ink(to_path(f.getGlyphSet(), srcname, squeeze, adv), radius, pool)
    return to_glyph(path, polyline), polyline


def build(cps: set[int], css_weight: int, src_weight: int, radius: float, pool: float, slug: str, ttf_dir: Path | None):
    src = Source(src_weight)
    order = [".notdef"]
    cmap: dict[int, str] = {}
    glyphs, hmtx, vmtx = {}, {}, {}
    vert_rules = []
    missing = []
    refitted = []
    jobs = []
    ref = None
    for cp in sorted(cps):
        hit = src.find(cp)
        if not hit:
            missing.append(chr(cp))
            continue
        f, g, valt = hit
        ref = ref or f
        adv = f["hmtx"][g][0]
        vadv, vtsb = f["vmtx"][g] if "vmtx" in f else (1000, 0)
        squeeze = HAN_SQUEEZE if is_han(cp) else 1
        name = gname(cp)
        for nm, srcname in [(name, g)] + ([(name + ".vert", valt)] if valt else []):
            jobs.append((src_weight, cp, srcname, squeeze, adv, radius, pool))
            order.append(nm)
            hmtx[nm] = f["hmtx"][srcname][0]
            vmtx[nm] = (vadv, vtsb)
        cmap[cp] = name
        if valt:
            vert_rules.append(f"sub {name} by {name}.vert;")

    # 每个字形要在曲线、折线上各算一遍，分给多个进程并行
    with ProcessPoolExecutor() as pool_ex:
        for nm, job, (glyph, polyline) in zip(order[1:], jobs, pool_ex.map(_make_glyph, jobs, chunksize=8)):
            if polyline:
                refitted.append(chr(job[1]) + ("（竖排）" if nm.endswith(".vert") else ""))
            glyphs[nm] = glyph
            glyph.recalcBounds(None) if hasattr(glyph, "coordinates") else None
            hmtx[nm] = (hmtx[nm], getattr(glyph, "xMin", 0))

    glyphs[".notdef"] = TTGlyphPen(None).glyph()
    hmtx[".notdef"] = (500, 0)
    vmtx[".notdef"] = (1000, 0)

    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(hmtx)
    hh, os2 = ref["hhea"], ref["OS/2"]
    fb.setupHorizontalHeader(ascent=hh.ascent, descent=hh.descent, lineGap=hh.lineGap)
    fb.setupVerticalHeader(ascent=500, descent=-500)
    fb.setupVerticalMetrics(vmtx)
    style = "Regular" if css_weight == 400 else "Heavy"
    fb.setupNameTable({
        "copyright": "Copyright 2017 Adobe Systems Incorporated (Noto Serif SC). Modified for 岁时有色.",
        "familyName": FAMILY,
        "styleName": style,
        "uniqueFontIdentifier": f"SuishiSong-{style}",
        "fullName": f"{FAMILY} {style}",
        "psName": f"SuishiSong-{style}",
        "version": "Version 1.000",
        "licenseDescription": "This Font Software is licensed under the SIL Open Font License, Version 1.1.",
        "licenseInfoURL": "https://openfontlicense.org",
    })
    fb.setupOS2(
        usWeightClass=css_weight,
        sTypoAscender=os2.sTypoAscender, sTypoDescender=os2.sTypoDescender, sTypoLineGap=os2.sTypoLineGap,
        usWinAscent=os2.usWinAscent, usWinDescent=os2.usWinDescent,
        fsType=0, achVendID="SSYS",
    )
    fb.setupPost()
    if vert_rules:
        fea = "languagesystem DFLT dflt;\nlanguagesystem hani dflt;\nfeature vert {\n" + "\n".join(vert_rules) + "\n} vert;\n"
        addOpenTypeFeaturesFromString(fb.font, fea)

    font = fb.font
    if ttf_dir:
        ttf_dir.mkdir(parents=True, exist_ok=True)
        font.save(ttf_dir / f"{slug}.ttf")
    buf = io.BytesIO()
    font.save(buf)
    return buf.getvalue(), len(cmap), missing, refitted


# ───────────────────────────── 分包 ─────────────────────────────


def plan_tiers(cps: set[int], weight: int, per_char: int, file_cost: int) -> dict[int, str]:
    """
    把一个字重的字分进几个文件（unicode-range 互不重叠，浏览器只下载页面上出现了字的那几个）。
    哪个字出现在哪些页面，取自 scripts/font-chars.json（浏览器里实测的扫描结果），
    分法沿用 subset_fonts.make_tiers_cluster：每天的首页都出现的字归 core（构建时预加载），
    其余按“出现在哪些页面”聚类，使全站总下载量最小。
    扫描里没见过的字（新加的文字）归 rest；ASCII 一律归 core。
    """
    import subset_fonts as sf

    scopes = json.loads(CHARS_JSON.read_text(encoding="utf8"))["scopes"]
    use: dict[int, set[str]] = defaultdict(set)
    for scope, by_face in scopes.items():
        for key, chars in by_face.items():
            w = int(float(key.rsplit("|", 2)[1]))
            if (900 if w >= 600 else 400) != weight:
                continue
            for ch in chars:
                if ord(ch) in cps:
                    use[ord(ch)].add(scope)
    face = sf.Face(FAMILY, weight, "normal", [])
    sf.EST_PER_CHAR[FAMILY] = per_char
    tiers = sf.make_tiers_cluster({face: use}, list(scopes), file_cost)[face]
    for cp in range(0x20, 0x7F):
        tiers[cp] = "core"
    for cp in cps - tiers.keys():
        tiers[cp] = "rest"
    return tiers


def subset_woff2(ttf: bytes, cps: set[int]) -> bytes:
    opts = subset.Options()
    opts.layout_features = ["vert", "vrt2"]
    opts.flavor = "woff2"
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.notdef_outline = False
    font = TTFont(io.BytesIO(ttf))
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=cps)
    sub.subset(font)
    out = io.BytesIO()
    font.flavor = "woff2"
    font.save(out)
    return out.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ttf", type=Path, help="另存 .ttf 到这个目录（预览用）")
    ap.add_argument("--out", type=Path, help="输出目录（默认 src/assets/fonts）")
    ap.add_argument("--chars", help="只生成这些字（试样用，不分包）")
    ap.add_argument("--file-cost", type=int, default=30000, help="分包时每多一个文件折算的字节数（越大文件越少）")
    args = ap.parse_args()

    global OUT_DIR
    if args.out:
        OUT_DIR = args.out
    cps = {ord(c) for c in args.chars} if args.chars else site_chars()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("*.woff2"):
        old.unlink()
    from subset_fonts import css_ranges

    css = ["/* 由 scripts/build_font.py 生成，不要手改 */"]
    for css_weight, src_weight, radius, pool, slug in STYLES:
        ttf, n, missing, refitted = build(cps, css_weight, src_weight, radius, pool, slug, args.ttf)
        have = set(TTFont(io.BytesIO(ttf)).getBestCmap())
        per_char = len(subset_woff2(ttf, have)) // max(1, len(have))
        print(f"{slug}: {n} 字，整套 {per_char * len(have) / 1024:.0f} KB")
        if missing:
            print("  思源宋体里没有、交给系统字体的字：", "".join(missing))
        if refitted:
            print(f"  曲线运算出错、改用折线结果的 {len(refitted)} 个字形：", "、".join(refitted))
        tiers = plan_tiers(have, css_weight, per_char, args.file_cost) if not args.chars else {cp: "all" for cp in have}
        groups: dict[str, set[int]] = defaultdict(set)
        for cp, t in tiers.items():
            groups[t].add(cp)
        rank = {"core": 0, "rest": 99}
        for t in sorted(groups, key=lambda t: (rank.get(t, 1), t)):
            data = subset_woff2(ttf, groups[t])
            name = f"{slug}-{t}.woff2"
            (OUT_DIR / name).write_bytes(data)
            print(f"  {name:36} {len(groups[t]):5} 字 {len(data) / 1024:6.1f} KB")
            css += [
                "@font-face {",
                f"  font-family: '{FAMILY}';",
                "  font-style: normal;",
                f"  font-weight: {css_weight};",
                "  font-display: swap;",
                f"  src: url('./{name}') format('woff2');",
                f"  unicode-range: {css_ranges(groups[t])};",
                "}",
            ]
    (OUT_DIR / "fonts.css").write_text(chr(10).join(css) + chr(10), encoding="utf8")


if __name__ == "__main__":
    sys.exit(main())
