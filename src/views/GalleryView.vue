<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useTerm } from '../composables/useTerm'
import {
  HOLDER,
  LICENSE,
  paintingImage,
  paintingLabel,
  paintingOfPlate,
  paintingPage,
  PLATES,
  type Painting,
  type Plate,
} from '../data/paintings'
import { SEASONS, TERMS, type SeasonKey, type Term } from '../data/terms'
import { edgeOf, isLight } from '../utils/color'

/**
 * 画卷页：二十四个节气配的二十四幅古画放在一起看。
 * 版面是瀑布流：按屏宽分成 1–3 列，每幅画按原图比例排，谁那一列短就放到谁那一列；
 * 可以按季节筛选；点任意一幅打开大图，←/→ 翻看，Esc 关闭。
 */
const { backToToday } = useTerm()
backToToday()

interface Item {
  plate: Plate
  painting: Painting
  term: Term
  hex: string
  edge: string
}

const items: Item[] = PLATES.map((plate) => {
  const term = TERMS[plate.term - 1]
  const hex = term.color.hex
  return {
    plate,
    painting: paintingOfPlate(plate),
    term,
    hex,
    edge: isLight(hex) ? edgeOf(hex) : 'transparent',
  }
}).sort((a, b) => a.term.index - b.term.index)

/* ── 季节筛选 ── */
type SeasonFilter = 'all' | SeasonKey
const seasonOptions: { key: SeasonFilter; label: string }[] = [
  { key: 'all', label: '全部' },
  ...SEASONS.map((s) => ({ key: s.key, label: s.char })),
]
const season = ref<SeasonFilter>('all')
const visible = computed(() => (season.value === 'all' ? items : items.filter((i) => i.term.season === season.value)))

/* ── 瀑布流：列数随屏宽变，每幅画放进当前最短的那一列 ── */
const cols = ref(3)
function updateCols() {
  const w = window.innerWidth
  cols.value = w <= 600 ? 1 : w <= 1000 ? 2 : 3
}
updateCols()
/** 图片下面的说明大约折合多少个“图宽”的高度，用来估算每列的长短 */
const CAPTION = 0.42
const columns = computed(() => {
  const out = Array.from({ length: cols.value }, () => ({ h: 0, items: [] as Item[] }))
  for (const it of visible.value) {
    const shortest = out.reduce((a, b) => (b.h < a.h ? b : a))
    shortest.items.push(it)
    shortest.h += it.painting.h / it.painting.w + CAPTION
  }
  return out
})

/* ── 大图浏览 ── */
const openIndex = ref<number | null>(null)
const current = computed(() => (openIndex.value === null ? null : visible.value[openIndex.value]))
const closeBtn = ref<HTMLButtonElement>()
let opener: HTMLElement | null = null

function open(it: Item, e: Event) {
  opener = e.currentTarget as HTMLElement
  openIndex.value = visible.value.indexOf(it)
}
function close() {
  openIndex.value = null
}
function step(d: number) {
  if (openIndex.value === null) return
  const n = visible.value.length
  openIndex.value = (openIndex.value + d + n) % n
}
function onKey(e: KeyboardEvent) {
  if (openIndex.value === null) return
  if (e.key === 'Escape') close()
  else if (e.key === 'ArrowLeft') step(-1)
  else if (e.key === 'ArrowRight') step(1)
  else return
  e.preventDefault()
}

// 打开时：页面不滚、后面的内容不可聚焦，焦点交给关闭按钮；关上时还给点开它的那幅画
watch(openIndex, async (now, before) => {
  const app = document.getElementById('app')
  if (now !== null && before === null) {
    document.documentElement.style.overflow = 'hidden'
    app?.setAttribute('inert', '')
    await nextTick()
    closeBtn.value?.focus()
  } else if (now === null && before !== null) {
    document.documentElement.style.overflow = ''
    app?.removeAttribute('inert')
    opener?.focus()
  }
})

onMounted(() => {
  window.addEventListener('resize', updateCols)
  document.addEventListener('keydown', onKey)
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', updateCols)
  document.removeEventListener('keydown', onKey)
  if (openIndex.value !== null) {
    document.documentElement.style.overflow = ''
    document.getElementById('app')?.removeAttribute('inert')
  }
})

