<script setup lang="ts">
import { computed, ref } from 'vue'
import { useCopy } from '../composables/useCopy'
import { useInkLayout, type Box } from '../composables/useInkLayout'
import { useTerm } from '../composables/useTerm'
import { inkOf, inkUrl } from '../data/ink'
import { paintingLabel, paintingOfPlate, plateOfTerm } from '../data/paintings'
import { cnDateLabel, ORDINALS } from '../data/terms'
import { rgbLabel } from '../utils/color'
import { scrollToFar, scrollToId } from '../utils/scroll'

const { term, isToday, dayOfTerm, now } = useTerm()
const { copy } = useCopy()

/**
 * 日期分成两行：上一行是日期，下一行是“立冬第 10 天”或“前后交节”。
 * 数字和它的单位之间用不换行空格连着，窄屏只会在“2026 年”和“11 月 16 日”之间折行，
 * 不会把“11”和“月”拆在两行；区间的破折号两边用 U+2060 连住，也不会在那里折断。
 */
const NB = ' '
const WJ = '⁠'
const metaLines = computed<[string, string]>(() => {
  if (isToday.value) {
    return [
      `${now.getFullYear()}${NB}年 ${now.getMonth() + 1}${NB}月 ${now.getDate()}${NB}日`,
      `${term.value.name}第${NB}${dayOfTerm}${NB}天`,
    ]
  }
  const m = term.value.dateLabel.match(/(\d+)月(\d+)—(\d+)日/)
  return [m ? `${m[1]}${NB}月 ${m[2]}${WJ}—${WJ}${m[3]}${NB}日` : term.value.dateLabel, '前后交节']
})
const pentadLabels = ['初候', '二候', '三候']

/** 首屏墨影：主画取自页尾那幅古画，三候的景物取自三候小图。节气页以节气为 key 整页重建，所以这里取一次就够 */
const hero = ref<HTMLElement | null>(null)
const ink = inkOf(term.value)
const plate = plateOfTerm(term.value.index)
const inkFrom = ink && plate ? paintingLabel(paintingOfPlate(plate)) : ''
const layout = useInkLayout(hero, ink)
/** 鼠标正停在第几候（那一栏字，或它的景物）上：引线牵到底，别的景物退淡 */
const active = ref<number | null>(null)
/** 入场时引线先完整落一次；碰过一次以后就不再演 */
const intro = ref(true)
function point(i: number | null) {
  active.value = i
  if (i !== null) intro.value = false
}
const px = (n: number) => `${n}px`
const boxStyle = (b: Box) => ({ left: px(b.x), top: px(b.y), width: px(b.w), height: px(b.h) })
const inkStyle = computed(() => {
  if (!ink) return {}
  const l = layout.value
  return {
    '--ink-src': inkUrl(term.value.slug),
    '--band-ratio': ink.band.ratio,
    '--band-y': `${ink.band.y}%`,
    ...(l && boxStyle(l.main)),
  }
})
</script>

