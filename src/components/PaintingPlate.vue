<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useCopy } from '../composables/useCopy'
import { useTerm } from '../composables/useTerm'
import {
  closeness,
  HOLDER,
  leafLabel,
  LICENSE,
  paintingImage,
  paintingLabel,
  paintingOfPlate,
  paintingPage,
  type Plate,
} from '../data/paintings'
import { TERMS, type Term } from '../data/terms'
import { deltaE2000, onColor, rgbToHex, rgbToLab, toLab, type Lab } from '../utils/color'
import { smoothScrollTo } from '../utils/motion'

/**
 * 画中设色：这个节气配的那幅古画，画里物候那一块用了哪几种颜色；
 * 再让读者自己在画上寻色——鼠标移到哪里（手机上点哪里），就读出那一处的颜色，
 * 告诉他最接近二十四个节气色里的哪一个。
 * 没有配到画的节气不渲染这个组件，由节气页决定。
 */
const props = defineProps<{ plate: Plate }>()
const { term } = useTerm()
const { copy } = useCopy()

const pick = computed(() => props.plate)
const painting = computed(() => paintingOfPlate(pick.value))
const label = computed(() => paintingLabel(painting.value))
/** 右栏小字：册页写第几开，其余写形制 */
const kicker = computed(() => leafLabel(painting.value) || painting.value.format)
const src = computed(() => paintingImage(painting.value))

const status = ref<'loading' | 'ready' | 'error'>('loading')

/* ── 颜色的说法 ── */

const TERM_LABS = TERMS.map((t) => ({ term: t, lab: toLab(t.color.hex) }))

/** 二十四个节气色里离它最近的一个 */
function nearestTerm(lab: Lab): { term: Term; de: number } {
  let best = { term: TERM_LABS[0].term, de: Infinity }
  for (const t of TERM_LABS) {
    const de = deltaE2000(lab, t.lab)
    if (de < best.de) best = { term: t.term, de }
  }
  return best
}

/** 一个颜色大致是什么色：按 Lab 的明度、彩度和色相角说。古画上多是灰调，灰调单独分得细一些 */
function hueWord([l, a, b]: Lab): string {
  const c = Math.hypot(a, b)
  if (c < 6) return l > 78 ? '近白的素色' : l < 35 ? '墨色' : '灰色'
  const h = ((Math.atan2(b, a) * 180) / Math.PI + 360) % 360
  const warm = h < 100 || h >= 345
  if (c < 14) {
    if (warm) return l < 40 ? '褐色' : '暖灰色'
    if (h < 135) return '灰绿色'
    return l < 40 ? '墨青色' : '冷灰色'
  }
  let w: string
  if (h < 40 || h >= 345) w = l > 65 && c < 35 ? '粉' : '红'
  else if (h < 70) w = l < 55 ? '赭' : '橙'
  else if (h < 100) w = l < 55 ? '土黄' : '黄'
  else if (h < 200) w = h < 135 ? '黄绿' : '绿'
  else if (h < 250) w = '青'
  else if (h < 300) w = '蓝'
  else w = '紫'
  if (c < 25) w = { 粉: '灰粉', 红: '灰红', 赭: '灰赭', 橙: '灰橙', 土黄: '土黄', 黄: '灰黄', 黄绿: '灰绿', 绿: '灰绿', 青: '灰青', 蓝: '灰蓝', 紫: '灰紫' }[w]!
  return `${w}色`
}

/** 色相的大类，比较“偏哪边”时用 */
function hueFamily([, a, b]: Lab): string {
  const h = ((Math.atan2(b, a) * 180) / Math.PI + 360) % 360
  if (h < 40 || h >= 345) return '红'
  if (h < 70) return '橙'
  if (h < 100) return '黄'
  if (h < 200) return '绿'
  if (h < 300) return '蓝'
  return '紫'
}

const CN = ['', '一', '两', '三', '四', '五']

const palette = computed(() => pick.value.palette)
const swatchLabs = computed(() => palette.value.map((s) => toLab(s.hex)))

const headline = computed(() => {
  const n = palette.value.length
  return n === 1 ? `画${pick.value.paletteOf}，只用了一种颜色` : `画${pick.value.paletteOf}，用了${CN[n]}种颜色`
})