/* ── 统计：朝代与画幅 ── */
const DYNASTY_ORDER = ['北宋', '南宋', '宋', '金', '元', '明', '清']
const dynasties = (() => {
  const count = new Map<string, number>()
  for (const it of items) count.set(it.painting.dynasty, (count.get(it.painting.dynasty) ?? 0) + 1)
  const rank = (d: string) => (DYNASTY_ORDER.includes(d) ? DYNASTY_ORDER.indexOf(d) : 99)
  return [...count.entries()].map(([name, n]) => ({ name, n })).sort((a, b) => rank(a.name) - rank(b.name))
})()
const artistCount = new Set(items.map((i) => i.painting.artist)).size
const albumCount = items.filter((i) => i.painting.format === '册页').length
const scrollCount = items.length - albumCount
</script>

<template>
  <article class="gal" aria-labelledby="gal-title">
    <header class="wrap gal__head">
      <p class="gal__eyebrow">画卷</p>
      <h1 id="gal-title" class="gal__title">二十四幅古画</h1>
      <p class="lede">
        每个节气配一幅题材对得上的古画：画的是这个节气的花木、物候或景致。点任意一幅看大图和配画的理由，用 ← → 键翻看。
      </p>
    </header>

    <div class="wrap">
      <div class="tools">
        <div class="tools__group" role="group" aria-label="按季节筛选">
          <button
            v-for="o in seasonOptions"
            :key="o.key"
            type="button"
            :aria-pressed="season === o.key"
            @click="season = o.key"
          >
            {{ o.label }}
          </button>
        </div>
        <p class="tools__count" role="status">
          共 <span class="latin">{{ visible.length }}</span> 幅
        </p>
      </div>

      <!-- 瀑布流：外层横排 N 列，每列里竖排 -->
      <div class="masonry">
        <ul v-for="(col, c) in columns" :key="`${cols}-${c}`" class="masonry__col">
          <li v-for="(it, i) in col.items" :key="it.term.index" v-reveal="i * 60" class="work">
            <button
              type="button"
              class="work__btn"
              :aria-label="`看大图：${it.term.name}，${paintingLabel(it.painting)}`"
              @click="open(it, $event)"
            >
              <span class="work__frame" :style="{ aspectRatio: `${it.painting.w} / ${it.painting.h}` }">
                <img
                  :src="paintingImage(it.painting)"
                  :width="it.painting.w"
                  :height="it.painting.h"
                  :alt="`${it.painting.artist}《${it.painting.name}》`"
                  loading="lazy"
                  decoding="async"
                />
              </span>
            </button>
            <div class="work__caption">
              <p class="work__term">
                <i :style="{ background: it.hex, '--edge': it.edge }" aria-hidden="true"></i>
                <RouterLink :to="{ name: 'term', params: { slug: it.term.slug } }">{{ it.term.name }}</RouterLink>
                <span>{{ it.term.color.name }}</span>
              </p>
              <h2 class="work__title">{{ it.painting.name }}</h2>
              <p class="work__meta">{{ it.painting.dynasty }} · {{ it.painting.artist }} · {{ it.painting.medium }}</p>
            </div>
          </li>
        </ul>
      </div>
    </div>

    <section class="stats section" aria-labelledby="stats-title">
      <div class="wrap">
        <header class="stats__head">
          <h2 id="stats-title" v-reveal class="section-title">画从哪里来</h2>
          <p v-reveal="80" class="lede">
            二十四幅画都来自{{ HOLDER }}的开放藏品，图像为 <span class="latin">{{ LICENSE }}</span>，可以自由使用。配画只看题材，不看颜色；画里物候那一块用了哪几种颜色，在每个节气页的“画中设色”一段里读了出来，还可以自己在画上寻色。
          </p>
        </header>

        <div class="stats__body">
          <div v-reveal class="stat">
            <p class="stat__label">朝代</p>
            <!-- 一条横条按幅数分段：每段的 flex-grow 就是这个朝代的画有几幅 -->
            <div class="bar" role="img" :aria-label="dynasties.map((d) => `${d.name}${d.n}幅`).join('，')">
              <span v-for="d in dynasties" :key="d.name" class="bar__seg" :style="{ flexGrow: d.n }">
                <b>{{ d.name }}</b><span class="latin">{{ d.n }}</span>
              </span>
            </div>
          </div>

          <dl v-reveal="80" class="nums">
            <div>
              <dt>幅数</dt>
              <dd class="latin">{{ items.length }}</dd>
            </div>
            <div>
              <dt>画家</dt>
              <dd class="latin">{{ artistCount }}</dd>
            </div>
            <div>
              <dt>册页</dt>
              <dd class="latin">{{ albumCount }}</dd>
            </div>
            <div>
              <dt>立轴</dt>
              <dd class="latin">{{ scrollCount }}</dd>
            </div>
          </dl>
        </div>

        <p v-reveal class="stats__note">
          册页是一开一开装订成册的小幅画，立轴是装裱成竖幅、挂在墙上看的长画。立轴太长的几幅，网页上只截了其中一段。题名照录馆方的中文题名，没有的据英文题名意译，不一定是画上原题；完整的出处清单在
          <RouterLink class="link" :to="{ name: 'about' }">关于<span aria-hidden="true">→</span></RouterLink>
        </p>
      </div>
    </section>
  </article>

  <!-- 大图浏览：挂在 body 下，盖住整页 -->
  <Teleport to="body">
    <Transition name="lb">
      <div
        v-if="current"
        class="lb"
        role="dialog"
        aria-modal="true"
        :aria-label="`${current.term.name}：${paintingLabel(current.painting)}`"
        @click.self="close"
      >
        <div class="lb__inner">
          <figure class="lb__figure">
            <img
              :key="current.painting.acc"
              :src="paintingImage(current.painting)"
              :width="current.painting.w"
              :height="current.painting.h"
              :alt="`${current.painting.artist}《${current.painting.name}》`"
            />
          </figure>

          <div class="lb__info">
            <p class="lb__count latin">{{ (openIndex ?? 0) + 1 }} / {{ visible.length }}</p>
            <p class="lb__term">
              <i :style="{ background: current.hex, '--edge': current.edge }" aria-hidden="true"></i>
              {{ current.term.name }} · {{ current.term.color.name }}
            </p>
            <h2 class="lb__title">{{ paintingLabel(current.painting) }}</h2>
            <p class="lb__meta">
              {{ current.painting.dynasty }} · {{ current.painting.date }} · {{ current.painting.format }} ·
              {{ current.painting.medium }}
            </p>
            <p class="lb__sub latin">{{ current.painting.subtitle }}</p>
            <p class="lb__why">{{ current.plate.why }}</p>
            <div class="lb__pick">
              <p>画中设色：{{ current.plate.paletteOf }}</p>
              <ul class="lb__tones" :aria-label="`画中设色：${current.plate.paletteOf}`">
                <li
                  v-for="s in current.plate.palette"
                  :key="s.hex"
                  :style="{ flexGrow: s.share, background: s.hex }"
                  :title="`${s.hex}，约占 ${s.share}%`"
                >
                  <span class="sr-only">{{ s.hex }}，约占 {{ s.share }}%</span>
                </li>
              </ul>
            </div>
            <p class="lb__links">
              <RouterLink class="link" :to="{ name: 'term', params: { slug: current.term.slug } }" @click="close">
                进入{{ current.term.name }}<span aria-hidden="true">→</span>
              </RouterLink>
              <a class="link" :href="paintingPage(current.painting)" target="_blank" rel="noopener">馆方藏品页（新窗口）</a>
            </p>
          </div>
        </div>

        <div class="lb__bar">
          <button type="button" class="lb__btn" aria-label="上一幅" @click="step(-1)">← 上一幅</button>
          <button ref="closeBtn" type="button" class="lb__btn" @click="close">关闭</button>
          <button type="button" class="lb__btn" aria-label="下一幅" @click="step(1)">下一幅 →</button>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.gal__head {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding-block: 168px var(--sp-6);
}
.gal__eyebrow {
  font-family: var(--font-display);
  font-weight: 600;
  font-size: var(--fs-14);
  letter-spacing: 0.2em;
  color: var(--ink-2);
}
.gal__title {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: clamp(2.75rem, 7vw, 5.5rem);
  line-height: 1.15;
  letter-spacing: 0.06em;
}