<template>
  <section id="top" ref="hero" class="hero pigment" :class="{ 'hero--ink': ink }" aria-labelledby="hero-title">
    <!-- 以节气为 key：切换节气时整组内容重新入场 -->
    <div :key="term.index" class="hero__inner">
      <template v-if="ink">
        <div class="ink" :class="{ 'is-placed': layout, 'is-dim': active !== null && active !== layout?.mainPentad }" :style="inkStyle" aria-hidden="true"></div>
        <template v-if="layout">
          <i
            v-if="layout.mist"
            class="mist"
            :style="{ left: px(layout.mist.x), width: px(layout.mist.w), height: px(layout.mist.h) }"
            aria-hidden="true"
          ></i>
          <div
            v-for="(p, i) in layout.pieces"
            :key="p.file"
            class="piece"
            :class="{ 'piece--mist': p.mist, 'is-dim': active !== null && active !== p.pentad }"
            :style="{ ...boxStyle(p), '--ink-src': inkUrl(p.file), '--i': i }"
            aria-hidden="true"
          ></div>
          <i
            v-for="(l, i) in layout.leads"
            :key="`lead-${l.pentad}`"
            class="lead"
            :class="{ 'lead--intro': intro, 'is-on': active === l.pentad }"
            :style="{ left: px(l.x), top: px(l.y), height: px(l.h), '--i': i }"
            aria-hidden="true"
          ></i>
          <i
            v-for="h in layout.hits"
            :key="`hit-${h.pentad}`"
            class="hit"
            :style="boxStyle(h)"
            aria-hidden="true"
            @pointerenter="point(h.pentad)"
            @pointerleave="point(null)"
          ></i>
        </template>
        <button v-if="inkFrom" class="ink-from" type="button" @click="scrollToFar('painting')">
          墨影取自{{ inkFrom }}<span class="ink-from__too">与三候小图</span><span aria-hidden="true">↓</span>
        </button>
      </template>

      <div class="hero__meta">
        <p class="hero__eyebrow">{{ isToday ? '今日节气' : '二十四节气' }}</p>
        <p class="hero__date">
          <span>{{ metaLines[0] }}</span>
          <span>{{ metaLines[1] }}</span>
        </p>
        <p class="hero__index latin" :aria-label="`二十四节气之第${ORDINALS[term.index - 1]}`">
          <span>{{ String(term.index).padStart(2, '0') }}</span><i>/ 24</i>
        </p>
      </div>

      <div class="hero__side">
        <aside class="chip" aria-label="本节气主色">
          <p class="chip__label">本节气主色</p>
          <p class="chip__name">
            {{ term.color.name }}<span class="latin">{{ term.color.pinyin }}</span>
          </p>
          <dl class="chip__values latin">
            <div>
              <dt>HEX</dt>
              <dd>{{ term.color.hex }}</dd>
            </div>
            <div>
              <dt>RGB</dt>
              <dd>{{ rgbLabel(term.color.hex) }}</dd>
            </div>
          </dl>
          <button class="chip__copy" type="button" @click="copy(term.color.hex)">复制色值</button>
        </aside>

        <div class="hero__actions">
          <button class="link" type="button" @click="scrollToId('read')">
            往下读{{ term.name }}<span aria-hidden="true">↓</span>
          </button>
          <RouterLink class="link" :to="{ name: 'home' }"><span aria-hidden="true">←</span>回到岁时轮</RouterLink>
        </div>
      </div>

      <!-- 竖排栏：自右向左读，仿古籍界栏 -->
      <div class="hero__cols">
        <p class="col col--verse">
          <span>{{ term.imagery[0] }}</span>
          <span>{{ term.imagery[1] }}</span>
        </p>
        <p
          v-for="(p, i) in term.pentads"
          :key="i"
          class="col col--pentad"
          @pointerenter="point(i)"
          @pointerleave="point(null)"
        >
          <span class="col__label">{{ pentadLabels[i] }}</span>{{ p }}
        </p>
        <p class="col col--date"><span class="col__label">交节</span>{{ cnDateLabel(term.dateLabel) }}</p>
      </div>

      <h1 id="hero-title" v-parallax="0.06" class="hero__title" :aria-label="term.name">
        <span v-for="(ch, i) in term.name" :key="i" aria-hidden="true" :style="{ '--i': i }">{{ ch }}</span>
      </h1>

      <ul class="hero__pentads-m" aria-label="三候">
        <li v-for="(p, i) in term.pentads" :key="i">
          <i v-if="ink" class="thumb" :style="{ '--ink-src': inkUrl(ink.motifs[i].file) }" aria-hidden="true"></i>
          <span>{{ pentadLabels[i] }}</span>{{ p }}
        </li>
      </ul>
    </div>
  </section>
</template>