/** 拿画里离节气色最近的那一种，和节气色比：深浅、浓淡、色相各差在哪里 */
const compare = computed(() => {
  const name = term.value.color.name
  const tLab = toLab(term.value.color.hex)
  let i = 0
  let de = Infinity
  swatchLabs.value.forEach((lab, k) => {
    const d = deltaE2000(lab, tLab)
    if (d < de) [i, de] = [k, d]
  })
  const sLab = swatchLabs.value[i]
  const word = hueWord(sLab)
  if (de <= 7) return `画里的这种${word}，与${name}相近。`

  const [ls, as, bs] = sLab
  const [lt, at, bt] = tLab
  const cs = Math.hypot(as, bs)
  const ct = Math.hypot(at, bt)
  const parts: string[] = []
  const dl = ls - lt
  if (Math.abs(dl) > 5) parts.push(`${dl < 0 ? '暗' : '亮'}${Math.abs(dl) > 15 ? '得多' : '一些'}`)
  const dc = cs - ct
  if (Math.abs(dc) > 5) parts.push(`${dc < 0 ? '灰' : '艳'}${Math.abs(dc) > 15 ? '得多' : '一些'}`)
  const clauses: string[] = []
  if (parts.length) clauses.push(`比${name}${parts.join('、')}`)
  if (cs > 10 && ct > 10 && hueFamily(sLab) !== hueFamily(tLab)) clauses.push(`和${name}已经不是一路颜色`)
  else if (bs > 0 !== bt > 0 && Math.abs(bs - bt) > 6) clauses.push(`${name}偏${bt < 0 ? '冷' : '暖'}，它偏${bs < 0 ? '冷' : '暖'}`)
  return `离${name}最近的是一种${word}，${clauses.join('，') || `和${name}只差在细处`}。`
})

/* ── 画上的像素 ── */

const imgEl = ref<HTMLImageElement | null>(null)
const maskEl = ref<HTMLCanvasElement | null>(null)
/** 原图像素：现场取色用。读不到（比如图片跨域）就不开取色 */
let full: ImageData | null = null
/** 缩小到 MASK_W 宽的 Lab：色块悬停时标出画里哪些地方用了这种颜色 */
let small: { w: number; h: number; lab: Float32Array } | null = null
const canPick = ref(false)

const MASK_W = 360
/** 取色窗口：边长为画宽的 1% */
const WIN = 0.01
/** 离某种颜色多近才算“用了这种颜色”（ΔE76，只用来画遮罩） */
const MASK_DE = 16

function onLoad() {
  status.value = 'ready'
  const img = imgEl.value
  if (!img) return
  try {
    const c = document.createElement('canvas')
    c.width = img.naturalWidth
    c.height = img.naturalHeight
    const ctx = c.getContext('2d', { willReadFrequently: true })!
    ctx.drawImage(img, 0, 0)
    full = ctx.getImageData(0, 0, c.width, c.height)
    canPick.value = true
  } catch {
    full = null
    canPick.value = false
  }
}

function readSmall() {
  if (small || !imgEl.value) return small
  const img = imgEl.value
  const w = MASK_W
  const h = Math.round((img.naturalHeight * w) / img.naturalWidth)
  const c = document.createElement('canvas')
  c.width = w
  c.height = h
  const ctx = c.getContext('2d', { willReadFrequently: true })!
  ctx.drawImage(img, 0, 0, w, h)
  let data: Uint8ClampedArray
  try {
    data = ctx.getImageData(0, 0, w, h).data
  } catch {
    return null
  }
  const lab = new Float32Array(w * h * 3)
  for (let i = 0, j = 0; i < data.length; i += 4, j += 3) {
    const [l, a, b] = rgbToLab(data[i], data[i + 1], data[i + 2])
    lab[j] = l
    lab[j + 1] = a
    lab[j + 2] = b
  }
  small = { w, h, lab }
  return small
}

/** (x%, y%) 附近一小块的平均色 */
function sample(xp: number, yp: number): string {
  if (!full) return pick.value.hex
  const { width: w, height: h, data } = full
  const win = Math.max(3, Math.round(w * WIN))
  const x0 = Math.min(Math.max(Math.round((xp / 100) * w) - (win >> 1), 0), w - win)
  const y0 = Math.min(Math.max(Math.round((yp / 100) * h) - (win >> 1), 0), h - win)
  let r = 0
  let g = 0
  let b = 0
  for (let y = y0; y < y0 + win; y++) {
    for (let x = x0; x < x0 + win; x++) {
      const i = (y * w + x) * 4
      r += data[i]
      g += data[i + 1]
      b += data[i + 2]
    }
  }
  const n = win * win
  return rgbToHex([r / n, g / n, b / n])
}

/* ── 色块悬停：画上只亮出用这种颜色的地方 ── */

const activeSwatch = ref<number | null>(null)
/** 有没有鼠标：手机上没有悬停，提示要换个说法 */
const canHover = typeof window !== 'undefined' && window.matchMedia?.('(hover: hover)').matches

watch(activeSwatch, (i) => {
  const cv = maskEl.value
  if (i === null || !cv) return
  const px = readSmall()
  if (!px) return
  const { w, h, lab } = px
  cv.width = w
  cv.height = h
  const ctx = cv.getContext('2d')!
  const out = ctx.createImageData(w, h)
  const labs = swatchLabs.value
  for (let p = 0, j = 0; p < w * h; p++, j += 3) {
    let best = -1
    let bd = Infinity
    for (let k = 0; k < labs.length; k++) {
      const d = Math.hypot(lab[j] - labs[k][0], lab[j + 1] - labs[k][1], lab[j + 2] - labs[k][2])
      if (d < bd) [best, bd] = [k, d]
    }
    const o = p * 4
    out.data[o] = 245
    out.data[o + 1] = 240
    out.data[o + 2] = 230
    out.data[o + 3] = best === i && bd < MASK_DE ? 0 : 214
  }
  ctx.putImageData(out, 0, 0)
})

