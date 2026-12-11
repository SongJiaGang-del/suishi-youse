/**
 * 画中设色：给节气配一幅题材对得上的古画，读出画里物候那一块用了哪几种颜色（palette），
 * 再在画里找出最接近节气色的一处（x、y、hex、de，节气页“在画上寻色”起初圈的就是它）。
 *
 * 画都来自克利夫兰艺术博物馆（The Cleveland Museum of Art）的开放藏品，
 * 馆方以 Open Access 方式开放，图像为 CC0。一共二十四幅，每个节气一幅：
 * 张若霭《花鸟册》里的五开，加上另外十九幅宋元明清的册页和立轴。
 *
 * 题名：馆方给了中文题名的照录（转成简体），没有的据馆方英文题名意译，都不一定是画上原题。
 * 册页里没有单独题名的几开（张若霭、樊圻、边寿民，萧云从的“冬景”），小题是据画面内容拟的。
 *
 * 配画只看题材：画的是这个节气的物候、花木或景致，才配给这个节气；颜色对不对得上不作为条件。
 * 取色点是用程序（scripts/pick_subject.py）在画里的“主体”上找出来的：先框出花、叶、果、雪这些主体，
 * 把绢和纸的底子（与整幅画中位色相差很小的像素）剔掉，再把图缩到 300 像素宽，取主体占满的小块平均色，
 * 与节气色算 CIEDE2000 色差，取最接近的一处。subject 写明取的是什么。差多少就写多少。
 * 色带是 scripts/read_palette.py 读出的：物候那一块剔掉底子，在 Lab 里聚类，相近的并成一类，最多五种。
 * marks 是画上的物候标注：只有画里真画了的才链到三候里的某一候，其余只标出是什么。
 *
 * 网页用图都裁掉了裱边；樊圻册页的几开连对开的题跋一起裁掉了。
 * 标了 detail 的五幅是长立轴，只截了原画的一段。
 */

export type Format = '册页' | '立轴'

export interface Painting {
  /** 馆方藏品号，也是图片文件名 */
  acc: string
  /** 画家；不知名的写“佚名” */
  artist: string
  /** 生卒年 */
  years?: string
  dynasty: string
  /** 创作年代 */
  date: string
  /** 作品名；册页是整本册子的名字 */
  work: string
  /** 册页里的第几开；馆方没有给出次序的不写 */
  leaf?: number
  format: Format
  /** 这一幅的中文题名 */
  name: string
  /** 馆方英文题名 */
  subtitle: string
  medium: string
  /** 网页图只是原画的局部 */
  detail?: boolean
  /** 网页图的像素尺寸，用来预留版面 */
  w: number
  h: number
}

export interface Mark {
  /** 位置，占画面宽、高的百分比 */
  x: number
  y: number
  /** 这一处是什么 */
  label: string
  /** 一句说明：它和节气的关系 */
  note?: string
  /** 对得上三候里的第几候（0 起）；只有画里真画了的才写，不硬配 */
  pentad?: 0 | 1 | 2
}

export interface Swatch {
  hex: string
  share: number
}

export interface Plate {
  /** 节气序号，1–24，自立春起 */
  term: number
  /** 配的是哪幅画（藏品号） */
  acc: string
  /** 为什么是这幅画：题材与节气的关系 */
  why: string
  /** 取色取的是画里的什么（花瓣、叶、雪……），不是绢和纸的底子 */
  subject: string
  /** 画上的物候标注：指给读者看，画里哪里对得上这个节气 */
  marks: Mark[]
  /** 取色点在画面上的位置，百分比 */
  x: number
  y: number
  /** 画中实取的颜色 */
  hex: string
  /** 与节气色的 CIEDE2000 色差 */
  de: number
  /** 读色读的是画里的什么（物候那一块） */
  paletteOf: string
  /**
   * 画中设色：物候那一块用了哪几种颜色（scripts/read_palette.py 读出），按所占比例从大到小，最多五种。
   * share 是百分比，合计约 100。水墨、淡设色的画只读得出一两种，不凑数。
   */
  palette: Swatch[]
  /** 裁成竖幅小图时的焦点，百分比 */
  focus: [number, number]
}

export const HOLDER = '克利夫兰艺术博物馆'
export const LICENSE = 'CC0'