/* ── 筛选（与色谱页同一套样式） ── */
.tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-2) var(--sp-4);
  padding-block: var(--sp-2);
  border-block: 1px solid var(--ink);
}
.tools__group {
  display: flex;
}
.tools__group button {
  min-width: 3.25em;
  min-height: 44px;
  padding: 0 14px;
  border: 1px solid var(--line);
  margin-left: -1px;
  font-family: var(--font-display);
  font-weight: 600;
  font-size: var(--fs-14);
  letter-spacing: 0.12em;
  transition:
    background 0.25s,
    color 0.25s;
}
.tools__group button:first-child {
  margin-left: 0;
}
.tools__group button:hover {
  background: var(--paper-bright);
}
.tools__group button[aria-pressed='true'] {
  position: relative;
  z-index: 1;
  background: var(--ink);
  border-color: var(--ink);
  color: var(--paper);
}
.tools__count {
  margin-left: auto;
  font-size: var(--fs-14);
  letter-spacing: 0.08em;
  color: var(--ink-2);
}

/* ── 瀑布流：外层横向 flex 分列，每列内部纵向 flex ── */
.masonry {
  display: flex;
  align-items: flex-start;
  gap: clamp(20px, 3vw, 40px);
  padding-block: var(--sp-6) clamp(72px, 11vw, 152px);
}
.masonry__col {
  flex: 1 1 0;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: clamp(36px, 4vw, 56px);
}