const swatchCaption = computed(() => {
  const i = activeSwatch.value
  if (i === null)
    return canHover
      ? '把鼠标移到色块上，画里用这种颜色的地方会亮出来；点一下复制色值。'
      : '按住色块，画里用这种颜色的地方会亮出来；点一下复制色值。'
  const s = palette.value[i]
  const near = nearestTerm(swatchLabs.value[i])
  return `${s.hex}，约占 ${s.share}%。二十四个节气色里，离它最近的是${near.term.name}的${near.term.color.name}。`
})

/* ── 在画上寻色 ── */

interface Point {
  x: number
  y: number
  hex: string
}
/** 鼠标所在处（只有鼠标才有，手指没有悬停） */
const hover = ref<Point | null>(null)
/** 点按定住的一处 */
const pinned = ref<Point | null>(null)
const point = computed<Point>(() => hover.value ?? pinned.value ?? { x: pick.value.x, y: pick.value.y, hex: pick.value.hex })
const isAuto = computed(() => !hover.value && !pinned.value)

const pointLab = computed(() => toLab(point.value.hex))
const near = computed(() => nearestTerm(pointLab.value))
const deSelf = computed(() => deltaE2000(pointLab.value, toLab(term.value.color.hex)))
const pointName = computed(() => (isAuto.value ? pick.value.subject : hover.value ? '鼠标所在处' : '你点的这一处'))

function posOf(e: MouseEvent): { x: number; y: number } {
  const r = (e.currentTarget as HTMLElement).getBoundingClientRect()
  const clamp = (v: number) => Math.min(100, Math.max(0, v))
  return { x: clamp(((e.clientX - r.left) / r.width) * 100), y: clamp(((e.clientY - r.top) / r.height) * 100) }
}

let raf = 0
function onMove(e: PointerEvent) {
  if (e.pointerType !== 'mouse' || !canPick.value) return
  if ((e.target as Element).closest('.dot')) {
    hover.value = null
    return
  }
  const p = posOf(e)
  cancelAnimationFrame(raf)
  raf = requestAnimationFrame(() => (hover.value = { ...p, hex: sample(p.x, p.y) }))
}
function onLeave() {
  cancelAnimationFrame(raf)
  hover.value = null
}
function onPick(e: MouseEvent) {
  if (!canPick.value || (e.target as Element).closest('.dot, a')) return
  const p = posOf(e)
  pinned.value = { ...p, hex: sample(p.x, p.y) }
}
function resetPick() {
  pinned.value = null
  hover.value = null
}
onBeforeUnmount(() => cancelAnimationFrame(raf))

watch(src, () => {
  status.value = 'loading'
  full = null
  small = null
  canPick.value = false
  activeSwatch.value = null
  resetPick()
})

/** 画上的物候标注；点一个，亮出它的名字，能对上三候的就跳到那一候 */
const marks = computed(() => pick.value.marks)
const active = ref<number | null>(null)
watch(pick, () => {
  active.value = null
})
const pentadLabels = ['初候', '二候', '三候']
function pentadName(i: number | undefined) {
  return i === undefined ? '' : `${pentadLabels[i]}“${term.value.pentads[i]}”`
}
function onMark(i: number) {
  active.value = active.value === i ? null : i
  const pe = marks.value[i]?.pentad
  if (pe === undefined) return
  const el = document.getElementById(`pentad-${pe}`)
  if (!el) return
  smoothScrollTo(el)
  el.classList.remove('is-flash')
  void el.offsetWidth
  el.classList.add('is-flash')
  setTimeout(() => el.classList.remove('is-flash'), 2600)
}

/**
 * 画的显示宽度：竖幅按高度封顶，小图最多放大到原图的 1.4 倍，免得发虚。
 * 横幅的册页算出来比栏宽还宽，照旧撑满。
 */
const UPSCALE = 1.4
const mountStyle = computed(() => {
  const { w, h } = painting.value
  return {
    '--leaf-w': `min(${Math.round(w * UPSCALE)}px, calc(min(80vh, 760px) * ${(w / h).toFixed(4)}))`,
  }
})

/**
 * 放大镜：把同一张图放大若干倍，让取色点落在圆心。
 * 大图放大 6 倍；小图少放大一些，放大镜里的像素才不至于太糊。
 */
const zoom = computed(() => Math.min(6, Math.max(3, painting.value.w / 100)))
const loupe = computed(() => {
  const ratio = painting.value.w / painting.value.h
  const kx = zoom.value
  const ky = zoom.value / ratio
  const px = (0.5 - (point.value.x / 100) * kx) / (1 - kx)
  const py = (0.5 - (point.value.y / 100) * ky) / (1 - ky)
  return {
    // 图片还没到时只露底色：放大镜和上面的画是同一张图，
    // 不能让它先把图拉一遍（那样懒加载就白做了，节气页首屏平白多下 100–200 KB）
    ...(status.value === 'ready' ? { backgroundImage: `url(${src.value})` } : {}),
    backgroundSize: `${zoom.value * 100}% auto`,
    backgroundPosition: `${(px * 100).toFixed(2)}% ${(py * 100).toFixed(2)}%`,
    // 圆心小圈的大小跟着倍数走，约等于取平均色的那一小块（程序取色约占画宽 2%，现场取色 1%）
    '--dot': `${(zoom.value * (isAuto.value ? 2.25 : 1.125)).toFixed(2)}%`,
  }
})