/** 张若霭《花鸟册》的一开 */
function zhang(leaf: number, letter: string, name: string, subtitle: string, h: number): Painting {
  return {
    acc: `1967.193.${letter}`,
    artist: '张若霭',
    years: '1713–1746',
    dynasty: '清',
    date: '18 世纪',
    work: '花鸟册',
    leaf,
    format: '册页',
    name,
    subtitle,
    medium: '纸本设色',
    w: 900,
    h,
  }
}

/** 樊圻《山水花鸟图册》的一开 */
function fan(leaf: number, name: string, w: number, h: number): Painting {
  return {
    acc: `1975.22.${leaf}`,
    artist: '樊圻',
    years: '1616–1694 以后',
    dynasty: '清',
    date: '1650 年代初',
    work: '山水花鸟图册',
    leaf,
    format: '册页',
    name,
    subtitle: `Album of Miscellaneous Subjects, Leaf ${leaf}`,
    medium: '绢本设色',
    w,
    h,
  }
}

export const PAINTINGS: Painting[] = [
  zhang(3, 'c', '锦葵', 'mallow flowers', 651),
  zhang(4, 'd', '石竹', 'Pinks', 646),
  zhang(5, 'e', '牡丹', 'Peony', 649),
  zhang(6, 'f', '蔷薇', 'Rose', 651),
  zhang(10, 'j', '梅禽', 'Bird with Plum Blossoms', 645),

  fan(2, '江村酒旗', 708, 504),
  fan(6, '月柳鸣蝉', 505, 361),
  fan(7, '稻叶秋虫', 499, 361),
  fan(9, '古木寒鸦', 499, 364),
  fan(10, '雪竹白鹭', 714, 509),

  {
    acc: '1955.302.4',
    artist: '萧云从',
    years: '1596–1673',
    dynasty: '清',
    date: '1668 年',
    work: '山水图册',
    format: '册页',
    name: '春景',
    subtitle: 'Album of Seasonal Landscapes: Spring Landscape',
    medium: '纸本淡设色',
    w: 621,
    h: 841,
  },
  {
    acc: '1952.285',
    artist: '马麟',
    years: '约 1185–1260 以后',
    dynasty: '南宋',
    date: '13 世纪中叶',
    work: '飞雁山水',
    format: '册页',
    name: '飞雁山水',
    subtitle: 'Landscape with Flying Geese',
    medium: '绢本淡设色',
    w: 560,
    h: 548,
  },
  {
    acc: '1974.31',
    artist: '殷宏',
    years: '约 1430–约 1500',
    dynasty: '明',
    date: '15 世纪末至 16 世纪初',
    work: '春柳聚禽图',
    format: '立轴',
    name: '春柳聚禽图',
    subtitle: 'Birds Gather under the Spring Willow',
    medium: '绢本设色',
    w: 704,
    h: 893,
  },
  {
    acc: '1967.192',
    artist: '恽寿平',
    years: '1633–1690',
    dynasty: '清',
    date: '1685 年',
    work: '芍药图',
    format: '立轴',
    name: '芍药图',
    subtitle: 'Herbaceous Peony',
    medium: '绢本设色',
    w: 544,
    h: 900,
  },
  {
    acc: '1999.6',
    artist: '虚谷',
    years: '1823–1896',
    dynasty: '清',
    date: '约 1888–1889 年',
    work: '枇杷图',
    format: '立轴',
    name: '枇杷图',
    subtitle: 'Pipa (Loquats)',
    medium: '纸本设色',
    detail: true,
    w: 415,
    h: 451,
  },
  {
    acc: '1915.116',
    artist: '佚名',
    dynasty: '明',
    date: '1368–1644 年',
    work: '花石图',
    format: '立轴',
    name: '花石图',
    subtitle: 'Flowers and Rocks',
    medium: '绢本设色',
    detail: true,
    w: 261,
    h: 504,
  },
  {
    acc: '1999.260.f',
    artist: '边寿民',
    years: '1684–1752',
    dynasty: '清',
    date: '18 世纪上半叶',
    work: '书画册',
    format: '册页',
    name: '芦雁',
    subtitle: 'Album of Calligraphy and Paintings',
    medium: '纸本设色',
    w: 900,
    h: 608,
  },
  {
    acc: '1972.42',
    artist: '黎简',
    years: '活动于 18 世纪后半叶',
    dynasty: '清',
    date: '1788 年',
    work: '白云红树图',
    format: '立轴',
    name: '白云红树图',
    subtitle: 'White Clouds and Red Trees',
    medium: '绢本设色',
    detail: true,
    w: 368,
    h: 500,
  },
  {
    acc: '1955.302.8',
    artist: '萧云从',
    years: '1596–1673',
    dynasty: '清',
    date: '1668 年',
    work: '山水图册',
    format: '册页',
    name: '冬景',
    subtitle: 'Album of Seasonal Landscapes, Leaf H',
    medium: '纸本淡设色',
    w: 629,
    h: 841,
  },
  {
    acc: '1982.68.3',
    artist: '华嵒',
    years: '1682–约 1765',
    dynasty: '清',
    date: '1745 年',
    work: '诗意山水册',
    format: '册页',
    name: '采菊东篱',
    subtitle: 'Album of Landscape Paintings Illustrating Old Poems: Man with a Staff Admires Chrysanthemums at a Fence',
    medium: '纸本淡设色',
    w: 900,
    h: 761,
  },
  {
    acc: '1955.37.11',
    artist: '查士标',
    years: '1615–1698',
    dynasty: '清',
    date: '1684 年',
    work: '四季山水图册',
    format: '册页',
    name: '雪景',
    subtitle: 'Landscape Album in Various Styles: Snowy Landscape',
    medium: '纸本淡设色',
    w: 900,
    h: 704,
  },
  {
    acc: '1974.26',
    artist: '王冕',
    years: '1287–1359',
    dynasty: '元',
    date: '14 世纪',
    work: '月下梅花',
    format: '立轴',
    name: '月下梅花',
    subtitle: 'A Prunus in the Moonlight',
    medium: '绢本水墨',
    w: 500,
    h: 867,
  },
  {
    acc: '1970.76',
    artist: '吕文英',
    years: '活动于 15 世纪末至 16 世纪初',
    dynasty: '明',
    date: '约 1480–1507 年',
    work: '江村风雨图',
    format: '立轴',
    name: '江村风雨图',
    subtitle: 'River Village in a Rainstorm',
    medium: '绢本淡设色',
    w: 529,
    h: 880,
  },
  {
    acc: '1997.100',
    artist: '沈周',
    years: '1427–1509',
    dynasty: '明',
    date: '1468 年',
    work: '黄菊丹桂图',
    format: '立轴',
    name: '黄菊丹桂图',
    subtitle: 'Yellow Chrysanthemums and Red Osmanthus in the Style of Wang Yuan',
    // 馆方著录的材质是“ink on paper”，但图上的花叶明明有颜色，这里照画面写
    medium: '纸本设色',
    detail: true,
    w: 324,
    h: 450,
  },
]