.work__btn {
  display: block;
  width: 100%;
  text-align: left;
}
.work__btn:focus-visible {
  outline-offset: 6px;
}
.work__frame {
  display: block;
  overflow: hidden;
  background: var(--paper-bright);
  box-shadow: 0 0 0 1px var(--line);
}
.work__frame img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.9s var(--ease);
}
@media (hover: hover) {
  .work__btn:hover img {
    transform: scale(1.04);
  }
}

.work__caption {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-top: 14px;
}
.work__term {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: var(--fs-14);
  letter-spacing: 0.12em;
  color: var(--ink-2);
}
.work__term i {
  flex: none;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  box-shadow: inset 0 0 0 1px var(--edge);
}
.work__term a {
  font-family: var(--font-display);
  font-weight: 600;
  color: var(--ink);
  border-bottom: 1px solid transparent;
  transition: border-color 0.25s;
}
.work__term a:hover {
  border-color: currentColor;
}
.work__title {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: var(--fs-20);
  letter-spacing: 0.1em;
}
.work__meta {
  font-size: var(--fs-14);
  letter-spacing: 0.06em;
  color: var(--ink-2);
}

/* ── 画从哪里来 ── */
.stats {
  background: var(--paper-bright);
  border-top: 1px solid var(--line);
}
.stats__head {
  --gap: clamp(32px, 6vw, 96px);
  display: flex;
  align-items: flex-end;
  column-gap: var(--gap);
  row-gap: var(--sp-3);
  margin-bottom: var(--sp-8);
}
.stats__head > * {
  min-width: 0;
}
.stats__head > :first-child {
  flex: 0 1 calc((100% - var(--gap)) * 5 / 12);
}
.stats__head > :last-child {
  flex: 0 1 calc((100% - var(--gap)) * 7 / 12);
  max-width: 34em;
}

.stats__body {
  display: flex;
  align-items: flex-end;
  gap: var(--sp-6) clamp(32px, 6vw, 96px);
}
.stat {
  flex: 7 1 0;
  min-width: 0;
}
.stat__label {
  font-size: var(--fs-14);
  letter-spacing: 0.2em;
  color: var(--ink-2);
}
.bar {
  display: flex;
  gap: 4px;
  margin-top: var(--sp-2);
}
.bar__seg {
  flex-basis: 0;
  min-width: 4.5em;
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  padding: 14px 14px 12px;
  background: var(--c-block);
  color: var(--on-c);
  font-family: var(--font-display);
}
.bar__seg + .bar__seg {
  background: color-mix(in srgb, var(--c-block) 55%, var(--paper-bright));
  color: var(--ink);
}
.bar__seg + .bar__seg + .bar__seg {
  background: color-mix(in srgb, var(--c-block) 30%, var(--paper-bright));
}
.bar__seg + .bar__seg + .bar__seg + .bar__seg {
  background: var(--paper);
  box-shadow: inset 0 0 0 1px var(--line);
}
.bar__seg b {
  font-weight: 900;
  font-size: var(--fs-20);
  letter-spacing: 0.1em;
}
.bar__seg .latin {
  font-size: var(--fs-20);
}

.nums {
  flex: 5 1 0;
  min-width: 0;
  display: flex;
  border-top: 1px solid var(--ink);
}
.nums div {
  flex: 1 1 0;
  padding-top: var(--sp-2);
}
.nums div + div {
  padding-left: var(--sp-2);
  border-left: 1px solid var(--line);
}
.nums dt {
  font-size: var(--fs-14);
  letter-spacing: 0.2em;
  color: var(--ink-2);
}
.nums dd {
  margin: 0;
  font-size: clamp(2rem, 4vw, 3rem);
  line-height: 1.2;
}