<style scoped>
.hero {
  --title-size: min(38svh, 27vw);
  --rule: color-mix(in srgb, var(--on-c) 30%, transparent);
  position: relative;
  display: grid;
  min-height: 100svh;
  padding: 112px var(--gutter) 48px;
  background: var(--c-block);
  color: var(--on-c);
  overflow: hidden;
  /* 浅色节气的底边一条细线，和下面的宣纸分开；深色节气这条线是透明的 */
  box-shadow: inset 0 -1px 0 var(--c-edge);
}

.hero__inner {
  display: grid;
  grid-template-columns: minmax(0, 340px) 1fr auto auto;
  grid-template-rows: auto 1fr;
  grid-template-areas:
    'meta . cols title'
    'side . cols title';
  column-gap: clamp(24px, 3vw, 48px);
}

/* ── 左上：日期与序号 ── */
.hero__meta {
  grid-area: meta;
  animation: rise 0.9s var(--ease) 0.5s both;
}
.hero__eyebrow {
  font-family: var(--font-display);
  font-weight: 600;
  letter-spacing: 0.3em;
}
.hero__date {
  margin-top: 4px;
  font-size: var(--fs-14);
  letter-spacing: 0.06em;
}
.hero__date span {
  display: block;
}
/* 第二行（“立冬第 10 天”）整行不拆；第一行在窄屏下可以在“年”后折行 */
.hero__date span + span {
  white-space: nowrap;
}
.hero__index {
  margin-top: var(--sp-4);
  line-height: 1;
  white-space: nowrap;
}
.hero__index span {
  font-size: clamp(4rem, 8vw, 7.5rem);
  font-style: italic;
  letter-spacing: -0.02em;
}
.hero__index i {
  margin-left: 0.5em;
  font-size: var(--fs-20);
  letter-spacing: 0.1em;
}

/* ── 左下：色卡 ── */
.hero__side {
  grid-area: side;
  align-self: end;
  animation: rise 0.9s var(--ease) 0.65s both;
}
.chip {
  position: relative;
  max-width: 320px;
  padding: 22px 24px 20px;
  background: var(--paper-bright);
  color: var(--ink);
  box-shadow: 0 18px 40px -24px rgb(0 0 0 / 0.45);
}
.chip__label {
  font-size: var(--fs-12);
  letter-spacing: 0.2em;
  color: var(--ink-2);
}
.chip__name {
  display: flex;
  /* 色卡窄时（1024 档只有约 220px）拼音换到下一行，别把“石榴红”挤成“石榴 / 红” */
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0 14px;
  margin-top: 6px;
  font-family: var(--font-display);
  font-weight: 900;
  font-size: var(--fs-40);
  line-height: 1.2;
  letter-spacing: 0.08em;
}
.chip__name span {
  font-weight: 400;
  font-style: italic;
  font-size: var(--fs-20);
  letter-spacing: 0.02em;
  color: var(--ink-2);
}
.chip__values {
  display: grid;
  gap: 2px;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
  font-size: 1.125rem;
}
.chip__values div {
  display: flex;
  gap: 16px;
}
.chip__values dt {
  width: 2.6em;
  font-size: var(--fs-14);
  letter-spacing: 0.14em;
  color: var(--ink-2);
  align-self: center;
}
.chip__values dd {
  letter-spacing: 0.06em;
}
.chip__copy {
  position: absolute;
  /* 放在右上角：下面那行 RGB 值在窄卡片里会顶到右边 */
  right: 20px;
  top: 16px;
  padding: 4px 12px;
  border: 1px solid var(--ink);
  font-size: var(--fs-14);
  transition:
    background 0.25s,
    color 0.25s;
}
.chip__copy:hover {
  background: var(--ink);
  color: var(--paper-bright);
}

.hero__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 28px;
  margin-top: var(--sp-3);
}