const alt = computed(
  () =>
    `${label.value}，馆方题名 ${painting.value.subtitle}。` +
    `画里${pick.value.paletteOf}用的颜色有 ${palette.value.map((s) => s.hex).join('、')}。` +
    (marks.value.length ? `画上标出了${marks.value.map((m) => m.label).join('、')}。` : ''),
)

const credit = computed(() => {
  const p = painting.value
  const who = p.years ? `${p.artist}（${p.years}）` : p.artist
  return `${who}《${p.work}》，${p.dynasty}，${p.date}，${p.format}，${p.medium}。${HOLDER}藏，开放图像（${LICENSE}）。`
})
</script>

<template>
  <section id="painting" class="plate section" aria-labelledby="plate-title">
    <div class="wrap">
      <header class="plate__head">
        <h2 id="plate-title" v-reveal class="section-title">画中设色</h2>
        <p v-reveal="80" class="lede">{{ pick.why }}</p>
      </header>

      <div v-reveal="120" class="plate__grid">
        <figure class="mount" :style="mountStyle">
          <div
            class="leaf"
            :class="{ 'can-pick': canPick }"
            :style="{ aspectRatio: `${painting.w} / ${painting.h}` }"
            @pointermove="onMove"
            @pointerleave="onLeave"
            @click="onPick"
          >
            <img
              ref="imgEl"
              :key="src"
              :class="{ 'is-ready': status === 'ready' }"
              :src="src"
              :width="painting.w"
              :height="painting.h"
              :alt="alt"
              loading="lazy"
              decoding="async"
              referrerpolicy="no-referrer"
              @load="onLoad"
              @error="status = 'error'"
            />
            <canvas ref="maskEl" class="leaf__mask" :class="{ 'is-on': activeSwatch !== null }" aria-hidden="true"></canvas>

            <p v-if="status === 'error'" class="leaf__error">
              这幅画的图片没有载入。刷新页面试试，或者
              <a :href="paintingPage(painting)" target="_blank" rel="noopener noreferrer">到馆方页面看原作</a>。
            </p>

            <span
              v-if="status === 'ready'"
              class="mark"
              :class="{ 'mark--left': point.x > 62, 'is-live': hover, 'is-quiet': activeSwatch !== null }"
              :style="{ left: `${point.x}%`, top: `${point.y}%`, '--x': point.x }"
              aria-hidden="true"
            >
              <span class="mark__tag">
                <template v-if="isAuto"><span>{{ pick.subject }} ·</span> <span>取色</span></template>
                <template v-else><span>取色 ·</span> <span class="latin">{{ point.hex }}</span></template>
              </span>
            </span>

            <template v-if="status === 'ready'">
              <button
                v-for="(m, i) in marks"
                :key="i"
                type="button"
                class="dot"
                :class="{ 'is-on': active === i, 'dot--left': m.x > 62, 'dot--link': m.pentad !== undefined }"
                :style="{ left: `${m.x}%`, top: `${m.y}%`, '--x': m.x }"
                :aria-label="`${m.label}${m.pentad !== undefined ? '，对应' + pentadName(m.pentad) : ''}`"
                @click="onMark(i)"
              >
                <span aria-hidden="true">{{ i + 1 }}</span>
                <span class="dot__tag" aria-hidden="true">{{ m.label }}</span>
              </button>
            </template>
          </div>

          <figcaption class="mount__caption">
            <span>{{ label }}</span>
            <span class="latin">{{ painting.subtitle }}</span>
          </figcaption>

          <ol v-if="marks.length" class="legend" aria-label="画上的物候">
            <li v-for="(m, i) in marks" :key="i">
              <button type="button" :class="{ 'is-on': active === i }" @click="onMark(i)">
                <b aria-hidden="true">{{ i + 1 }}</b>
                <span class="legend__what">{{ m.label }}</span>
                <span v-if="m.note" class="legend__note">{{ m.note }}</span>
                <span v-if="m.pentad !== undefined" class="legend__go">{{ pentadName(m.pentad) }} ↑</span>
              </button>
            </li>
          </ol>
        </figure>

        <div class="found">
          <div class="found__head">
            <p class="found__leaf">{{ kicker }}<span>{{ painting.name }}</span></p>
            <h3 class="found__title">{{ headline }}</h3>
          </div>

          <div class="tone">
            <div class="tone__row">
              <ul class="swatches" :aria-label="`画中设色：${pick.paletteOf}`">
                <li v-for="(s, i) in palette" :key="s.hex" :style="{ flexGrow: s.share }">
                  <button
                    type="button"
                    :class="{ 'is-on': activeSwatch === i }"
                    :style="{ background: s.hex, color: onColor(s.hex) }"
                    :aria-label="`${s.hex}，约占 ${s.share}%，点按复制色值`"
                    @pointerenter="activeSwatch = i"
                    @pointerleave="activeSwatch = null"
                    @focus="activeSwatch = i"
                    @blur="activeSwatch = null"
                    @click="copy(s.hex)"
                  >
                    <span v-if="s.share >= 12" class="latin" aria-hidden="true">{{ s.share }}%</span>
                  </button>
                </li>
              </ul>
              <p class="tone__term" :style="{ background: term.color.hex, color: onColor(term.color.hex) }">
                <span>节气色</span>{{ term.color.name }}
              </p>
            </div>
            <p class="tone__cap" aria-live="polite">{{ swatchCaption }}</p>
            <p class="found__verdict">{{ compare }}</p>
          </div>

          <div class="pick">
            <h4 class="pick__title">在画上寻色</h4>
            <p class="pick__hint">
              <template v-if="canPick">在画上移动鼠标，或点按任意一处，读出那里的颜色，看它最接近哪个节气。</template>
              <template v-else-if="status === 'error'">图片没有载入，暂时不能在画上取色。</template>
              <template v-else>图片载入后，可以在画上移动鼠标或点按取色。</template>
              起初圈出的，是程序在{{ pick.subject }}上找到的、最接近{{ term.color.name }}的一处。
            </p>

            <div class="pick__proof">
              <div v-if="status !== 'error'" class="loupe" :style="loupe" aria-hidden="true"><i></i></div>
              <dl class="pair">
                <div :style="{ background: point.hex, color: onColor(point.hex) }">
                  <dt>画中取色 · {{ pointName }}</dt>
                  <dd class="latin">{{ point.hex }}</dd>
                </div>
                <div :style="{ background: near.term.color.hex, color: onColor(near.term.color.hex) }">
                  <dt>最近的节气色 · {{ near.term.color.name }}</dt>
                  <dd class="latin">{{ near.term.color.hex }}</dd>
                </div>
              </dl>
            </div>

            <p class="found__de" aria-live="polite">
              色差 <span class="latin">ΔE {{ near.de.toFixed(1) }}</span><i aria-hidden="true"></i>{{ closeness(near.de) }}
            </p>
            <p class="pick__near">
              <template v-if="near.term.index === term.index">它最接近的，就是{{ term.name }}自己的{{ term.color.name }}。</template>
              <template v-else>
                最接近的是
                <RouterLink class="link" :to="{ name: 'term', params: { slug: near.term.slug } }"
                  >{{ near.term.name }}的{{ near.term.color.name }}<span aria-hidden="true">→</span></RouterLink
                >；与{{ term.name }}的{{ term.color.name }}差 <span class="latin">ΔE {{ deSelf.toFixed(1) }}</span>，{{
                  closeness(deSelf)
                }}。
              </template>
            </p>
            <button v-if="pinned" type="button" class="link pick__reset" @click="resetPick">回到程序找的那一处</button>
          </div>

          <div class="found__foot">
            <p class="found__credit">
              {{ credit }}<template v-if="painting.detail">这里只截了原画的一段。</template>
            </p>
            <a class="link found__link" :href="paintingPage(painting)" target="_blank" rel="noopener noreferrer">
              到馆方页面看原作<span aria-hidden="true">↗</span>
            </a>
          </div>
        </div>
      </div>

      <p v-reveal class="plate__note">
        画是按题材配的：画的是这个节气的物候、花木或景致，才配给这个节气，颜色对不对得上不作为条件。右边的色带，是用程序把画里物候那一块（花、叶、果、雪……）的颜色读出来、归成几类、按所占多少排的，绢和纸的底子、印章与题跋都不算；水墨和淡设色的画只读得出一两种颜色，就只列一两种，不凑数。拿它和节气色对照，差得远是常事：几百年下来，绢纸泛黄，颜料褪色，古画上的颜色本来就比今天整理出来的传统色灰、暗。在画上寻色，取的是那一点附近一小块的平均色；色差按
        CIEDE2000 计算，数值越小越接近。带数字的小圆点标的是画里对得上这个节气的物候，能对上三候的，点一下就跳到那一候；画里没有画到的候，不硬配。网页用图裁去了裱边，标“局部”的只截了原画的一段。中文题名有馆方中文名的照录，没有的据英文题名意译，都不一定是画上原题。
      </p>
    </div>
  </section>
