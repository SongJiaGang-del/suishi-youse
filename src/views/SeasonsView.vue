<script setup lang="ts">
import { illustOf } from '../data/illust'
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useTerm } from '../composables/useTerm'
import { contentOf } from '../data/content'
import { SEASONS, type SeasonKey, type Term } from '../data/terms'
import { edgeOf, isLight, onColor } from '../utils/color'
import { smoothScrollTo } from '../utils/motion'

/**
 * 时序页：按春夏秋冬把一年从头读到尾。
 * 版面是“侧栏 + 正文”：左边一列粘在屏幕上的四季目录，滚到哪一季就亮哪一季，下面一条进度线；
 * 右边每季一段：季节总述、六色色条，再是六个节气的时间线，每个节气可以展开看习俗与吃食。
 */
const { today, backToToday } = useTerm()
backToToday()

/** 各季的时段与总述（节气、黄经、昼夜的说法依天文常识；颜色即本站给各节气配的色） */
const TEXT: Record<SeasonKey, { span: string; paras: [string, string] }> = {
  spring: {
    span: '约 2 月初至 5 月初',
    paras: [
      '立春到谷雨，公历大约从二月初到五月初。这三个月里太阳从黄经 315° 走到 45°，春分那天越过赤道，此后北半球白天长过黑夜。古人说“春生”：冰化成水，草木抽芽，桃花、桐花次第开放，燕子从南方回来。',
      '春天的六个节气里，雨水、惊蛰、清明、谷雨都和雨、雷、天色有关，说的是播种前后最要紧的天时。这一季的颜色从立春的松花、雨水的水绿起头，中间是惊蛰的一抹桃红，到谷雨落在沉稳的豆绿。',
    ],
  },
  summer: {
    span: '约 5 月初至 8 月初',
    paras: [
      '立夏到大暑，公历大约从五月初到八月初。夏至这一天太阳直射北回归线，北半球白昼最长；过了夏至白天开始变短，暑热却还要再攒一个多月，到大暑才是一年里最热的时候。古人说“夏长”：麦子成熟，稻秧插下，万物长得最快。',
      '小满、芒种说的是麦收与插秧，小暑、大暑说的是热。这一季的颜色最浓：立夏的青碧，小满、芒种的缃色与杏黄，夏至的石榴红，小暑一笔清淡的藕荷，最后是大暑的朱砂。',
    ],
  },
  autumn: {
    span: '约 8 月初至 11 月初',
    paras: [
      '立秋到霜降，公历大约从八月初到十一月初。秋分时太阳再次直射赤道，昼夜等长，此后北半球夜长于昼。暑气在处暑前后退去，白露、寒露、霜降三个名字，记下的是夜里凝结的水汽一路由露变霜。古人说“秋收”：禾谷登场，草木开始黄落。',
      '这一季的颜色由黄转深：立秋的秋香、处暑的枯黄，白露一片月白，秋分的琥珀，寒露的黛蓝，到霜降收在茶色。',
    ],
  },
  winter: {
    span: '约 11 月初至次年 2 月初',
    paras: [
      '立冬到大寒，公历大约从十一月初到次年二月初。冬至太阳直射南回归线，北半球白昼最短，古人称“一阳来复”，从这天起白天又一天天长起来。小寒、大寒是一年里最冷的时候，大寒之后又是立春。古人说“冬藏”：水冰地冻，万物收敛，人们腌腊、备年货，准备过年。',
      '冬天的颜色最素：立冬的苍色、小雪的荼白、大雪的老银，冬至沉到最深的玄色；小寒一点胭脂，像雪里的梅花，大寒的鸦青把一年收住。',
    ],
  },
}

const seasons = SEASONS.map((s) => ({
  ...s,
  ...TEXT[s.key],
  rows: s.terms.map((t) => ({ term: t, content: contentOf(t), ...dot(t) })),
}))

function dot(t: Term) {
  const hex = t.color.hex
  return { hex, on: onColor(hex), edge: isLight(hex) ? edgeOf(hex) : 'transparent' }
}

/* ── 展开 / 收起某个节气的习俗与吃食 ── */
const opened = ref(new Set<number>())
function toggle(index: number) {
  const s = new Set(opened.value)
  if (s.has(index)) s.delete(index)
  else s.add(index)
  opened.value = s
}