/* ── 中：竖排界栏 ── */
.hero__cols {
  grid-area: cols;
  writing-mode: vertical-rl;
  height: calc(var(--title-size) * 2);
  border-right: 1px solid var(--rule);
}
.col {
  padding: 4px 20px 0;
  border-left: 1px solid var(--rule);
  font-family: var(--font-text);
  font-size: 1.25rem;
  letter-spacing: 0.28em;
  line-height: 1.5;
  animation: unroll 0.9s var(--ease) both;
  animation-delay: calc(0.45s + var(--n, 0) * 0.09s);
}
.col:nth-child(2) { --n: 1; }
.col:nth-child(3) { --n: 2; }
.col:nth-child(4) { --n: 3; }
.col:nth-child(5) { --n: 4; }

.col__label {
  display: inline-block;
  margin-bottom: 1.4em;
  font-family: var(--font-body);
  font-size: var(--fs-12);
  letter-spacing: 0.2em;
}
.col--verse {
  padding-inline: 26px;
  font-family: var(--font-kai);
  font-size: clamp(1.75rem, 2.6vw, 2.375rem);
  letter-spacing: 0.22em;
  line-height: 1.6;
}
.col--verse span {
  display: block;
}
.col--verse span + span {
  padding-top: 2.2em;
}

/* ── 右：节气名 ── */
.hero__title {
  grid-area: title;
  writing-mode: vertical-rl;
  margin-top: -0.06em;
  margin-right: -0.04em;
  /* 视差：大字比页面慢一点（--py 由 v-parallax 写入，不动效时没有这个变量） */
  translate: 0 var(--py, 0px);
  font-family: var(--font-display);
  font-weight: 900;
  font-size: var(--title-size);
  line-height: 1;
  white-space: nowrap;
}
.hero__title span {
  display: inline-block;
  animation: brush 1s var(--ease) both;
  animation-delay: calc(0.1s + var(--i) * 0.16s);
}

.hero__pentads-m {
  display: none;
}

/* ── 墨影：从页尾那幅古画里提出的墨色，用当前节气的文字色填。
   在颜料之上、文字之下；位置由 useInkLayout 量好写进来 ── */
.hero--ink::before {
  /* 有画的时候云纹退后，免得和墨色抢 */
  opacity: 0.42;
}
.ink {
  position: absolute;
  z-index: -1;
  pointer-events: none;
  background: var(--on-c);
  -webkit-mask: var(--ink-src) 0 0 / 100% 100% no-repeat;
  mask: var(--ink-src) 0 0 / 100% 100% no-repeat;
  opacity: 0;
}
.ink.is-placed {
  animation: soak 1.6s ease-out 0.35s both;
}
.mist {
  position: absolute;
  top: 0;
  z-index: -1;
  background: var(--c-block);
  opacity: 0.8;
  filter: blur(22px);
  pointer-events: none;
}
/* 三候的景物：挂在各自那一栏下面。墨色画在 ::after 上，::before 留给垫底的雾 */
.piece {
  position: absolute;
  z-index: -1;
  pointer-events: none;
  animation: soak 1.2s ease-out calc(1s + var(--i) * 0.18s) both;
}
.piece::after {
  content: '';
  position: absolute;
  inset: 0;
  background: var(--on-c);
  -webkit-mask: var(--ink-src) 0 0 / 100% 100% no-repeat;
  mask: var(--ink-src) 0 0 / 100% 100% no-repeat;
}
/* 指着某一候时，主画和另外两候的景物退淡。用 filter：opacity 归入场动画管 */
.ink,
.piece {
  transition: filter 0.5s ease;
}
.is-dim {
  filter: opacity(0.45);
}
.piece--mist::before {
  content: '';
  position: absolute;
  inset: 4%;
  background: var(--c-block);
  filter: blur(16px);
  opacity: 0.9;
}
.thumb {
  display: none;
}
/* 引线：平时只在字下面留一小段，往下淡没（::before）；指着那一候或它的景物时，
   才淡淡地牵到景物上（::after）。入场时先完整落一次再收回去，让人知道字和画是对着的 */