export const PLATES: Plate[] = [
  {
    term: 1,
    acc: '1955.302.4',
    why: '立春是春天的第一个节气。这一开是萧云从四季山水里的春景：山坡刚泛出青绿，溪边的梅树开着白花。馆方的说明也提到，是画上的梅花点明了早春。',
    subject: '山坡新绿',
    x: 40.0,
    y: 6.9,
    hex: '#A8B2A5',
    de: 18.6,
    paletteOf: '早春的山坡',
    palette: [{ hex: '#87887B', share: 50 }, { hex: '#9EA89C', share: 38 }, { hex: '#65655A', share: 12 }],
    marks: [
      { x: 24, y: 62, label: '溪水', pentad: 0, note: '溪水不再结冰，对着“东风解冻”' },
      { x: 70, y: 40, label: '梅花', note: '画上点明早春的，是这几树梅花' },
    ],
    focus: [50, 50],
  },
  {
    term: 2,
    acc: '1952.285',
    why: '雨水三候：獭祭鱼，候雁北，草木萌动。第二候说的是大雁往北飞回去。这一开的远山上空正有一行雁，馆方说它画的是江南的春天。',
    subject: '汀洲草木',
    x: 57.0,
    y: 87.8,
    hex: '#6D5B3E',
    de: 45.7,
    paletteOf: '汀洲与归雁',
    palette: [{ hex: '#61503A', share: 100 }],
    marks: [
      { x: 21, y: 21, label: '雁', pentad: 1, note: '一行雁往北飞' },
      { x: 36, y: 32, label: '雁', pentad: 1 },
    ],
    focus: [100, 50],
  },
  {
    term: 3,
    acc: '1967.193.f',
    why: '古人说“二十四番花信风”，每个节气三候，各有一种花应时而开。惊蛰的三候依次是桃花、棣棠、蔷薇，这一开画的正是蔷薇。',
    subject: '蔷薇花瓣',
    x: 32.0,
    y: 16.6,
    hex: '#BB8389',
    de: 10.3,
    paletteOf: '蔷薇',
    palette: [{ hex: '#AA6B74', share: 37 }, { hex: '#894E5C', share: 27 }, { hex: '#4D6139', share: 19 }, { hex: '#8A775F', share: 9 }, { hex: '#384637', share: 8 }],
    marks: [
      { x: 27, y: 30, label: '蔷薇花', note: '花信风里惊蛰三候是桃、棣棠、蔷薇；这一开画的是第三种' },
    ],
    focus: [50, 50],
  },
  {
    term: 4,
    acc: '1974.31',
    why: '春分前后，柳条抽青，花开了，鸟也多起来。这幅画题为“春柳聚禽”：一株垂柳底下，孔雀、喜鹊和各种小鸟聚在一处，所以它又叫“百鸟朝孔雀”。',
    subject: '垂柳枝叶',
    x: 25.0,
    y: 17.3,
    hex: '#BCA274',
    de: 20.0,
    paletteOf: '柳下的花鸟',
    palette: [{ hex: '#A08058', share: 38 }, { hex: '#524A3C', share: 27 }, { hex: '#595F44', share: 21 }, { hex: '#747556', share: 7 }, { hex: '#BFA78F', share: 7 }],
    marks: [
      { x: 10, y: 12, label: '垂柳', note: '柳条抽青' },
      { x: 41, y: 22, label: '聚禽', note: '树下聚着孔雀、喜鹊和小鸟' },
    ],
    focus: [50, 50],
  },
  {
    term: 5,
    acc: '1975.22.2',
    why: '杜牧写清明：“借问酒家何处有，牧童遥指杏花村。”馆方推测，这一开画的可能就是这两句诗：水边的竹林上头，挑出一面酒旗。',
    subject: '雨后远山',
    x: 15.7,
    y: 36.9,
    hex: '#BCA486',
    de: 24.9,
    paletteOf: '雨后的山与柳',
    palette: [{ hex: '#756654', share: 71 }, { hex: '#817B5D', share: 15 }, { hex: '#C0A282', share: 9 }, { hex: '#4C443A', share: 5 }],
    marks: [
      { x: 28, y: 61, label: '酒旗', note: '“牧童遥指杏花村”' },
      { x: 12, y: 43, label: '远山', note: '雨后的山色' },
    ],
    focus: [40, 50],
  },
  {
    term: 6,
    acc: '1967.193.e',
    why: '牡丹在谷雨前后开，所以又叫“谷雨花”。花信风里，谷雨一候就是牡丹；民间也说“谷雨三朝看牡丹”。',
    subject: '牡丹叶',
    x: 66.7,
    y: 44.0,
    hex: '#88944E',
    de: 8.4,
    paletteOf: '牡丹的花与叶',
    palette: [{ hex: '#506939', share: 38 }, { hex: '#848C51', share: 23 }, { hex: '#9D544A', share: 16 }, { hex: '#B67759', share: 15 }, { hex: '#364A33', share: 9 }],
    marks: [
      { x: 20, y: 50, label: '牡丹', note: '花信风里，谷雨一候就是牡丹' },
    ],
    focus: [50, 50],
  },
  {
    term: 7,
    acc: '1967.192',
    why: '民间说“谷雨三朝看牡丹，立夏三朝看芍药”：牡丹开过，接着开的就是芍药。芍药又叫“殿春”，是春天最后开的花，它开完，夏天就到了。谷雨配的是牡丹，立夏就配恽寿平的这幅芍药。要说明的是，画上的题款写的是“乙丑秋日”，是秋天题的；馆方还说，这几朵花画得有些萎、有些淡，或许寄托着画家作为明遗民的心事。',
    subject: '芍药叶',
    x: 70.7,
    y: 64.1,
    hex: '#978C55',
    de: 26.8,
    paletteOf: '芍药的花与叶',
    palette: [{ hex: '#B09857', share: 49 }, { hex: '#887C42', share: 35 }, { hex: '#696636', share: 8 }, { hex: '#EFDDC9', share: 8 }],
    marks: [
      { x: 31, y: 36, label: '白芍药', note: '“立夏三朝看芍药”' },
      { x: 72, y: 48, label: '粉紫芍药', note: '芍药又叫“殿春”，开在春天的末尾' },
      { x: 90, y: 13, label: '题款', note: '恽寿平自题仿北宋没骨花，落款“乙丑秋日”' },
    ],
    focus: [50, 50],
  },
  {
    term: 8,
    acc: '1967.193.d',
    why: '石竹五六月开花，花期正对着小满。花瓣边缘像用剪刀剪过，一丛里常常开出好几种颜色。',
    subject: '石竹花瓣',
    x: 58.0,
    y: 59.5,
    hex: '#D19F5A',
    de: 13.1,
    paletteOf: '石竹',
    palette: [{ hex: '#8F9147', share: 24 }, { hex: '#56693D', share: 23 }, { hex: '#939773', share: 20 }, { hex: '#854645', share: 17 }, { hex: '#BC9085', share: 16 }],
    marks: [
      { x: 61, y: 60, label: '石竹', note: '五六月开花' },
    ],
    focus: [50, 50],
  },
  {
    term: 9,
    acc: '1999.6',
    why: '枇杷秋天开花，初夏结果，果子由青转黄，江南一带正好在芒种前后上市。虚谷画的是一树熟了的枇杷。',
    subject: '枇杷果',
    x: 34.7,
    y: 36.2,
    hex: '#DDB18D',
    de: 12.6,
    paletteOf: '枇杷',
    palette: [{ hex: '#D9AD93', share: 33 }, { hex: '#B4A796', share: 27 }, { hex: '#948879', share: 20 }, { hex: '#736C60', share: 13 }, { hex: '#4C4940', share: 8 }],
    marks: [
      { x: 33, y: 43, label: '枇杷', note: '初夏结果' },
    ],
    focus: [0, 50],
  },
  {
    term: 10,
    acc: '1915.116',
    why: '石榴在农历五月开花，古人把五月叫作“榴月”，夏至就在这个月里。画上最高的一枝是开着红花的石榴；馆方说，这幅画画的是初夏。',
    subject: '石榴花',
    x: 79.7,
    y: 66.3,
    hex: '#7C352D',
    de: 15.8,
    paletteOf: '石榴花',
    palette: [{ hex: '#5C4221', share: 61 }, { hex: '#6F3424', share: 39 }],
    marks: [
      { x: 77, y: 63, label: '石榴花', note: '农历五月是“榴月”' },
    ],
    focus: [50, 20],
  },
  {
    term: 11,
    acc: '1967.193.c',
    why: '锦葵是盛夏的花，从入夏一直开到秋初。花色粉里带一点紫，和藕荷是一路颜色。',
    subject: '锦葵花瓣',
    x: 17.3,
    y: 32.7,
    hex: '#D8ADAA',
    de: 7.2,
    paletteOf: '锦葵',
    palette: [{ hex: '#CCA499', share: 53 }, { hex: '#E4CFBF', share: 16 }, { hex: '#BC8283', share: 15 }, { hex: '#AD6872', share: 10 }, { hex: '#858D56', share: 5 }],
    marks: [
      { x: 17, y: 36, label: '锦葵', note: '盛夏的花' },
    ],
    focus: [50, 50],
  },
  {
    term: 12,
    acc: '1970.76',
    why: '大暑三候：腐草为萤，土润溽暑，大雨时行。最后一候说的是这时节常有又急又大的雷雨。这幅画画的正是一场暴雨：斜风急雨打在江边的村子上，树都吹弯了，两个人顶着雨赶路。馆方说，窗里还有个孩子在往外看。',
    subject: '风中的树',
    x: 69.3,
    y: 40.3,
    hex: '#88714F',
    de: 25.0,
    paletteOf: '风雨中的树',
    palette: [{ hex: '#413B2F', share: 100 }],
    marks: [
      { x: 14, y: 22, label: '斜风急雨', pentad: 2, note: '对着“大雨时行”' },
      { x: 40, y: 45, label: '被风吹弯的树' },
    ],
    focus: [65, 72],
  },
  {
    term: 13,
    acc: '1975.22.6',
    why: '立秋三候：凉风至，白露降，寒蝉鸣。这一开画的是月下柳枝上的一只蝉，旁边飞着两只蜂。馆方说，对开的题跋写的也是秋天到了。',
    subject: '柳叶',
    x: 20.0,
    y: 73.8,
    hex: '#9E9A60',
    de: 11.9,
    paletteOf: '秋柳',
    palette: [{ hex: '#818653', share: 65 }, { hex: '#9F9765', share: 13 }, { hex: '#676C3E', share: 10 }, { hex: '#A48F73', share: 6 }, { hex: '#686150', share: 6 }],
    marks: [
      { x: 30, y: 40, label: '柳枝上的蝉', pentad: 2, note: '对着“寒蝉鸣”' },
    ],
    focus: [20, 50],
  },
  {
    term: 14,
    acc: '1975.22.7',
    why: '处暑三候的最后一候是“禾乃登”，说的是谷子熟了。这一开画的是快熟的稻子，叶子已经发黄，上面停着一只秋虫。',
    subject: '稻叶',
    x: 24.3,
    y: 18.9,
    hex: '#CEA46B',
    de: 3.9,
    paletteOf: '将熟的稻子',
    palette: [{ hex: '#C69F65', share: 67 }, { hex: '#A38555', share: 12 }, { hex: '#BA9885', share: 12 }, { hex: '#937A63', share: 4 }, { hex: '#9F6F49', share: 4 }],
    marks: [
      { x: 35, y: 60, label: '发黄的稻叶', pentad: 2, note: '对着“禾乃登”' },
      { x: 45, y: 35, label: '秋虫' },
    ],
    focus: [45, 50],
  },
  {
    term: 15,
    acc: '1999.260.f',
    why: '白露三候：鸿雁来，玄鸟归，群鸟养羞。头一候就是大雁南来。边寿民以画芦雁出名，这一开画的正是芦苇丛里的几只雁。',
    subject: '芦荡水面',
    x: 35.0,
    y: 90.1,
    hex: '#C0AF9E',
    de: 21.6,
    paletteOf: '芦荡',
    palette: [{ hex: '#BCAA99', share: 60 }, { hex: '#776C65', share: 20 }, { hex: '#96877C', share: 10 }, { hex: '#DB917D', share: 5 }, { hex: '#4E4441', share: 4 }],
    marks: [
      { x: 72, y: 16, label: '雁', pentad: 0, note: '对着“鸿雁来”' },
      { x: 22, y: 62, label: '雁', pentad: 0 },
    ],
    focus: [60, 50],
  },
  {
    term: 16,
    acc: '1997.100',
    why: '秋分前后桂花开，所以农历八月又叫“桂月”。这幅画上半是一株丹桂，枝上停着两只鸟，下半是石边的黄菊。馆方说，菊花和丹桂都在秋天开，丹桂的花是深橙色的，有甜香。网页上只截了上半的桂树。',
    subject: '桂枝',
    x: 35.3,
    y: 66.9,
    hex: '#AC8D7D',
    de: 17.8,
    paletteOf: '丹桂',
    palette: [{ hex: '#9D998B', share: 80 }, { hex: '#807869', share: 11 }, { hex: '#AE9889', share: 8 }],
    marks: [
      { x: 35, y: 38, label: '丹桂', note: '农历八月又叫“桂月”' },
    ],
    focus: [50, 35],
  },
  {
    term: 17,
    acc: '1982.68.3',
    why: '寒露三候的最后一候是“菊有黄华”：菊花到这时开得正盛，重阳登高赏菊，也多落在寒露前后。这一开是华嵒画的陶渊明诗意，画上自题的就是陶渊明《饮酒》里“结庐在人境”那一首：一位高士拄杖走过林间，篱笆下开着一丛橙黄的菊花，正是“采菊东篱下，悠然见南山”。',
    subject: '菊叶',
    x: 69.7,
    y: 87.4,
    hex: '#89877D',
    de: 27.1,
    paletteOf: '篱下的菊丛',
    palette: [{ hex: '#AAA599', share: 42 }, { hex: '#8C8679', share: 31 }, { hex: '#DFB49D', share: 13 }, { hex: '#6D675A', share: 7 }, { hex: '#DA8E72', share: 7 }],
    marks: [
      { x: 45, y: 91, label: '篱下的菊花', pentad: 2, note: '对着“菊有黄华”' },
      { x: 41, y: 55, label: '拄杖的高士', note: '画的是陶渊明“采菊东篱下”' },
      { x: 10, y: 50, label: '题诗', note: '华嵒自题陶渊明《饮酒》' },
    ],
    focus: [50, 70],
  },
  {
    term: 18,
    acc: '1972.42',
    why: '霜降前后，树叶经霜变红。这幅画题为“白云红树”：白云绕着青绿的山，山脚下是一片红树，正是深秋。',
    subject: '经霜的红叶',
    x: 20.3,
    y: 74.8,
    hex: '#A45F4B',
    de: 3.5,
    paletteOf: '经霜的红树',
    palette: [{ hex: '#965F47', share: 56 }, { hex: '#A17F56', share: 41 }, { hex: '#6D4830', share: 3 }],
    marks: [
      { x: 45, y: 68, label: '经霜的红树', pentad: 1, note: '对着“草木黄落”' },
    ],
    focus: [50, 50],
  },
  {
    term: 19,
    acc: '1955.302.8',
    why: '立冬是冬天的开始，多在农历十月前后。这一开出自萧云从的四季山水，和立春那一开是同一本册子。画家在画上自题了一首冬日的诗，落款“戊申十月”，写明了画的就是十月：远山青灰，松色苍苍，亭前一株梅已经开了。诗里说“梅花又放亭前树”，这是十月小阳春的景象。',
    subject: '松针',
    x: 77.3,
    y: 55.4,
    hex: '#83857B',
    de: 9.0,
    paletteOf: '冬日的山与松',
    palette: [{ hex: '#9A9382', share: 49 }, { hex: '#7F7869', share: 27 }, { hex: '#676254', share: 14 }, { hex: '#504C40', share: 6 }, { hex: '#D19F7F', share: 4 }],
    marks: [
      { x: 52, y: 13, label: '题诗', note: '落款“戊申十月”，画的是十月的冬日' },
      { x: 30, y: 72, label: '亭前的梅', note: '诗里说“梅花又放亭前树”' },
      { x: 82, y: 75, label: '屋里的人', note: '冬日闭门，独坐自适' },
    ],
    focus: [55, 55],
  },
  {
    term: 20,
    acc: '1955.37.11',
    why: '小雪是一年里头一个以雪为名的节气。这一开是查士标四季山水里的雪景：几株枯树，一面山石，一个人站在雪地里。',
    subject: '留白的雪地',
    x: 59.3,
    y: 59.1,
    hex: '#D5CCB6',
    de: 12.5,
    paletteOf: '雪地',
    palette: [{ hex: '#C8BDA7', share: 75 }, { hex: '#9B9381', share: 18 }, { hex: '#7D7868', share: 7 }],
    marks: [
      { x: 15, y: 12, label: '阴沉的天色', pentad: 2, note: '对着“闭塞而成冬”' },
      { x: 72, y: 75, label: '雪地里的人' },
    ],
    focus: [45, 50],
  },
  {
    term: 21,
    acc: '1975.22.10',
    why: '到了大雪，雪下得大了，也积得住了。这一开画的是压着雪的竹子，南天竹的红果裹在冰凌里，底下站着两只白鹭。',
    subject: '白鹭',
    x: 31.3,
    y: 69.6,
    hex: '#B9AA96',
    de: 15.8,
    paletteOf: '雪竹与白鹭',
    palette: [{ hex: '#7B6D58', share: 51 }, { hex: '#BCA78D', share: 49 }],
    marks: [
      { x: 30, y: 15, label: '压雪的竹' },
      { x: 35, y: 55, label: '白鹭' },
      { x: 22, y: 32, label: '南天竹的果' },
    ],
    focus: [35, 50],
  },
  {
    term: 22,
    acc: '1974.26',
    why: '从冬至起“数九”。旧时有“九九消寒图”：画一枝素梅，八十一个花瓣，每天染一瓣，染完就出了九，春天也到了。王冕以画墨梅出名，这是他的一幅月下梅花。',
    subject: '墨梅枝干',
    x: 50.3,
    y: 86.7,
    hex: '#453F36',
    de: 10.9,
    paletteOf: '墨梅',
    palette: [{ hex: '#605340', share: 100 }],
    marks: [
      { x: 15, y: 25, label: '月' },
      { x: 50, y: 30, label: '梅', note: '“九九消寒图”画的就是一枝素梅' },
    ],
    focus: [50, 30],
  },
  {
    term: 23,
    acc: '1967.193.j',
    why: '花信风从小寒数起，第一候就是梅花。一年里最冷的时候，它最先开。',
    subject: '梅枝',
    x: 77.3,
    y: 40.9,
    hex: '#7D6355',
    de: 20.4,
    paletteOf: '梅枝',
    palette: [{ hex: '#816F59', share: 31 }, { hex: '#96856C', share: 28 }, { hex: '#AF867B', share: 19 }, { hex: '#C5A499', share: 11 }, { hex: '#635240', share: 11 }],
    marks: [
      { x: 80, y: 35, label: '梅花', note: '花信风从小寒数起，头一候是梅花' },
      { x: 43, y: 27, label: '枝头的鸟' },
    ],
    focus: [50, 50],
  },
  {
    term: 24,
    acc: '1975.22.9',
    why: '大寒的节气色叫鸦青，就是乌鸦羽毛的颜色。这一开画的正是黄昏时落在老树上的寒鸦，冬天的山野已是一片赭黄。',
    subject: '寒鸦羽毛',
    x: 47.0,
    y: 24.2,
    hex: '#4E483E',
    de: 10.6,
    paletteOf: '寒鸦',
    palette: [{ hex: '#98886D', share: 69 }, { hex: '#6B604B', share: 24 }, { hex: '#474032', share: 6 }],
    marks: [
      { x: 47, y: 26, label: '寒鸦', note: '大寒色叫鸦青' },
      { x: 12, y: 28, label: '老树' },
    ],
    focus: [35, 50],
  },
]