.stats__note {
  max-width: 46em;
  margin-top: var(--sp-6);
  font-size: var(--fs-14);
  line-height: 1.9;
  color: var(--ink-2);
}
.stats__note .link {
  margin-left: 0.3em;
  color: var(--ink);
}

/* ── 大图浏览 ── */
.lb {
  position: fixed;
  inset: 0;
  z-index: 300;
  display: flex;
  flex-direction: column;
  background: rgb(26 25 23 / 0.94);
  color: var(--paper);
}
.lb__inner {
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  align-items: center;
  gap: clamp(24px, 4vw, 56px);
  padding: clamp(20px, 4vw, 56px) clamp(20px, 4vw, 56px) 0;
}
.lb__figure {
  flex: 1 1 0;
  min-width: 0;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.lb__figure img {
  max-width: 100%;
  max-height: 100%;
  width: auto;
  height: auto;
  object-fit: contain;
  box-shadow: 0 30px 60px -30px rgb(0 0 0 / 0.8);
  animation: lb-in 0.5s var(--ease);
}
@keyframes lb-in {
  from {
    opacity: 0;
    transform: scale(0.97);
  }
}
.lb__info {
  flex: 0 0 min(380px, 34%);
  max-height: 100%;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 10px;
  line-height: 1.85;
}
.lb__count {
  font-size: var(--fs-14);
  letter-spacing: 0.1em;
  color: rgb(245 240 230 / 0.6);
}
.lb__term {
  display: flex;
  align-items: center;
  gap: 10px;
  font-family: var(--font-display);
  font-weight: 600;
  letter-spacing: 0.16em;
}
.lb__term i {
  flex: none;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  box-shadow: 0 0 0 1px rgb(245 240 230 / 0.4);
}
.lb__title {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: var(--fs-28);
  line-height: 1.4;
  letter-spacing: 0.06em;
}
.lb__meta,
.lb__sub {
  font-size: var(--fs-14);
  letter-spacing: 0.06em;
  color: rgb(245 240 230 / 0.7);
}
.lb__why {
  margin-top: 6px;
}
.lb__pick {
  font-size: var(--fs-14);
  color: rgb(245 240 230 / 0.8);
}
.lb__tones {
  display: flex;
  height: 22px;
  margin-top: 6px;
  max-width: 320px;
  box-shadow: 0 0 0 1px rgb(245 240 230 / 0.25);
}
.lb__tones li {
  flex-basis: 0;
  min-width: 14px;
}
.lb__links {
  display: flex;
  flex-wrap: wrap;
  gap: 8px var(--sp-3);
  margin-top: 6px;
  font-size: var(--fs-14);
}

.lb__bar {
  flex: none;
  display: flex;
  justify-content: center;
  gap: var(--sp-2);
  padding: var(--sp-2);
}
.lb__btn {
  min-height: 44px;
  padding: 0 18px;
  border: 1px solid rgb(245 240 230 / 0.35);
  font-family: var(--font-display);
  font-weight: 600;
  font-size: var(--fs-14);
  letter-spacing: 0.16em;
  transition:
    background 0.25s,
    color 0.25s;
}
.lb__btn:hover {
  background: var(--paper);
  color: var(--ink);
}
.lb__btn:focus-visible {
  outline: 2px solid var(--paper);
  outline-offset: 2px;
}
.lb-enter-active,
.lb-leave-active {
  transition: opacity 0.3s var(--ease);
}
.lb-enter-from,
.lb-leave-to {
  opacity: 0;
}

@media (max-width: 860px) {
  .stats__head,
  .stats__body {
    flex-direction: column;
    align-items: stretch;
  }
  .stats__head > :first-child,
  .stats__head > :last-child,
  .stat,
  .nums {
    flex: none;
  }
  .stats__head {
    margin-bottom: var(--sp-6);
  }
  /* 大图在上，说明在下，整块可以滚 */
  .lb__inner {
    flex-direction: column;
    align-items: stretch;
    overflow-y: auto;
  }
  .lb__figure {
    flex: none;
    height: auto;
  }
  .lb__figure img {
    max-height: 60vh;
  }
  .lb__info {
    flex: none;
    max-height: none;
    overflow: visible;
    padding-bottom: var(--sp-2);
  }
}

@media (max-width: 760px) {
  .gal__head {
    padding-top: 128px;
  }
  .tools__count {
    margin-left: 0;
    flex-basis: 100%;
  }
}
</style>
