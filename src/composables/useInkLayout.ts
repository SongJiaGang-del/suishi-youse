import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'
import type { Ink, Piece } from '../data/ink'

export interface Box {
  x: number
  y: number
  w: number
  h: number
}
export interface PlacedPiece extends Box {
  file: string
  /** 压在主画上时，底下垫一层雾 */
  mist?: boolean
  /** 是第几候的景物；远景没有 */
  pentad?: number
}
export interface InkLayout {
  /** 主画，相对 .hero，像素 */
  main: Box
  /** 三候的景物与远景 */
  pieces: PlacedPiece[]
  /** 引线：从那一候的文字下面，到它的景物 */
  leads: { pentad: number; x: number; y: number; h: number }[]
  /** 鼠标移上去会牵出引线的地方：景物所在的框 */
  hits: (Box & { pentad: number })[]
  /** 主画里画着的那一候 */
  mainPentad?: number
  /** 垫在竖排文字下面的雾 */
  mist?: { x: number; w: number; h: number }
}

/** 相对某个祖先的位置。用 offset 而不用 getBoundingClientRect：入场动画的位移不算进来 */
function offsetIn(el: HTMLElement, root: HTMLElement) {
  let x = 0
  let y = 0
  for (let e: HTMLElement | null = el; e && e !== root; e = e.offsetParent as HTMLElement | null) {
    x += e.offsetLeft
    y += e.offsetTop
  }
  return { x, y, w: el.offsetWidth, h: el.offsetHeight }
}

/** 栏里文字的底边（栏本身比文字长） */
function textBottom(el: HTMLElement, root: HTMLElement) {
  const r = document.createRange()
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)
  let bottom = 0
  while (walker.nextNode()) {
    if (!walker.currentNode.nodeValue?.trim()) continue
    r.selectNodeContents(walker.currentNode)
    for (const q of r.getClientRects()) bottom = Math.max(bottom, q.bottom)
  }
  return bottom - root.getBoundingClientRect().top
}

const round = (b: Box): Box => ({ x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.w), h: Math.round(b.h) })

/**
 * 首屏墨影的排法（宽屏）。
 * 主画贴着首屏底边，左边让开色卡，右边不越过竖排栏，不碰节气名；画里有某一候的，左右挪到让那一处
 * 正好在那一候的栏下面；没有的，放在色卡和竖排栏之间的空当里，空当窄就放矮些、伸到竖排栏下面。
 * 冬至那样顶天立地的立幅也放在那段空当里，不够就缩小、往左挪，让色卡压住左下角。
 * 三候的景物挂在各自的栏下面，高低错开，引线都是直的。
 * 色卡和竖排栏挨着的时候（1001–1180px）放不开，三候的景物改成小图，直接摆在各自那一栏的字下面。
 * 1000px 以下是手机版式，由样式决定，这里返回 null。
 */
