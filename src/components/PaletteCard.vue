<script setup lang="ts">
import { computed } from 'vue'
import { useCopy } from '../composables/useCopy'
import { useTerm } from '../composables/useTerm'
import { contentOf } from '../data/content'
import { drawTermCard } from '../utils/cardImage'
import { INK, onColor, PAPER, rgbLabel } from '../utils/color'

const { term, theme } = useTerm()
const { copy, notify } = useCopy()

async function saveCard() {
  try {
    const blob = await drawTermCard(term.value)
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `岁时有色-${term.value.slug}-${term.value.color.name}.png`
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  } catch {
    notify('未能生成图片')
  }
}
const note = computed(() => contentOf(term.value).colorNote)
const why = computed(() => contentOf(term.value).colorWhy)

/** 每个节气页都带这四个色彩变量，加上全站固定的宣纸与墨 */
const swatches = computed(() => [
  { role: '浅色', use: '大面积背景', hex: theme.value.wash },
  { role: '深色', use: '标题与强调', hex: theme.value.deep },
  { role: '色上文字', use: '压在主色上的字', hex: theme.value.on.toUpperCase() },
  { role: '宣纸', use: '全站底色', hex: PAPER },
  { role: '墨', use: '正文', hex: INK },
])
</script>

<template>
  <section id="palette" class="palette section" aria-labelledby="palette-title">
    <div class="wrap">
      <header class="palette__head">
        <h2 id="palette-title" v-reveal class="section-title">{{ term.name }}的颜色</h2>
        <p v-reveal="80" class="lede">{{ note }}</p>
      </header>

      <div v-reveal="120" class="palette__grid">
        <button
          class="main pigment"
          type="button"
          :style="{ color: theme.on }"
          :aria-label="`复制${term.name}主色 ${term.color.hex}`"
          @click="copy(term.color.hex)"
        >
          <span class="main__role">{{ term.name }} · 主色</span>
          <span class="main__name">{{ term.color.name }}</span>
          <span class="main__values latin">
            <span>{{ term.color.hex }}</span>
            <span>RGB {{ rgbLabel(term.color.hex) }}</span>
          </span>
          <span class="main__sample" aria-hidden="true">{{ term.imagery[0] }}，{{ term.imagery[1] }}</span>
        </button>

        <ul class="rest">
          <li v-for="s in swatches" :key="s.role">
            <button type="button" :aria-label="`复制${s.role} ${s.hex}`" @click="copy(s.hex)">
              <i :style="{ background: s.hex, color: onColor(s.hex) }" aria-hidden="true">文</i>
              <span class="rest__role">{{ s.role }}</span>
              <span class="rest__use">{{ s.use }}</span>
              <span class="rest__hex latin">{{ s.hex }}</span>
            </button>
          </li>
        </ul>
      </div>

      <!-- 左边接着大色块讲为什么选它，右边接着色表讲怎么用 -->
      <div class="palette__foot">
        <div v-reveal class="why">
          <h3 class="why__title">为什么是{{ term.color.name }}</h3>
          <p class="why__text">{{ why }}</p>
        </div>
        <div v-reveal="80" class="palette__use">
          <p class="palette__more">
            主色之外，各配了一组浅色、深色和压在主色上的文字色，这一页用的就是它们。点任意一格可以复制色值。
          </p>
          <p class="palette__save">
            <button type="button" class="palette__savebtn" @click="saveCard">保存{{ term.name }}色卡图片</button>
          </p>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.palette {
  background: var(--c-wash);
  /* 本段的次要文字压在节气浅色上，换成更深一档的灰，保证 4.5:1 */
  --ink-2: var(--ink-2-wash);
}

/* 题头：左标题 5 份、右说明 7 份 */
.palette__head {
  --gap: clamp(32px, 6vw, 96px);
  display: flex;
  align-items: flex-end;
  column-gap: var(--gap);
  margin-bottom: var(--sp-8);
}
.palette__head > * {
  min-width: 0;
}
.palette__head > :first-child {
  flex: 0 1 calc((100% - var(--gap)) * 5 / 12);
}
.palette__head > :last-child {
  flex: 0 1 calc((100% - var(--gap)) * 7 / 12);
}

/* 主体：左边大色块 7 份，右边五格色表 5 份 */
.palette__grid {
  --gap: var(--sp-3);
  display: flex;
  gap: var(--gap);
}
.palette__grid > .main {
  flex: 0 1 calc((100% - var(--gap)) * 7 / 12);
  min-width: 0;
}
.palette__grid > .rest {
  flex: 0 1 calc((100% - var(--gap)) * 5 / 12);
  min-width: 0;
}

