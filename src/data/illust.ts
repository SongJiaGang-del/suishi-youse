import type { Term } from './terms'

/**
 * 节气插画：每个节气一幅竖幅“岁时风俗图”（画这个节气的景致与习俗）和三幅三候小图。
 * 用本机 ComfyUI（Krea-2 Turbo）按 scripts/illust_prompts.py 里的描述生成，
 * 仿清代宫廷风俗画、花鸟册页的绢本设色；原图在仓库外，压成 JPG 后放在 public/illust/。
 */
const dir = () => `${import.meta.env.BASE_URL}illust/`

export interface TermIllust {
  /** 竖幅风俗图，832×1216 */
  scene: string
  /** 三候小图，896×672，顺序同 term.pentads */
  pentads: [string, string, string]
}

export function illustOf(term: Term): TermIllust {
  const base = `${dir()}${term.slug}`
  return {
    scene: `${base}-hero.jpg`,
    pentads: [`${base}-p1.jpg`, `${base}-p2.jpg`, `${base}-p3.jpg`],
  }
}

export const SCENE_SIZE = { w: 832, h: 1216 }
export const PENTAD_SIZE = { w: 896, h: 672 }