.lead {
  position: absolute;
  width: 1px;
  pointer-events: none;
}
.lead::before,
.lead::after {
  content: '';
  position: absolute;
  inset: 0;
}
.lead::before {
  height: min(44px, 100%);
  background: linear-gradient(color-mix(in srgb, var(--on-c) 55%, transparent), transparent);
  animation: soak 0.9s ease-out calc(1.1s + var(--i) * 0.18s) both;
}
.lead::after {
  background: color-mix(in srgb, var(--on-c) 38%, transparent);
  clip-path: inset(0 0 100% 0);
  transition: clip-path 0.55s var(--ease);
}
.lead--intro::after {
  animation: drop 2.8s calc(1.1s + var(--i) * 0.18s) backwards;
}
.lead.is-on::after {
  clip-path: inset(0);
}
/* 景物垫在文字层下面，收不到鼠标，上面盖一块透明的来接 */
.hit {
  position: absolute;
}
/* 界栏不再拉到底：到最长的一行字为止，下面让给画 */
.hero--ink .hero__cols {
  align-self: start;
  height: max-content;
}
.hero--ink .col {
  padding-bottom: 12px;
}
.ink-from {
  position: absolute;
  /* 节气名那一栏的框一直拉到底，会盖住这行字，点不到 */
  z-index: 1;
  right: var(--gutter);
  bottom: 48px;
  padding-block: 4px;
  font-size: var(--fs-14);
  letter-spacing: 0.06em;
  animation: rise 0.9s var(--ease) 0.8s both;
}
.ink-from span:last-child {
  margin-left: 0.5em;
}
.ink-from:hover {
  text-decoration: underline;
  text-underline-offset: 0.35em;
}

@keyframes soak {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}
@keyframes drop {
  0% {
    clip-path: inset(0 0 100% 0);
    animation-timing-function: cubic-bezier(0.22, 0.8, 0.3, 1);
  }
  35%,
  62% {
    clip-path: inset(0);
    animation-timing-function: cubic-bezier(0.6, 0, 0.3, 1);
  }
  100% {
    clip-path: inset(0 0 100% 0);
  }
}

@keyframes brush {
  from {
    clip-path: inset(0 0 100% 0);
    transform: translateY(-4%);
  }
  to {
    clip-path: inset(0 0 0 0);
    transform: none;
  }
}
@keyframes unroll {
  from {
    opacity: 0;
    clip-path: inset(0 0 100% 0);
  }
  to {
    opacity: 1;
    clip-path: inset(0 0 0 0);
  }
}
@keyframes rise {
  from {
    opacity: 0;
    transform: translateY(16px);
  }
  to {
    opacity: 1;
    transform: none;
  }
}

/* 中等宽度：收起交节栏，给留白让位 */
@media (max-width: 1180px) {
  .col--date {
    display: none;
  }
  .hero__inner {
    grid-template-columns: minmax(0, 1fr) 0 auto auto;
    column-gap: clamp(12px, 1.6vw, 24px);
  }
}

@media (max-width: 1180px) {
  .ink-from {
    font-size: var(--fs-12);
  }
}
/* 这一档右下角窄，写全了会压到画 */
@media (max-width: 1180px) and (min-width: 1001px) {
  .ink-from__too {
    display: none;
  }
}