/* ── 侧栏：滚到哪一季亮哪一季，下面一条线显示读到了哪里 ── */
const active = ref<SeasonKey>(seasons[0].key)
const progress = ref(0)
const body = ref<HTMLElement>()
let spy: IntersectionObserver | undefined
let ticking = false

function measure() {
  ticking = false
  const el = body.value
  if (!el) return
  const r = el.getBoundingClientRect()
  const total = r.height - window.innerHeight * 0.5
  progress.value = Math.min(1, Math.max(0, (window.innerHeight * 0.5 - r.top) / total))
}
function onScroll() {
  if (ticking) return
  ticking = true
  requestAnimationFrame(measure)
}

function go(key: SeasonKey) {
  smoothScrollTo(document.getElementById(`s-${key}`))
}

onMounted(() => {
  // 视口中线附近的那一段就是“正在读”的季节
  spy = new IntersectionObserver(
    (entries) => {
      for (const e of entries) if (e.isIntersecting) active.value = e.target.id.slice(2) as SeasonKey
    },
    { rootMargin: '-45% 0px -50% 0px' },
  )
  for (const s of seasons) {
    const el = document.getElementById(`s-${s.key}`)
    if (el) spy.observe(el)
  }
  window.addEventListener('scroll', onScroll, { passive: true })
  window.addEventListener('resize', onScroll)
  measure()
})
onBeforeUnmount(() => {
  spy?.disconnect()
  window.removeEventListener('scroll', onScroll)
  window.removeEventListener('resize', onScroll)
})
</script>

<template>
  <article class="four" aria-labelledby="four-title">
    <header class="wrap four__head">
      <p class="four__eyebrow">时序</p>
      <h1 id="four-title" class="four__title">春生 夏长 秋收 冬藏</h1>
      <p class="lede">
        二十四节气按季分成四组，每季六个。这一页把一年从立春读到大寒：每一季先说它在天上、在地里是什么样子，再把六个节气排成一条时间线。点“习俗与吃食”可以展开细看。
      </p>
    </header>

    <div ref="body" class="wrap four__body">
      <!-- 侧栏：粘在屏幕上的四季目录 -->
      <nav class="side" aria-label="四季目录">
        <p class="side__label">目录</p>
        <ol class="side__list">
          <li v-for="s in seasons" :key="s.key">
            <button
              type="button"
              class="side__item"
              :class="{ 'is-on': active === s.key }"
              :aria-current="active === s.key ? 'true' : undefined"
              @click="go(s.key)"
            >
              <span class="side__char">{{ s.char }}</span>
              <span class="side__range">{{ s.range }}</span>
            </button>
          </li>
        </ol>
        <div class="side__track" aria-hidden="true">
          <span :style="{ transform: `scaleX(${progress})` }"></span>
        </div>
        <p class="side__today">
          今天：<RouterLink :to="{ name: 'term', params: { slug: today.term.slug } }">{{ today.term.name }}</RouterLink>
        </p>
      </nav>

      <!-- 正文：每季一段 -->
      <div class="main">
        <section v-for="s in seasons" :id="`s-${s.key}`" :key="s.key" class="season" :aria-labelledby="`t-${s.key}`">
          <header v-reveal class="season__head">
            <h2 :id="`t-${s.key}`" class="season__name">
              <span class="season__char">{{ s.char }}</span>
              <span class="season__verb">{{ s.verb }}</span>
            </h2>
            <p class="season__span">{{ s.range }} · {{ s.span }}</p>
          </header>

          <div class="season__intro">
            <p v-for="(p, i) in s.paras" :key="i" v-reveal="i * 80">{{ p }}</p>
          </div>

          <!-- 六色色条：每格等宽，悬停时这一格变宽 -->
          <div v-reveal class="strip" role="list" :aria-label="`${s.char}季六色`">
            <RouterLink
              v-for="r in s.rows"
              :key="r.term.index"
              role="listitem"
              class="strip__cell pigment"
              :to="{ name: 'term', params: { slug: r.term.slug } }"
              :style="{ background: r.hex, color: r.on, '--edge': r.edge }"
            >
              <span class="strip__name">{{ r.term.color.name }}</span>
              <span class="strip__term">{{ r.term.name }}</span>
            </RouterLink>
          </div>

          <ol class="line">
            <li
              v-for="(r, i) in s.rows"
              :key="r.term.index"
              v-reveal="i * 50"
              class="node"
              :class="{ 'is-today': r.term.index === today.term.index }"
            >
              <p class="node__date latin">{{ r.term.dateLabel }}</p>
              <i class="node__dot" :style="{ background: r.hex, '--edge': r.edge }" aria-hidden="true"></i>
              <div class="node__body">
                <h3 class="node__name">
                  <RouterLink :to="{ name: 'term', params: { slug: r.term.slug } }">{{ r.term.name }}</RouterLink>
                  <span class="node__color">{{ r.term.color.name }}</span>
                  <em v-if="r.term.index === today.term.index">今日</em>
                </h3>
                <p class="node__brief">{{ r.content.brief }}</p>
                <p class="node__pentads">三候：{{ r.term.pentads.join('、') }}</p>

                <button
                  type="button"
                  class="node__toggle"
                  :aria-expanded="opened.has(r.term.index)"
                  :aria-controls="`more-${r.term.index}`"
                  @click="toggle(r.term.index)"
                >
                  习俗与吃食<span aria-hidden="true">{{ opened.has(r.term.index) ? '−' : '+' }}</span>
                </button>
                <div :id="`more-${r.term.index}`" class="node__more" :class="{ 'is-open': opened.has(r.term.index) }">
                  <div class="node__more-inner">
                    <dl>
                      <template v-for="c in r.content.customs" :key="c.name">
                        <dt>{{ c.name }}</dt>
                        <dd>{{ c.text }}</dd>
                      </template>
                      <template v-for="f in r.content.foods" :key="f.name">
                        <dt>{{ f.name }}</dt>
                        <dd>{{ f.text }}</dd>
                      </template>
                    </dl>
                  </div>
                </div>
              </div>
              <!-- 右边一幅竖的岁时风俗图，点进节气页 -->
              <RouterLink
                class="node__pic"
                :to="{ name: 'term', params: { slug: r.term.slug } }"
                tabindex="-1"
                aria-hidden="true"
              >
                <img :src="illustOf(r.term).scene" width="832" height="1216" alt="" loading="lazy" decoding="async" />
              </RouterLink>
            </li>
          </ol>
        </section>

        <p v-reveal class="four__end">
          大寒之后，又是立春。<RouterLink class="link" :to="{ name: 'home' }">回到岁时轮<span aria-hidden="true">→</span></RouterLink>
        </p>
      </div>
    </div>
  </article>