</template>

<style scoped>
/* 题头：左标题 5 份、右说明 7 份 */
.plate__head {
  --gap: clamp(32px, 6vw, 96px);
  display: flex;
  align-items: flex-end;
  column-gap: var(--gap);
  margin-bottom: var(--sp-8);
}
.plate__head > * {
  min-width: 0;
}
.plate__head > :first-child {
  flex: 0 1 calc((100% - var(--gap)) * 5 / 12);
}
.plate__head > :last-child {
  flex: 0 1 calc((100% - var(--gap)) * 7 / 12);
}
.plate__head .lede {
  max-width: 32em;
}

/* 画心占 8 份、右边的取色说明占 4 份，上下居中 */
.plate__grid {
  --gap: clamp(32px, 5vw, 72px);
  display: flex;
  align-items: center;
  column-gap: var(--gap);
}
.plate__grid > .mount {
  flex: 0 1 calc((100% - var(--gap)) * 8 / 12);
  min-width: 0;
}
.plate__grid > :last-child {
  flex: 0 1 calc((100% - var(--gap)) * 4 / 12);
  min-width: 0;
}

/* ── 画心与裱边 ── */
.mount {
  --pad: clamp(12px, 1.8vw, 26px);
  box-sizing: border-box;
  /* 宽度被上限卡住时，左右 auto 外边距让画在自己那一栏里居中 */
  margin-inline: auto;
  width: 100%;
  max-width: calc(var(--leaf-w) + 2 * var(--pad));
  padding: var(--pad);
  padding-bottom: 0;
  background: var(--paper-bright);
  box-shadow:
    0 0 0 1px var(--line),
    0 40px 70px -48px rgb(43 42 40 / 0.55);
}
.leaf {
  position: relative;
  /* 取色点的标签要按画面宽度算还剩多少地方（cqw），免得压到版心之外 */
  container-type: inline-size;
  background: #e8e0d0;
  /* 取色点入场时从 1.8 倍缩小落下，标签跟着放大；不裁掉的话窄屏上这 0.7 秒会把页面撑宽、出现横向滚动 */
  overflow: hidden;
  overflow: clip;
}
.leaf img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  opacity: 0;
  transition: opacity 0.7s var(--ease);
}
.leaf img.is-ready {
  opacity: 1;
}
.leaf__error {
  position: absolute;
  inset: 0;
  display: grid;
  place-content: center;
  padding: var(--sp-4);
  font-size: var(--fs-14);
  text-align: center;
  color: var(--ink-2);
}
.leaf__error a {
  border-bottom: 1px solid currentColor;
  color: var(--ink);
}