/**
 * 图片地址。图都存在 public/album/，断网也能显示。
 * 原始来源：https://openaccess-cdn.clevelandart.org/{藏品号}/{藏品号}_web.jpg
 */
export function paintingImage(p: Painting): string {
  return `${import.meta.env.BASE_URL}album/${p.acc}_web.jpg`
}

/** 首页笺面用的小图（高 480px 的 webp，由 `npm run thumbs` 生成） */
export function paintingThumb(p: Painting): string {
  return `${import.meta.env.BASE_URL}album/thumb/${p.acc}.webp`
}

/** 馆方的藏品页 */
export function paintingPage(p: Painting): string {
  return `https://clevelandart.org/art/${p.acc}`
}

/** 这个节气配的画；还没有配到就是 undefined */
export function plateOfTerm(index: number): Plate | undefined {
  return PLATES.find((p) => p.term === index)
}

const BY_ACC = new Map(PAINTINGS.map((p) => [p.acc, p]))

export function paintingOfPlate(plate: Plate): Painting {
  const p = BY_ACC.get(plate.acc)
  if (!p) throw new Error(`没有藏品号为 ${plate.acc} 的画`)
  return p
}

const ORDINALS = ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十']

/** “第六开”；馆方没有给出次序的册页和立轴返回空串 */
export function leafLabel(p: Painting): string {
  return p.leaf ? `第${ORDINALS[p.leaf - 1]}开` : ''
}

/** 一行说清是哪幅画：樊圻《山水花鸟图册》第六开 / 萧云从《山水图册·春景》 / 虚谷《枇杷图》（局部） */
export function paintingLabel(p: Painting): string {
  const title = p.leaf || p.name === p.work ? `《${p.work}》${leafLabel(p)}` : `《${p.work}·${p.name}》`
  return `${p.artist}${title}${p.detail ? '（局部）' : ''}`
}

/** 色差的说法：差多少就说多少 */
export function closeness(de: number): string {
  if (de <= 3) return '几乎同色'
  if (de <= 7) return '相近'
  if (de <= 10) return '略有出入'
  if (de <= 20) return '只得其意'
  return '相去甚远'
}