export function useInkLayout(hero: Ref<HTMLElement | null>, ink: Ink | undefined) {
  const layout = ref<InkLayout | null>(null)
  if (!ink) return layout
  const narrow = window.matchMedia('(max-width: 1000px)')

  function measure() {
    const root = hero.value
    const chip = root?.querySelector<HTMLElement>('.chip')
    const cols = root?.querySelector<HTMLElement>('.hero__cols')
    if (!root || !chip || !cols || !ink || narrow.matches) {
      layout.value = null
      return
    }
    const H = root.offsetHeight
    const c = offsetIn(chip, root)
    const k = offsetIn(cols, root)
    const left = c.x + c.w
    const right = k.x + k.w
    const foot = k.y + k.h
    const gap = k.x - left
    const roomy = gap >= 120
    const pent = [...root.querySelectorAll<HTMLElement>('.col--pentad')].map((el) => {
      const p = offsetIn(el, root)
      return { cx: p.x + p.w / 2, bottom: textBottom(el, root) }
    })
    const pieces: PlacedPiece[] = []
    const leads: InkLayout['leads'] = []
    const hits: InkLayout['hits'] = []
    let mainPentad: number | undefined
    const lead = (i: number, end: number) => {
      const y = pent[i].bottom + 14
      if (end - 6 - y > 16) leads.push({ pentad: i, x: Math.round(pent[i].cx), y: Math.round(y), h: Math.round(end - 6 - y) })
    }

    /* 主画 */
    const scale = Math.min(1.25, Math.max(0.62, Math.min(H / 1080, (right - left) / 900)))
    const ratio = ink.w / ink.h
    const [a, b] = ink.inner
    let w = Math.min(ink.tall * H * ratio, (right - left) / (b - a))
    let x = left - a * w
    if (ink.mark && roomy) {
      const { cx } = pent[ink.mark.pentad]
      // 不挤到色卡，不越过竖排栏，也不高过给别的候留的位置
      const tallest = ((1 - ink.mark.at) * (H - foot)) / (1 - ink.mark.y)
      w = Math.min(w, (cx - left) / (ink.mark.x - a), (right - cx) / (b - ink.mark.x), ink.mark.at ? tallest * ratio : Infinity)
      x = cx - ink.mark.x * w
      const my = H - (1 - ink.mark.y) * (w / ratio)
      lead(ink.mark.pentad, my)
      // 画里只记了一个点，没有景物的框，就取这一点周围一块
      const s = 150 * scale
      hits.push({ pentad: ink.mark.pentad, ...round({ x: cx - s / 2, y: my - s * 0.15, w: s, h: s }) })
      mainPentad = ink.mark.pentad
    } else if (ink.tuck) {
      if (gap >= (b - a) * w * 0.85) x = left + gap / 2 - ((a + b) / 2) * w
      else {
        w *= 0.85
        x = left - ink.tuck.under * w
      }
    } else if (ink.span) {
      // 两种摆法取大的：高的放进空当里；矮的伸到竖排栏下面去，但不高过栏脚
      const tall = Math.min(ink.tall * H * ratio, (gap - 24) / (b - a))
      const low = Math.min(ink.tall * H * ratio, (H - foot - 16) * ratio, (ink.span * (right - left)) / (b - a))
      w = Math.max(tall, low)
      x = left + Math.max(0, gap - (b - a) * w) / 2 - a * w
    }
    const main = round({ x, y: H - w / ratio, w, h: w / ratio })
    main.y = H - main.h

    /* 三候的景物 */
    const place = (p: Piece, box: Box, pentad?: number) => {
      pieces.push({ file: p.file, pentad, ...round(box) })
      if (pentad !== undefined) hits.push({ pentad, ...round(box) })
    }
    ink.motifs.forEach((m, i) => {
      const r = m.h / m.w
      if (!roomy) {
        const s = Math.min(58, 58 / r)
        place(m, { x: pent[i].cx - s / 2, y: pent[i].bottom + 12, w: s, h: s * r }, i)
        return
      }
      if (ink.mark?.pentad === i) return
      let s = m.size * scale
      let my = foot + m.at * (H - foot)
      if (ink.span) {
        // 比它低的候，引线要从旁边过去：那一侧不伸到线上。竖排栏的栏距不随屏幕变，大屏上靠这个收住
        pent.forEach((p, j) => {
          const depth = ink.mark?.pentad === j ? ink.mark.at : ink.motifs[j].at
          const d = p.cx - pent[i].cx
          if (depth > m.at) s = Math.min(s, (Math.abs(d) - 5) / (d < 0 ? m.mark.x : 1 - m.mark.x))
        })
        // 矮屏上最低的那件不伸出底边
        my = Math.min(my, H - 12 - (1 - m.mark.y) * s * r)
      }
      place(m, { x: pent[i].cx - m.mark.x * s, y: my - m.mark.y * s * r, w: s, h: s * r }, i)
      const p = pieces[pieces.length - 1]
      p.mist = m.mist ?? (ink.span ? p.x < main.x + b * main.w && p.y + p.h > main.y : undefined)
      lead(i, my)
    })
    for (const f of roomy ? (ink.far ?? []) : []) {
      if (gap < (f.gap ?? 0)) continue
      const s = f.size * scale
      const h = (s * f.h) / f.w
      const cx = typeof f.x === 'number' ? left + f.x * (right - left) : right - f.x.right * scale
      place(f, { x: cx - s / 2, y: f.y * H - h / 2, w: s, h })
    }

    layout.value = {
      main,
      pieces,
      leads,
      hits,
      mainPentad,
      mist: ink.tuck && main.x + main.w > k.x ? { x: k.x, w: k.w, h: foot } : undefined,
    }
  }

  let ro: ResizeObserver | undefined
  onMounted(() => {
    measure()
    ro = new ResizeObserver(measure)
    if (hero.value) {
      ro.observe(hero.value)
      const cols = hero.value.querySelector('.hero__cols')
      if (cols) ro.observe(cols) // 字体换上来以后栏宽会变
    }
    document.fonts?.ready.then(measure)
  })
  onBeforeUnmount(() => ro?.disconnect())
  return layout
}