.mount__caption {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: baseline;
  gap: 2px 24px;
  padding-block: 12px 14px;
  font-family: var(--font-text);
  font-size: var(--fs-14);
  letter-spacing: 0.14em;
}
.mount__caption .latin {
  font-style: italic;
  font-size: 1rem;
  letter-spacing: 0.02em;
  color: var(--ink-2);
}

/* ── 取色点：空心圈，圈里看得见画上的原色 ── */
.mark {
  position: absolute;
  border-radius: 50%;
  width: 36px;
  height: 36px;
  margin: -18px 0 0 -18px;
  border: 2px solid var(--paper-bright);
  box-shadow:
    0 0 0 1px rgb(26 25 23 / 0.7),
    inset 0 0 0 1px rgb(26 25 23 / 0.7);
  pointer-events: none;
  transition:
    left 0.8s var(--ease),
    top 0.8s var(--ease);
  animation: land 0.7s var(--ease) both;
}
.mark::after {
  content: '';
  position: absolute;
  inset: -9px;
  border: 1px solid var(--paper-bright);
  border-radius: 50%;
  animation: ripple 2.8s ease-out infinite;
}
.mark__tag {
  position: absolute;
  left: calc(100% + 14px);
  top: 50%;
  transform: translateY(-50%);
  padding: 5px 12px;
  background: var(--paper-bright);
  box-shadow: 0 0 0 1px rgb(26 25 23 / 0.2);
  font-family: var(--font-display);
  font-weight: 600;
  font-size: var(--fs-14);
  letter-spacing: 0.14em;
  line-height: 1.5;
  /* 宽度按内容取；放不下时只在“节气名 ·”与“色名”之间折行，最宽不超过取色点到画边的距离 */
  width: max-content;
  max-width: calc((100 - var(--x, 50)) * 1cqw - var(--tag-off, 36px));
}
.mark__tag > span {
  white-space: nowrap;
}
.mark--left .mark__tag {
  left: auto;
  right: calc(100% + 14px);
  max-width: calc(var(--x, 50) * 1cqw - var(--tag-off, 36px));
}

@keyframes land {
  from {
    opacity: 0;
    scale: 1.8;
  }
  to {
    opacity: 1;
    scale: 1;
  }
}
@keyframes ripple {
  0% {
    opacity: 0.9;
    transform: scale(0.8);
  }
  70%,
  100% {
    opacity: 0;
    transform: scale(1.7);
  }
}

