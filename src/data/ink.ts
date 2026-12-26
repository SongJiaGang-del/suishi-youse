import type { Term } from './terms'

/**
 * 首屏墨影（scripts/make_ink.py 提出，只有透明度，颜色由页面填）。分两层：
 *  - 主画：该节气在 paintings.ts 里配的那幅古画。首屏先看见墨影，读到“画中设色”再看见原画。
 *  - 三候的景物：和竖排的三候逐条对上，每一候的事物就在自己那一栏的正下方；平时只留一小段引线，指着它才牵到底。
 *    古画里本来画了的，用古画里的；没画的，取自本页下面的三候小图。
 */
export interface Piece {
  /** public/ink/ 下的文件名，不带扩展名 */
  file: string
  /** 成图的像素尺寸 */
  w: number
  h: number
  /** 首屏高 1080px 时画多宽 */
  size: number
}

export interface Motif extends Piece {
  /** 引线落在景物的哪一点（0–1） */
  mark: { x: number; y: number }
  /** 那一点在栏脚与首屏底边之间的什么高度（0–1）。三候错开，线和景物才不打架 */
  at: number
  /** 会压到主画上时，底下垫一层雾，把主画压淡。写了 span 的不必写，压到了会自己垫 */
  mist?: boolean
}

export interface Backdrop extends Piece {
  /** 中心在色卡右边与竖排栏右边之间的位置（0–1）；写成 { right } 是离竖排栏右边多远（首屏高 1080px 时的像素） */
  x: number | { right: number }
  /** 中心占首屏高的几成 */
  y: number
  /** 色卡和竖排栏之间至少要空出这么宽才放 */
  gap?: number
}

export interface Ink {
  /** 主画成图的像素尺寸 */
  w: number
  h: number
  /** 主画最高占首屏的几成 */
  tall: number
  /** 画面内容的左右边界（0–1），两边留白可以压到别的栏下面，内容不行 */
  inner: [number, number]
  /** 主画里画了的那一候在哪里（0–1），和它最高能到栏脚以下多少（同 Motif.at）；三候里只有这一候不另取景物 */
  mark?: { pentad: 0 | 1 | 2; x: number; y: number; at: number }
  /** 主画伸到竖排栏下面时，画面内容最宽占色卡右边到竖排栏右边的几成（有 mark 的，空当够宽时以 mark 为准） */
  span?: number
  /**
   * 顶天立地的立幅，空当不够宽时怎么让：under 是左边可以让色卡压住的部分（0–1），
   * 仍会伸到竖排文字后面的枝梢，在文字底下垫一层雾压淡
   */
  tuck?: { under: number }
  /** 三候的景物，顺序同 term.pentads；主画里有的那一候写上小图，只在窄屏用 */
  motifs: [Motif, Motif, Motif]
  far?: Backdrop[]
  /** 手机上主画横着排一条：宽高比，和从上往下截到哪里（0–100，同 mask-position） */
  band: { ratio: number; y: number }
}