</template>

<style scoped>
.four__head {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding-block: 168px var(--sp-8);
}
.four__eyebrow {
  font-family: var(--font-display);
  font-weight: 600;
  font-size: var(--fs-14);
  letter-spacing: 0.2em;
  color: var(--ink-2);
}
.four__title {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: clamp(2.5rem, 6.4vw, 5rem);
  line-height: 1.2;
  letter-spacing: 0.08em;
}

/* ── 侧栏 + 正文：左边固定宽度，右边占满剩下的 ── */
.four__body {
  display: flex;
  align-items: flex-start;
  gap: clamp(32px, 6vw, 96px);
  padding-bottom: clamp(72px, 11vw, 152px);
}

.side {
  flex: 0 0 200px;
  position: sticky;
  top: 40px;
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}
.side__label {
  font-size: var(--fs-12);
  letter-spacing: 0.3em;
  color: var(--ink-2);
}
.side__list {
  display: flex;
  flex-direction: column;
  border-top: 1px solid var(--ink);
}
.side__item {
  width: 100%;
  display: flex;
  align-items: baseline;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid var(--line);
  text-align: left;
  color: var(--ink-2);
  transition:
    color 0.3s,
    padding 0.3s var(--ease);
}
.side__item:hover,
.side__item.is-on {
  color: var(--ink);
}
.side__item.is-on {
  padding-left: 10px;
  box-shadow: inset 3px 0 0 var(--c-deep);
}
.side__char {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: var(--fs-28);
  line-height: 1.2;
}
.side__range {
  font-size: var(--fs-12);
  letter-spacing: 0.1em;
}
.side__track {
  height: 3px;
  background: var(--line);
  overflow: hidden;
}
.side__track span {
  display: block;
  height: 100%;
  background: var(--c-deep);
  transform-origin: left center;
}
.side__today {
  font-size: var(--fs-14);
  letter-spacing: 0.1em;
  color: var(--ink-2);
}
.side__today a {
  color: var(--ink);
  border-bottom: 1px solid currentColor;
}