/* ── 物候标注 ── */
.dot {
  position: absolute;
  width: 26px;
  height: 26px;
  margin: -13px 0 0 -13px;
  padding: 0;
  border-radius: 50%;
  background: rgb(26 25 23 / 0.78);
  color: var(--paper-bright);
  border: 1.5px solid var(--paper-bright);
  font-size: var(--fs-12);
  line-height: 1;
  cursor: pointer;
  display: grid;
  place-items: center;
  transition: scale 0.25s var(--ease), background 0.25s;
}
/* 点击区比圆点大，手机上好按 */
.dot::before {
  content: '';
  position: absolute;
  inset: -9px;
}
.dot:hover,
.dot.is-on {
  scale: 1.2;
  background: var(--c-deep);
  z-index: 2;
}
.dot:focus-visible {
  outline: 2px solid var(--paper-bright);
  outline-offset: 3px;
}
.dot__tag {
  position: absolute;
  left: calc(100% + 8px);
  top: 50%;
  transform: translateY(-50%);
  padding: 3px 9px;
  background: var(--paper-bright);
  color: var(--ink);
  box-shadow: 0 0 0 1px rgb(26 25 23 / 0.2);
  font-family: var(--font-display);
  font-weight: 600;
  letter-spacing: 0.12em;
  white-space: nowrap;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s;
}
.dot--left .dot__tag {
  left: auto;
  right: calc(100% + 8px);
}
.dot:hover .dot__tag,
.dot.is-on .dot__tag,
.dot:focus-visible .dot__tag {
  opacity: 1;
}

.legend {
  display: grid;
  gap: 2px;
  padding-block: 0 var(--sp-2);
  border-top: 1px solid var(--line);
  margin-top: 0;
}
.legend button {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 2px 12px;
  width: 100%;
  padding: 8px 4px;
  text-align: left;
  font-size: var(--fs-14);
  line-height: 1.7;
  letter-spacing: 0.06em;
  cursor: pointer;
  transition: background 0.2s;
}
.legend button:hover,
.legend button.is-on {
  background: color-mix(in srgb, var(--c-deep) 8%, transparent);
}
.legend b {
  flex: 0 0 20px;
  height: 20px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: var(--ink);
  color: var(--paper-bright);
  font-size: 0.75rem;
  font-weight: 400;
}
.legend__what {
  font-family: var(--font-display);
  font-weight: 600;
  letter-spacing: 0.12em;
}
.legend__note {
  flex: 1 1 14em;
  color: var(--ink-2);
}
.legend__go {
  margin-left: auto;
  color: var(--c-deep);
  letter-spacing: 0.1em;
  white-space: nowrap;
}

/* ── 画上取色 ── */
.leaf.can-pick {
  cursor: crosshair;
}
/* 色块悬停时盖在画上的遮罩：没用到这种颜色的地方蒙一层纸色 */
.leaf__mask {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.35s var(--ease);
}
.leaf__mask.is-on {
  opacity: 1;
}
/* 跟着鼠标走的时候不要过渡，否则圈总是慢半拍；标签也收起来，免得挡住要看的地方 */
.mark.is-live {
  transition: none;
  animation: none;
}
.mark.is-live .mark__tag,
.mark.is-live::after {
  display: none;
}
.mark.is-quiet {
  opacity: 0;
  transition: opacity 0.3s;
}

/* ── 右栏：画中设色与寻色 ── */
.found__leaf {
  font-size: var(--fs-14);
  letter-spacing: 0.2em;
  color: var(--ink-2);
}
.found__leaf span {
  margin-left: 1em;
  letter-spacing: 0.14em;
}
.found__title {
  margin-top: 10px;
  font-family: var(--font-display);
  font-weight: 900;
  font-size: clamp(var(--fs-20), 2.4vw, var(--fs-28));
  line-height: 1.35;
  letter-spacing: 0.06em;
}
.found__verdict {
  margin-top: 12px;
  font-family: var(--font-kai);
  font-size: 1.125rem;
  line-height: 1.7;
}

/* 色带：每一块的宽度按所占比例，最窄也留得出点按的地方 */
.tone {
  margin-top: var(--sp-3);
}
.tone__row {
  display: flex;
  align-items: stretch;
  gap: 10px;
}
.swatches {
  flex: 1 1 auto;
  display: flex;
  min-width: 0;
  height: 64px;
  box-shadow: 0 0 0 1px var(--line);
}
.swatches li {
  flex-basis: 0;
  min-width: 26px;
}
.swatches button {
  position: relative;
  display: flex;
  align-items: flex-end;
  width: 100%;
  height: 100%;
  padding: 6px 7px;
  cursor: pointer;
  transition:
    transform 0.25s var(--ease),
    box-shadow 0.25s;
}
.swatches button:hover,
.swatches button.is-on {
  z-index: 1;
  transform: translateY(-6px);
  box-shadow: 0 10px 18px -10px rgb(43 42 40 / 0.7);
}
.swatches button:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
}
.swatches .latin {
  font-size: var(--fs-12);
  letter-spacing: 0.04em;
}
.tone__term {
  flex: 0 0 auto;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  padding: 6px 10px;
  font-family: var(--font-display);
  font-weight: 600;
  font-size: var(--fs-14);
  letter-spacing: 0.12em;
  line-height: 1.4;
}
.tone__term span {
  font-family: var(--font-text);
  font-weight: 400;
  font-size: var(--fs-12);
  opacity: 0.85;
}
.tone__cap {
  margin-top: 10px;
  min-height: 3.6em;
  font-size: var(--fs-12);
  line-height: 1.8;
  letter-spacing: 0.04em;
  color: var(--ink-2);
}