const INKS: Record<string, Ink> = {
  // 边寿民《芦雁》：右上那只飞雁就是“鸿雁来”；燕子往左飞远，是“玄鸟归”；枝头啄果的，是“群鸟养羞”
  bailu: {
    w: 1400, h: 946, tall: 0.56, inner: [0.03, 0.92],
    mark: { pentad: 0, x: 0.765, y: 0.055, at: 0.135 },
    motifs: [
      { file: 'bailu-p1', w: 520, h: 448, size: 120, mark: { x: 0.5, y: 0 }, at: 0 },
      { file: 'bailu-p2', w: 316, h: 270, size: 92, mark: { x: 0.35, y: 0.05 }, at: 0.035 },
      { file: 'bailu-p3', w: 560, h: 346, size: 236, mark: { x: 0.985, y: 0.12 }, at: 0.13, mist: true },
    ],
    far: [
      { file: 'bailu-far1', w: 296, h: 232, size: 66, x: 0.4, y: 0.33, gap: 420 },
      { file: 'bailu-far2', w: 288, h: 164, size: 52, x: 0.25, y: 0.25, gap: 420 },
    ],
    band: { ratio: 1.48, y: 0 },
  },
  // 华嵒《采菊东篱》：篱下的菊花就是“菊有黄华”；雁落下来作客，雀往水里去，水边是蛤
  hanlu: {
    w: 1400, h: 1463, tall: 0.62, inner: [0.05, 0.95],
    mark: { pentad: 2, x: 0.74, y: 0.85, at: 0 },
    motifs: [
      { file: 'hanlu-p1', w: 560, h: 451, size: 150, mark: { x: 0.43, y: 0.25 }, at: 0.07 },
      { file: 'hanlu-p2', w: 560, h: 481, size: 112, mark: { x: 0.5, y: 0.34 }, at: 0.29 },
      { file: 'hanlu-p3', w: 560, h: 459, size: 120, mark: { x: 0.5, y: 0 }, at: 0 },
    ],
    far: [{ file: 'hanlu-far1', w: 560, h: 318, size: 230, x: { right: 88 }, y: 0.83 }],
    band: { ratio: 1.24, y: 100 },
  },
  // 王冕《月下梅花》：“数九”画的素梅。三候从上往下：石间的泉，雪地上的麋，土里的蚯蚓
  dongzhi: {
    w: 1000, h: 1544, tall: 1, inner: [0.05, 0.99],
    tuck: { under: 0.26 },
    motifs: [
      { file: 'dongzhi-p1', w: 560, h: 201, size: 290, mark: { x: 0.43, y: 0.7 }, at: 0.86 },
      { file: 'dongzhi-p2', w: 560, h: 457, size: 236, mark: { x: 0.885, y: 0.05 }, at: 0.35, mist: true },
      { file: 'dongzhi-p3', w: 560, h: 479, size: 168, mark: { x: 0.72, y: 0.23 }, at: 0.07, mist: true },
    ],
    band: { ratio: 1.35, y: 12 },
  },
  /* 其余二十一个节气，按时序 */
  // 萧云从《春景》：东风吹开的冰面，土里动起来的虫，冰下往上游的鱼
  lichun: {
    w: 1224, h: 1676, tall: 0.86, inner: [0.02, 0.98], span: 0.6,
    motifs: [
      { file: 'lichun-p1', w: 560, h: 347, size: 240, mark: { x: 0.21, y: 0.17 }, at: 0.1 },
      { file: 'lichun-p2', w: 560, h: 585, size: 190, mark: { x: 0.576, y: 0.03 }, at: 0.5 },
      { file: 'lichun-p3', w: 560, h: 284, size: 250, mark: { x: 0.83, y: 0.2 }, at: 0.2 },
    ],
    band: { ratio: 1.2, y: 8 },
  },
  // 马麟《飞雁山水》：山崖上的人望着雁阵北去。雁在高处，獭在水边摆鱼，草芽从地里出来
  yushui: {
    w: 1020, h: 972, tall: 0.8, inner: [0.03, 0.99], span: 0.6,
    motifs: [
      { file: 'yushui-p1', w: 560, h: 300, size: 250, mark: { x: 0.4, y: 0.2 }, at: 0.3 },
      { file: 'yushui-p2', w: 316, h: 330, size: 112, mark: { x: 0.6, y: 0.34 }, at: 0.05 },
      { file: 'yushui-p3', w: 560, h: 628, size: 180, mark: { x: 0.55, y: 0.02 }, at: 0.62 },
    ],
    band: { ratio: 1.25, y: 100 },
  },
  // 张若霭《蔷薇》：桃枝、枝头叫着的黄鹂；鹰和鸠画在一起，线落在鸠身上
  jingzhe: {
    w: 1400, h: 1025, tall: 0.8, inner: [0.03, 0.98], span: 0.6,
    motifs: [
      { file: 'jingzhe-p1', w: 560, h: 367, size: 230, mark: { x: 0.14, y: 0.36 }, at: 0.12 },
      { file: 'jingzhe-p2', w: 560, h: 280, size: 240, mark: { x: 0.1, y: 0.05 }, at: 0.52 },
      { file: 'jingzhe-p3', w: 560, h: 295, size: 240, mark: { x: 0.72, y: 0.37 }, at: 0.2 },
    ],
    band: { ratio: 1.37, y: 0 },
  },
  // 殷宏《春柳聚禽图》：燕子来了，云里打雷，天上有电
  chunfen: {
    w: 1400, h: 1776, tall: 0.86, inner: [0.02, 0.97], span: 0.48,
    motifs: [
      { file: 'chunfen-p1', w: 460, h: 320, size: 190, mark: { x: 0.16, y: 0.3 }, at: 0.14 },
      { file: 'chunfen-p2', w: 560, h: 262, size: 270, mark: { x: 0.5, y: 0.2 }, at: 0.55 },
      { file: 'chunfen-p3', w: 560, h: 415, size: 180, mark: { x: 0.63, y: 0.1 }, at: 0.12 },
    ],
    band: { ratio: 1.2, y: 4 },
  },
  // 樊圻《江村酒旗》：桐花、草丛里的田鼠和鴽，虹的一头垂在线下面
  qingming: {
    w: 1400, h: 995, tall: 0.8, inner: [0.01, 0.97], span: 0.6,
    motifs: [
      { file: 'qingming-p1', w: 560, h: 640, size: 160, mark: { x: 0.345, y: 0.02 }, at: 0.08 },
      { file: 'qingming-p2', w: 560, h: 311, size: 290, mark: { x: 0.735, y: 0.3 }, at: 0.64 },
      { file: 'qingming-p3', w: 560, h: 358, size: 300, mark: { x: 0.95, y: 0.1 }, at: 0.12 },
    ],
    band: { ratio: 1.4, y: 0 },
  },
  // 张若霭《牡丹》：从高到低，桑枝上的戴胜、理羽毛的鸠、水面的浮萍
  guyu: {
    w: 1400, h: 985, tall: 0.8, inner: [0.04, 0.98], span: 0.58,
    motifs: [
      { file: 'guyu-p1', w: 560, h: 219, size: 270, mark: { x: 0.35, y: 0.12 }, at: 0.74 },
      { file: 'guyu-p2', w: 560, h: 602, size: 130, mark: { x: 0.6, y: 0.14 }, at: 0.4 },
      { file: 'guyu-p3', w: 560, h: 396, size: 230, mark: { x: 0.98, y: 0.04 }, at: 0.1 },
    ],
    band: { ratio: 1.42, y: 0 },
  },
  // 恽寿平《芍药图》：蛙、土里的蚯蚓、王瓜的藤
  lixia: {
    w: 1088, h: 1252, tall: 0.82, inner: [0, 0.99], span: 0.5,
    motifs: [
      { file: 'lixia-p1', w: 560, h: 582, size: 150, mark: { x: 0.27, y: 0.04 }, at: 0.12 },
      { file: 'lixia-p2', w: 560, h: 310, size: 280, mark: { x: 0.58, y: 0.48 }, at: 0.7 },
      { file: 'lixia-p3', w: 560, h: 362, size: 240, mark: { x: 0.86, y: 0.04 }, at: 0.08 },
    ],
    band: { ratio: 1.1, y: 100 },
  },
  // 张若霭《石竹》：开花的苦菜、倒伏的细草、熟了的麦穗
  xiaoman: {
    w: 1400, h: 975, tall: 0.8, inner: [0.04, 0.99], span: 0.55,
    motifs: [
      { file: 'xiaoman-p1', w: 560, h: 449, size: 205, mark: { x: 0.32, y: 0.22 }, at: 0.12 },
      { file: 'xiaoman-p2', w: 560, h: 452, size: 230, mark: { x: 0.53, y: 0.03 }, at: 0.5 },
      { file: 'xiaoman-p3', w: 560, h: 373, size: 240, mark: { x: 0.78, y: 0.13 }, at: 0.12 },
    ],
    band: { ratio: 1.43, y: 0 },
  },
  // 虚谷《枇杷图》：枝上新生的螳螂、开口叫的伯劳、不出声的反舌
  mangzhong: {
    w: 688, h: 900, tall: 0.86, inner: [0.01, 0.95], span: 0.52,
    motifs: [
      { file: 'mangzhong-p1', w: 560, h: 277, size: 230, mark: { x: 0.16, y: 0.1 }, at: 0.12 },
      { file: 'mangzhong-p2', w: 560, h: 400, size: 250, mark: { x: 0.2, y: 0.22 }, at: 0.6 },
      { file: 'mangzhong-p3', w: 560, h: 324, size: 230, mark: { x: 0.75, y: 0.26 }, at: 0.2 },
    ],
    band: { ratio: 1.2, y: 40 },
  },
  // 佚名《花石图》：榴花照眼。落角的鹿、蝉、半夏
  xiazhi: {
    w: 494, h: 1008, tall: 0.86, inner: [0.02, 0.98], span: 0.6,
    motifs: [
      { file: 'xiazhi-p1', w: 560, h: 441, size: 220, mark: { x: 0.09, y: 0.16 }, at: 0.12 },
      { file: 'xiazhi-p2', w: 356, h: 720, size: 76, mark: { x: 0.6, y: 0.05 }, at: 0.34 },
      { file: 'xiazhi-p3', w: 560, h: 642, size: 170, mark: { x: 0.47, y: 0.01 }, at: 0.62 },
    ],
    band: { ratio: 1.15, y: 96 },
  },
  // 张若霭《锦葵》：风里的荷与草、石壁上的蟋蟀、扑下来的鹰
  xiaoshu: {
    w: 1400, h: 1001, tall: 0.8, inner: [0.01, 0.92], span: 0.7,
    motifs: [
      { file: 'xiaoshu-p1', w: 560, h: 384, size: 240, mark: { x: 0.2, y: 0.03 }, at: 0.1 },
      { file: 'xiaoshu-p2', w: 560, h: 416, size: 250, mark: { x: 0.55, y: 0.34 }, at: 0.68 },
      { file: 'xiaoshu-p3', w: 560, h: 427, size: 230, mark: { x: 0.98, y: 0.05 }, at: 0.08 },
    ],
    band: { ratio: 1.4, y: 0 },
  },
  // 吕文英《江村风雨图》：草间的萤火、冒着湿气的土、斜打在荷叶上的雨
  dashu: {
    w: 1058, h: 1720, tall: 0.86, inner: [0.12, 0.93], span: 0.5,
    motifs: [
      { file: 'dashu-p1', w: 560, h: 572, size: 170, mark: { x: 0.27, y: 0.29 }, at: 0.18 },
      { file: 'dashu-p2', w: 560, h: 480, size: 230, mark: { x: 0.66, y: 0.05 }, at: 0.56 },
      { file: 'dashu-p3', w: 560, h: 570, size: 170, mark: { x: 0.72, y: 0.06 }, at: 0.06 },
    ],
    band: { ratio: 1.15, y: 92 },
  },
  // 樊圻《月柳鸣蝉》：画里的蝉离竖排栏太远，线够不着，所以“寒蝉鸣”另挂一只；露草，被凉风吹斜的芦苇
  liqiu: {
    w: 1010, h: 722, tall: 0.8, inner: [0, 0.92], span: 0.62,
    motifs: [
      { file: 'liqiu-p1', w: 560, h: 412, size: 230, mark: { x: 0.79, y: 0.05 }, at: 0.66 },
      { file: 'liqiu-p2', w: 560, h: 595, size: 150, mark: { x: 0.63, y: 0.04 }, at: 0.32 },
      { file: 'liqiu-p3', w: 560, h: 331, size: 200, mark: { x: 0.7, y: 0.05 }, at: 0.08 },
    ],
    band: { ratio: 1.4, y: 0 },
  },
  // 樊圻《稻叶秋虫》：右边垂下来的稻穗就是“禾乃登”；上面是鹰和落了叶的树
  chushu: {
    w: 998, h: 722, tall: 0.62, inner: [0, 0.97], span: 0.62,
    mark: { pentad: 2, x: 0.9, y: 0.545, at: 0.6 },
    motifs: [
      { file: 'chushu-p1', w: 560, h: 368, size: 195, mark: { x: 0.33, y: 0.02 }, at: 0.07 },
      { file: 'chushu-p2', w: 560, h: 479, size: 152, mark: { x: 0.42, y: 0.05 }, at: 0.31 },
      { file: 'chushu-p3', w: 560, h: 463, size: 200, mark: { x: 0.5, y: 0.05 }, at: 0.1 },
    ],
    band: { ratio: 1.38, y: 0 },
  },
  // 沈周《黄菊丹桂图》：散去的雷云、钻进土里的虫、露出石头的河滩
  qiufen: {
    w: 636, h: 900, tall: 0.86, inner: [0.01, 0.98], span: 0.6,
    motifs: [
      { file: 'qiufen-p1', w: 560, h: 288, size: 215, mark: { x: 0.3, y: 0.12 }, at: 0.12 },
      { file: 'qiufen-p2', w: 560, h: 231, size: 260, mark: { x: 0.55, y: 0.22 }, at: 0.62 },
      { file: 'qiufen-p3', w: 560, h: 276, size: 230, mark: { x: 0.74, y: 0.12 }, at: 0.24 },
    ],
    band: { ratio: 1.15, y: 12 },
  },
  // 黎简《白云红树图》：豺、落叶、躲在枯叶底下的虫
  shuangjiang: {
    w: 736, h: 570, tall: 0.75, inner: [0.08, 0.95], span: 0.66,
    motifs: [
      { file: 'shuangjiang-p1', w: 560, h: 336, size: 210, mark: { x: 0.06, y: 0.16 }, at: 0.12 },
      { file: 'shuangjiang-p2', w: 560, h: 425, size: 200, mark: { x: 0.5, y: 0.02 }, at: 0.5 },
      { file: 'shuangjiang-p3', w: 560, h: 303, size: 230, mark: { x: 0.78, y: 0.06 }, at: 0.1 },
    ],
    band: { ratio: 1.29, y: 0 },
  },
  // 萧云从《冬景》：结到一半的冰、挂霜的草、水边的雉和蜃
  lidong: {
    w: 1258, h: 1336, tall: 0.86, inner: [0.06, 0.99], span: 0.5,
    motifs: [
      { file: 'lidong-p1', w: 560, h: 341, size: 225, mark: { x: 0.2, y: 0.26 }, at: 0.14 },
      { file: 'lidong-p2', w: 560, h: 621, size: 150, mark: { x: 0.29, y: 0.06 }, at: 0.36 },
      { file: 'lidong-p3', w: 560, h: 309, size: 280, mark: { x: 0.385, y: 0.17 }, at: 0.7 },
    ],
    band: { ratio: 1.15, y: 80 },
  },
  // 查士标《雪景》：雾里没有虹的山、分开的天气与地气、关上的门
  xiaoxue: {
    w: 1400, h: 1100, tall: 0.82, inner: [0.01, 0.98], span: 0.56,
    motifs: [
      { file: 'xiaoxue-p1', w: 560, h: 259, size: 205, mark: { x: 0.32, y: 0.08 }, at: 0.1 },
      { file: 'xiaoxue-p2', w: 560, h: 361, size: 260, mark: { x: 0.55, y: 0.14 }, at: 0.54 },
      { file: 'xiaoxue-p3', w: 560, h: 427, size: 190, mark: { x: 0.74, y: 0.04 }, at: 0.06 },
    ],
    band: { ratio: 1.27, y: 0 },
  },
  // 樊圻《雪竹白鹭》：不出声的鹖鴠、一对虎、雪里抽叶的荔草
  daxue: {
    w: 1220, h: 1018, tall: 0.8, inner: [0.03, 0.97], span: 0.62,
    motifs: [
      { file: 'daxue-p1', w: 560, h: 376, size: 176, mark: { x: 0.37, y: 0.04 }, at: 0.08 },
      { file: 'daxue-p2', w: 560, h: 328, size: 270, mark: { x: 0.6, y: 0.04 }, at: 0.6 },
      { file: 'daxue-p3', w: 560, h: 353, size: 240, mark: { x: 0.97, y: 0.24 }, at: 0.16 },
    ],
    band: { ratio: 1.2, y: 0 },
  },
  // 张若霭《梅禽》：北飞的雁、衔枝筑巢的鹊、扬着尾巴的雉
  xiaohan: {
    w: 1400, h: 981, tall: 0.8, inner: [0.01, 0.99], span: 0.57,
    motifs: [
      { file: 'xiaohan-p1', w: 316, h: 330, size: 132, mark: { x: 0.45, y: 0.38 }, at: 0.16 },
      { file: 'xiaohan-p2', w: 560, h: 467, size: 230, mark: { x: 0.74, y: 0.2 }, at: 0.6 },
      { file: 'xiaohan-p3', w: 560, h: 438, size: 230, mark: { x: 0.985, y: 0.03 }, at: 0.08 },
    ],
    band: { ratio: 1.43, y: 0 },
  },
  // 樊圻《古木寒鸦》：抱窝的鸡、俯冲的隼、冻得结实的水泽
  dahan: {
    w: 998, h: 728, tall: 0.8, inner: [0.01, 0.95], span: 0.7,
    motifs: [
      { file: 'dahan-p1', w: 560, h: 360, size: 230, mark: { x: 0.32, y: 0.09 }, at: 0.38 },
      { file: 'dahan-p2', w: 560, h: 440, size: 122, mark: { x: 0.5, y: 0.24 }, at: 0.1 },
      { file: 'dahan-p3', w: 560, h: 191, size: 300, mark: { x: 0.42, y: 0.12 }, at: 0.78 },
    ],
    band: { ratio: 1.37, y: 0 },
  },
}

export function inkOf(term: Term): Ink | undefined {
  return INKS[term.slug]
}

/** 墨影图片的绝对网址。写进行内样式的 mask，相对网址在各浏览器里解析得不一致 */
export function inkUrl(file: string): string {
  return `url("${new URL(`${import.meta.env.BASE_URL}ink/${file}.webp`, document.baseURI).href}")`
}