.main {
  flex: 1 1 0;
  min-width: 0;
}

/* ── 每一季 ── */
.season {
  padding-bottom: clamp(64px, 8vw, 120px);
  scroll-margin-top: 24px;
}
.season + .season {
  padding-top: clamp(48px, 6vw, 80px);
  border-top: 1px solid var(--ink);
}
.season__head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px var(--sp-4);
}
.season__name {
  display: flex;
  align-items: baseline;
  gap: 16px;
}
.season__char {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: clamp(4rem, 9vw, 7rem);
  line-height: 1;
  color: var(--c-deep);
}
.season__verb {
  font-family: var(--font-kai);
  font-size: var(--fs-28);
  letter-spacing: 0.2em;
}
.season__span {
  font-size: var(--fs-14);
  letter-spacing: 0.16em;
  color: var(--ink-2);
}

.season__intro {
  display: flex;
  gap: var(--sp-4);
  margin-top: var(--sp-4);
}
.season__intro p {
  flex: 1 1 0;
  min-width: 0;
  font-size: 1.0625rem;
  line-height: 2;
}

/* 六色色条：等分成六格，悬停的那一格放宽 */
.strip {
  display: flex;
  height: clamp(120px, 14vw, 168px);
  margin-top: var(--sp-6);
}
.strip__cell {
  flex: 1 1 0;
  min-width: 0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 14px 12px;
  box-shadow: inset 0 0 0 1px var(--edge);
  transition: flex-grow 0.5s var(--ease);
}
.strip__cell:hover,
.strip__cell:focus-visible {
  flex-grow: 2.2;
}
.strip__cell:focus-visible {
  outline-offset: -6px;
}
.strip__name {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: var(--fs-20);
  letter-spacing: 0.12em;
  writing-mode: vertical-rl;
}
.strip__term {
  font-size: var(--fs-12);
  letter-spacing: 0.16em;
}

/* 时间线：日期 | 圆点 | 内容 */
.line {
  position: relative;
  margin-top: var(--sp-6);
}
.line::before {
  content: '';
  position: absolute;
  top: 10px;
  bottom: 10px;
  left: calc(7.5rem + 20px + 6px);
  width: 1px;
  background: var(--line);
}
.node {
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 20px;
  padding-block: var(--sp-3);
}
.node__date {
  flex: 0 0 7.5rem;
  padding-top: 4px;
  text-align: right;
  font-size: var(--fs-14);
  letter-spacing: 0.04em;
  color: var(--ink-2);
}
.node__dot {
  flex: none;
  width: 13px;
  height: 13px;
  margin-top: 9px;
  border-radius: 50%;
  box-shadow:
    inset 0 0 0 1px var(--edge),
    0 0 0 4px var(--paper);
}
.node__body {
  flex: 1 1 0;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
}
/* 岁时风俗图缩略：宣纸衬边，悬停略放大 */
.node__pic {
  flex: 0 0 clamp(96px, 11vw, 140px);
  padding: 5px;
  background: var(--paper-bright);
  border: 1px solid var(--line);
  box-shadow: 0 14px 26px -20px rgb(0 0 0 / 0.5);
  overflow: hidden;
}
.node__pic img {
  display: block;
  width: 100%;
  height: auto;
  transition: transform 1s var(--ease);
}
.node__pic:hover img {
  transform: scale(1.05);
}
.node__name {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 14px;
}
.node__name a {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: var(--fs-28);
  letter-spacing: 0.1em;
  border-bottom: 1px solid transparent;
  transition: border-color 0.25s;
}
.node__name a:hover {
  border-color: currentColor;
}
.node__color {
  font-size: var(--fs-14);
  letter-spacing: 0.14em;
  color: var(--ink-2);
}
.node__name em {
  padding: 1px 8px;
  background: var(--ink);
  color: var(--paper);
  font-family: var(--font-display);
  font-style: normal;
  font-weight: 600;
  font-size: var(--fs-12);
  letter-spacing: 0.16em;
}
.node__brief {
  font-family: var(--font-kai);
  font-size: var(--fs-20);
  line-height: 1.7;
}
.node__pentads {
  font-size: var(--fs-14);
  letter-spacing: 0.08em;
  color: var(--ink-2);
}
.node__toggle {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  margin-top: 4px;
  padding: 6px 12px 6px 14px;
  border: 1px solid var(--line);
  font-family: var(--font-display);
  font-weight: 600;
  font-size: var(--fs-14);
  letter-spacing: 0.14em;
  transition:
    background 0.25s,
    border-color 0.25s;
}
.node__toggle:hover,
.node__toggle[aria-expanded='true'] {
  border-color: var(--ink);
  background: var(--paper-bright);
}
.node__toggle span {
  font-family: var(--font-latin, inherit);
  font-size: 1.125rem;
  line-height: 1;
}
/* 展开：用 grid 行高从 0fr 过渡到 1fr，高度不用写死 */
.node__more {
  display: grid;
  grid-template-rows: 0fr;
  width: 100%;
  transition: grid-template-rows 0.45s var(--ease);
}
.node__more.is-open {
  grid-template-rows: 1fr;
}
.node__more-inner {
  min-height: 0;
  overflow: hidden;
}
.node__more:not(.is-open) .node__more-inner {
  visibility: hidden;
  transition: visibility 0s 0.45s;
}
.node__more dl {
  display: flex;
  flex-wrap: wrap;
  margin-top: var(--sp-2);
  padding: var(--sp-2) var(--sp-3);
  background: var(--paper-bright);
  border-left: 3px solid var(--c-deep);
}
.node__more dt {
  flex: 0 0 7em;
  padding-block: 8px;
  font-family: var(--font-display);
  font-weight: 600;
  letter-spacing: 0.1em;
  color: var(--c-deep);
}
.node__more dd {
  flex: 1 1 calc(100% - 7em);
  min-width: 0;
  margin: 0;
  padding-block: 8px;
  line-height: 1.9;
}
.node.is-today .node__dot {
  box-shadow:
    inset 0 0 0 1px var(--edge),
    0 0 0 4px var(--paper),
    0 0 0 6px var(--ink);
}

