<script setup lang="ts">
import { useTerm } from '../composables/useTerm'

const { todayTerm, dayOfTerm } = useTerm()
</script>

<template>
  <section class="preface section" aria-labelledby="preface-title">
    <div class="wrap preface__grid">
      <h2 id="preface-title" v-reveal class="preface__mark">序</h2>

      <p v-reveal="80" class="preface__statement">
        节气是古人为时间刻下的二十四道刻度，传统色是他们给万物起的名字。这里把两者对在一起：<em>一个节气，一种颜色</em>，一年读作二十四色。
      </p>

      <p v-reveal="160" class="preface__note">
        今天是{{ todayTerm.name }}第 {{ dayOfTerm }} 天，所以这一页用的是{{ todayTerm.color.name }}。从上面的岁时轮或下面的目录走进任何一个节气，那一页就换成它自己的颜色。
      </p>
    </div>
  </section>
</template>

<style scoped>
.preface {
  background: var(--c-wash);
}

/* 按 12 栏来排，但用弹性布局：--col 是一栏宽，--g 是栏间距。
   第一行：「序」字占 2 栏，主句占 9 栏；第二行：说明从第 8 栏起占 4 栏 */
.preface__grid {
  --g: var(--sp-3);
  --col: calc((100% - 11 * var(--g)) / 12);
  display: flex;
  flex-wrap: wrap;
  row-gap: var(--sp-6);
}

.preface__mark {
  flex: none;
  /* 自身只有 1.6em 宽，右外边距补足到 2 栏 + 1 个栏间距，主句就从第 3 栏起 */
  margin-right: calc(2 * var(--col) + 2 * var(--g) - 1.6em);
  align-self: flex-start;
  width: 1.6em;
  height: 1.6em;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--c-deep);
  color: var(--c-deep);
  font-family: var(--font-display);
  font-weight: 600;
  font-size: var(--fs-28);
}

.preface__statement {
  flex: 0 0 calc(9 * var(--col) + 8 * var(--g));
  min-width: 0;
  font-family: var(--font-text);
  font-weight: 400;
  font-size: clamp(1.5rem, 3.1vw, 2.5rem);
  line-height: 1.7;
  letter-spacing: 0.04em;
  /* text-wrap: pretty; */
}
.preface__statement em {
  font-style: normal;
  font-weight: 900;
  color: var(--c-deep);
}

.preface__note {
  flex: 0 0 calc(4 * var(--col) + 3 * var(--g));
  margin-left: calc(7 * var(--col) + 7 * var(--g));
  min-width: 0;
  color: var(--ink);
  font-size: var(--fs-14);
  line-height: 2;
  padding-top: var(--sp-2);
  border-top: 1px solid var(--c-deep);
}

@media (max-width: 760px) {
  /* 窄屏：三块各占一整行 */
  .preface__mark {
    margin-right: calc(100% - 1.6em);
  }
  .preface__statement,
  .preface__note {
    flex-basis: 100%;
    margin-left: 0;
  }
  .preface__grid {
    row-gap: var(--sp-4);
  }
}
</style>