/* 在画上寻色 */
.pick {
  margin-top: var(--sp-4);
  padding-top: var(--sp-3);
  border-top: 1px solid var(--line);
}
.pick__title {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: var(--fs-20);
  letter-spacing: 0.12em;
}
.pick__hint {
  margin-top: 6px;
  font-size: var(--fs-12);
  line-height: 1.8;
  color: var(--ink-2);
}
.pick__proof {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  align-items: stretch;
  gap: 18px;
  margin-top: var(--sp-3);
}
.loupe {
  position: relative;
  width: 132px;
  aspect-ratio: 1;
  border-radius: 50%;
  background-color: #e8e0d0;
  background-repeat: no-repeat;
  box-shadow:
    0 0 0 1px var(--ink),
    0 0 0 6px var(--paper-bright),
    0 0 0 7px var(--line),
    0 18px 30px -18px rgb(43 42 40 / 0.6);
}
/* 圆心的小圈，大小约等于实际取平均色的那一小块 */
.loupe i {
  position: absolute;
  inset: 50% auto auto 50%;
  width: var(--dot, 13.5%);
  aspect-ratio: 1;
  transform: translate(-50%, -50%);
  border: 1.5px solid var(--paper-bright);
  border-radius: 50%;
  box-shadow:
    0 0 0 1px rgb(26 25 23 / 0.65),
    inset 0 0 0 1px rgb(26 25 23 / 0.5);
}

.pair {
  display: grid;
  grid-template-rows: 1fr 1fr;
}
.pair div {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 2px;
  padding: 10px 16px;
  transition: background 0.3s var(--ease);
}
.pair dt {
  font-size: var(--fs-12);
  letter-spacing: 0.12em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.pair dd {
  font-size: 1.25rem;
  letter-spacing: 0.08em;
  line-height: 1.2;
}

.found__de {
  display: flex;
  align-items: center;
  gap: 0.6em;
  margin-top: 14px;
  font-size: var(--fs-14);
  letter-spacing: 0.1em;
}
.found__de .latin {
  font-size: 1.125rem;
  letter-spacing: 0.04em;
}
.found__de i {
  flex: 0 0 28px;
  height: 1px;
  background: currentColor;
}
.pick__near {
  margin-top: 6px;
  font-size: var(--fs-14);
  line-height: 1.8;
}
.pick__near .link {
  color: var(--c-deep);
}
.pick__reset {
  margin-top: 6px;
  font-size: var(--fs-14);
  color: var(--c-deep);
  cursor: pointer;
}

.found__credit {
  margin-top: var(--sp-4);
  font-size: var(--fs-12);
  line-height: 1.9;
  color: var(--ink-2);
}
.found__link {
  display: inline-block;
  margin-top: 10px;
  font-size: var(--fs-14);
  color: var(--c-deep);
}

.plate__note {
  max-width: 52em;
  margin-top: clamp(40px, 5vw, 64px);
  padding-top: var(--sp-2);
  border-top: 1px solid var(--line);
  font-size: var(--fs-12);
  line-height: 1.9;
  color: var(--ink-2);
}

@media (prefers-reduced-motion: reduce) {
  .swatches button,
  .leaf__mask {
    transition: none;
  }
  .swatches button:hover,
  .swatches button.is-on {
    transform: none;
  }
}

/* 中等宽度：画在上，说明在下排成两栏（左：设色；右：寻色） */
@media (max-width: 1000px) {
  .plate__grid {
    flex-direction: column;
    align-items: stretch;
    row-gap: var(--sp-6);
  }
  .plate__grid > .mount,
  .plate__grid > :last-child {
    flex: none;
  }
  .found {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    column-gap: var(--sp-6);
    align-items: start;
  }
  .found > * {
    grid-column: 1;
  }
  .found .pick {
    grid-column: 2;
    grid-row: 1 / span 3;
    margin-top: 0;
    padding-top: 0;
    border-top: 0;
  }
}

@media (max-width: 860px) {
  .plate__head {
    flex-direction: column;
    align-items: stretch;
    row-gap: var(--sp-3);
    margin-bottom: var(--sp-6);
  }
  .plate__head > :first-child,
  .plate__head > :last-child {
    flex: none;
  }
}

/* 手机：全部单栏 */
@media (max-width: 760px) {
  .found {
    display: block;
  }
  .found .pick {
    margin-top: var(--sp-4);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  .mount__caption .latin {
    font-size: var(--fs-14);
  }
  .mark {
    --tag-off: 28px;
    width: 30px;
    height: 30px;
    margin: -15px 0 0 -15px;
  }
  .mark__tag {
    left: calc(100% + 10px);
    padding: 3px 8px;
    font-size: var(--fs-12);
  }
  .mark--left .mark__tag {
    right: calc(100% + 10px);
  }
}

@media (max-width: 480px) {
  .loupe {
    width: 108px;
  }
  .pick__proof {
    gap: 14px;
  }
  .pair div {
    padding: 8px 12px;
  }
  .pair dd {
    font-size: 1.125rem;
  }
  .swatches {
    height: 54px;
  }
}
</style>