.four__end {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px var(--sp-3);
  padding-top: var(--sp-6);
  border-top: 1px solid var(--ink);
  font-family: var(--font-kai);
  font-size: var(--fs-20);
}
.four__end .link {
  font-family: var(--font-display);
  font-size: var(--fs-16);
}

/* 窄屏：侧栏变成粘在顶上的一条横向目录 */
@media (max-width: 860px) {
  .four__body {
    flex-direction: column;
    align-items: stretch;
  }
  .side {
    flex: none;
    top: 0;
    z-index: 5;
    margin-inline: calc(-1 * var(--gutter));
    padding: 10px var(--gutter) 0;
    background: var(--paper);
    gap: 8px;
  }
  .side__label,
  .side__today {
    display: none;
  }
  .side__list {
    flex-direction: row;
    border-top: none;
  }
  .side__list li {
    flex: 1 1 0;
  }
  .side__item {
    justify-content: center;
    padding: 6px 0;
    border-bottom: none;
  }
  .side__item.is-on {
    padding-left: 0;
    box-shadow: inset 0 -3px 0 var(--c-deep);
  }
  .side__range {
    display: none;
  }
  .season {
    scroll-margin-top: 80px;
  }
  .season__intro {
    flex-direction: column;
  }
  .season__intro p {
    flex: none;
  }
}

@media (max-width: 760px) {
  .four__head {
    padding-top: 128px;
  }
}

@media (max-width: 560px) {
  .line::before {
    left: 6px;
  }
  .node {
    flex-wrap: wrap;
    gap: 4px 16px;
  }
  .node__dot {
    order: -1;
    margin-top: 5px;
  }
  .node__date {
    flex: 1 1 0;
    padding-top: 0;
    text-align: left;
  }
  .node__body {
    flex: 0 0 100%;
    padding-left: 29px;
  }
  .node__pic {
    display: none;
  }
  .node__more dl {
    flex-direction: column;
  }
  .node__more dt {
    flex: none;
    padding-bottom: 0;
  }
  .node__more dd {
    flex: none;
    padding-top: 2px;
  }
  .strip__name {
    font-size: var(--fs-16);
  }
}
</style>