/* 手机：节气名与诗句并排在上，三候改横排，色卡通栏 */
@media (max-width: 1000px) {
  .hero {
    --title-size: min(30svh, 40vw);
    padding: 88px var(--gutter) 32px;
  }
  .hero__inner {
    grid-template-columns: minmax(0, 1fr) auto auto;
    grid-template-rows: auto auto auto;
    grid-template-areas:
      'meta cols title'
      'pent pent pent'
      'side side side';
    column-gap: 0;
    row-gap: var(--sp-3);
    align-content: space-between;
  }
  .hero__index {
    margin-top: var(--sp-2);
  }
  .col--pentad,
  .col--date {
    display: none;
  }
  .hero__cols {
    margin-right: 14px;
  }
  .col--verse {
    padding-inline: 14px;
    font-size: 1.375rem;
  }
  .hero__pentads-m {
    grid-area: pent;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
    padding-block: 14px;
    border-block: 1px solid var(--rule);
    font-family: var(--font-text);
    font-size: var(--fs-14);
    letter-spacing: 0.1em;
    line-height: 1.5;
  }
  .hero__pentads-m span {
    display: block;
    font-family: var(--font-body);
    font-size: var(--fs-12);
    letter-spacing: 0.16em;
  }
  .chip {
    max-width: 420px;
  }

  /* 墨影在手机上占一行，横贯屏幕，上下化开；来源写在画的下面 */
  .hero--ink .hero__inner {
    grid-template-rows: repeat(5, auto);
    grid-template-areas:
      'meta cols title'
      'pent pent pent'
      'ink ink ink'
      'from from from'
      'side side side';
  }
  .hero--ink .hero__cols {
    height: calc(var(--title-size) * 2);
  }
  /* 三候的景物直接摆在各自那一候的字上面 */
  .thumb {
    display: block;
    height: 64px;
    margin-bottom: 8px;
    background: var(--on-c);
    -webkit-mask: var(--ink-src) 0 100% / contain no-repeat;
    mask: var(--ink-src) 0 100% / contain no-repeat;
  }
  .ink {
    --fade: linear-gradient(transparent, #000 12%, #000 84%, transparent);
    position: static;
    grid-area: ink;
    aspect-ratio: var(--band-ratio);
    /* 平板上不铺满，免得画太高、把色卡推得太远 */
    width: min(100vw, 600px);
    margin-inline: calc(var(--gutter) * -1);
    justify-self: center;
    -webkit-mask:
      var(--ink-src) 0 var(--band-y) / 100% auto no-repeat,
      var(--fade);
    -webkit-mask-composite: source-in;
    mask:
      var(--ink-src) 0 var(--band-y) / 100% auto no-repeat,
      var(--fade);
    mask-composite: intersect;
    animation: soak 1.6s ease-out 0.35s both;
  }
  .ink-from {
    position: static;
    grid-area: from;
    justify-self: end;
    margin-top: calc(var(--sp-3) * -1);
  }
}

@media (max-width: 760px) {
  .chip {
    max-width: none;
  }
}

/* 窄屏：三栏都按视口宽度收一档，保证节气名不出界 */
@media (max-width: 480px) {
  .hero {
    --title-size: min(30svh, 36vw);
  }
  .hero__eyebrow {
    letter-spacing: 0.2em;
    white-space: nowrap;
  }
  .hero__index span {
    font-size: min(4rem, 13vw);
  }
  .hero__index i {
    margin-left: 0.4em;
    font-size: var(--fs-14);
  }
  .hero__cols {
    margin-right: 12px;
  }
  .col--verse {
    padding-inline: 10px;
    font-size: min(1.375rem, 5.6vw);
  }
  .hero__pentads-m {
    gap: 8px;
    letter-spacing: 0.04em;
  }
}

/* 三等分放不下的一栏（小雪二候“天气上升地气下降”）按内容取宽，另两栏平分剩下的；
   和首页 .panel__pentads 同一个做法。360px 以下三栏都按内容取宽可能比屏幕还宽，
   会撑出横向滚动，所以只从 360px 起这样做 */
@media (max-width: 1000px) and (min-width: 360px) {
  .hero__pentads-m {
    grid-template-columns: repeat(3, minmax(max-content, 1fr));
  }
}

/* 最窄的手机：复制按钮落到色值下方，不与 RGB 抢位置 */
@media (max-width: 360px) {
  .hero__date {
    font-size: var(--fs-12);
  }
  .chip__copy {
    position: static;
    width: 100%;
    margin-top: 14px;
  }
}
</style>
