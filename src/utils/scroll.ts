import { smoothScrollTo } from './motion'

/**
 * 页内跳转。站点用 hash 路由，普通的 href="#xx" 会被当成网址，所以页内锚点一律走这里。
 * 启用了平滑滚动（Lenis）时由它接管，否则用浏览器自带的。
 */
export function scrollToId(id: string) {
  smoothScrollTo(document.getElementById(id))
}

/**
 * 跳到隔着好几段的地方。中间的段落滚到了才渲染（content-visibility），高度会在半路上变，
 * 一次滚过去会落偏，所以停下来以后再校正一次；这期间读者自己滚了就不管了。
 */
export function scrollToFar(id: string) {
  scrollToId(id)
  const stop = new AbortController()
  for (const type of ['wheel', 'touchstart', 'keydown', 'pointerdown']) {
    window.addEventListener(type, () => stop.abort(), { passive: true, signal: stop.signal })
  }
  window.setTimeout(() => {
    if (stop.signal.aborted) return
    stop.abort()
    const top = document.getElementById(id)?.getBoundingClientRect().top ?? 0
    if (Math.abs(top) > 8) scrollToId(id)
  }, 1350)
}