.main {
  position: relative;
  display: grid;
  grid-template-rows: auto 1fr auto;
  min-height: 440px;
  padding: clamp(24px, 3vw, 40px);
  background: var(--c);
  /* 这张是主色本身，原值照铺；浅色节气靠一圈细线和纸分开 */
  box-shadow: inset 0 0 0 1px var(--c-edge);
  text-align: left;
  overflow: hidden;
}
.main:focus-visible {
  outline-offset: -8px;
}
.main__role {
  font-size: var(--fs-14);
  letter-spacing: 0.2em;
}
.main__name {
  align-self: center;
  font-family: var(--font-display);
  font-weight: 900;
  font-size: clamp(5rem, 11vw, 9.5rem);
  line-height: 1.1;
  letter-spacing: 0.06em;
}
.main__values {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 32px;
  font-size: 1.375rem;
  letter-spacing: 0.08em;
}
.main__sample {
  position: absolute;
  top: clamp(24px, 3vw, 40px);
  right: clamp(24px, 3vw, 40px);
  writing-mode: vertical-rl;
  font-family: var(--font-kai);
  font-size: var(--fs-20);
  letter-spacing: 0.3em;
}

/* 五格竖排，平分整栏高度（和左边大色块一样高） */
.rest {
  display: flex;
  flex-direction: column;
  background: var(--paper-bright);
}
.rest > li {
  flex: 1 1 auto;
}
.rest li + li {
  border-top: 1px solid var(--line);
}
.rest button {
  display: grid;
  grid-template-columns: 56px 5em 1fr auto;
  align-items: center;
  column-gap: var(--sp-2);
  width: 100%;
  height: 100%;
  min-height: 80px;
  padding: 12px 20px 12px 12px;
  text-align: left;
  transition: background 0.25s;
}
.rest button:hover {
  background: var(--paper);
}
.rest button:focus-visible {
  outline-offset: -4px;
}
.rest i {
  display: grid;
  place-items: center;
  width: 56px;
  height: 56px;
  font-family: var(--font-display);
  font-style: normal;
  font-weight: 600;
  font-size: var(--fs-20);
  box-shadow: inset 0 0 0 1px rgb(0 0 0 / 0.08);
}
.rest__role {
  font-family: var(--font-display);
  font-weight: 600;
  font-size: 1.125rem;
  letter-spacing: 0.1em;
}
.rest__use {
  font-size: var(--fs-14);
  color: var(--ink-2);
}
.rest__hex {
  font-size: 1.125rem;
  letter-spacing: 0.08em;
}

/* 色块下面：和上面同样按 7 : 5 分，左右各自对齐大色块与色表 */
.palette__foot {
  --gap: var(--sp-3);
  display: flex;
  gap: var(--gap);
  margin-top: var(--sp-4);
}
.palette__foot > .why {
  flex: 0 1 calc((100% - var(--gap)) * 7 / 12);
  min-width: 0;
}
.palette__foot > .palette__use {
  flex: 0 1 calc((100% - var(--gap)) * 5 / 12);
  min-width: 0;
}
.why__title {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: 1.5rem;
  line-height: 1.4;
  letter-spacing: 0.06em;
  color: var(--c-deep);
}
.why__text {
  max-width: 34em;
  margin-top: var(--sp-2);
  line-height: 2;
}

.palette__more {
  font-size: var(--fs-14);
  line-height: 1.9;
  color: var(--ink-2);
}

@media (max-width: 860px) {
  .palette__head,
  .palette__grid,
  .palette__foot {
    flex-direction: column;
    align-items: stretch;
  }
  .palette__head > :first-child,
  .palette__head > :last-child,
  .palette__grid > .main,
  .palette__grid > .rest,
  .palette__foot > .why,
  .palette__foot > .palette__use {
    flex: none;
  }
  .palette__head {
    row-gap: var(--sp-3);
    margin-bottom: var(--sp-6);
  }
  .palette__foot {
    row-gap: var(--sp-4);
  }
  .main {
    min-height: 340px;
  }
}

@media (max-width: 480px) {
  .rest button {
    grid-template-columns: 48px 1fr auto;
    row-gap: 0;
  }
  .rest i {
    width: 48px;
    height: 48px;
    grid-row: span 2;
  }
  .rest__use {
    grid-column: 2;
    grid-row: 2;
  }
  .rest__hex {
    grid-column: 3;
    grid-row: 1 / span 2;
  }
}
.palette__save {
  margin-top: var(--sp-3);
}
.palette__savebtn {
  padding: 10px 20px;
  border: 1px solid currentColor;
  color: var(--c-deep);
  letter-spacing: 0.12em;
}
.palette__savebtn:hover {
  background: var(--c-deep);
  color: var(--c-wash);
}
.palette__savebtn:focus-visible {
  outline: 2px solid var(--c-deep);
  outline-offset: 3px;
}
</style>
