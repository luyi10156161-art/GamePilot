import type { ProductCategory } from '@/types/api'
import artBmw from '@/assets/art/bmw.jpg'
import artBmwDlx from '@/assets/art/bmw-dlx.jpg'
import artPbz from '@/assets/art/pbz.jpg'
import artTft from '@/assets/art/tft.jpg'
import artPadPro from '@/assets/art/pad-pro.jpg'
import artPadElite from '@/assets/art/pad-elite.jpg'
import artAcc from '@/assets/art/acc.jpg'
import artVision from '@/assets/art/vision.jpg'

export type GameArtTheme =
  | 'bmw'
  | 'bmw-dlx'
  | 'pbz'
  | 'tft'
  | 'pad-pro'
  | 'pad-elite'
  | 'acc'
  | 'vision'

export const THEME_LOCAL_ART: Record<GameArtTheme, string> = {
  bmw: artBmw,
  'bmw-dlx': artBmwDlx,
  pbz: artPbz,
  tft: artTft,
  'pad-pro': artPadPro,
  'pad-elite': artPadElite,
  acc: artAcc,
  vision: artVision,
}

export function resolveThemeArtUrl(theme: GameArtTheme): string {
  return THEME_LOCAL_ART[theme] || THEME_LOCAL_ART.bmw
}

const COMPOUND_PROTECTION_RE =
  /(《[^》]+》|（[^）]{1,14}）|Steam|CDKey|Xbox\s+Series|PBE|美测服|黑神话：悟空|云顶之弈|影之刃|全平台季卡|极光电竞加速器|飞智冰原狼\s*3|官方无线接收器套装|霍尔摇杆|无线游戏手柄|无线手柄|动作游戏特调|双线月卡|双线|标准版|豪华版|典藏礼包|正版|国区|国服|激活码|加速器)/g

/**
 * Segment titles into atomic semantic spans so narrow viewports wrap
 * between gaming terms instead of splitting compounds like 国/区 or 豪华/版.
 */
export function segmentProductTitle(title: string): string[] {
  if (!title) return []
  const parts: string[] = []
  let lastIndex = 0
  for (const match of title.matchAll(COMPOUND_PROTECTION_RE)) {
    const idx = match.index ?? 0
    if (idx > lastIndex) {
      parts.push(title.slice(lastIndex, idx))
    }
    parts.push(match[0])
    lastIndex = idx + match[0].length
  }
  if (lastIndex < title.length) {
    parts.push(title.slice(lastIndex))
  }
  return parts.filter(Boolean)
}

export const PROFILE_FIELD_LABELS: Record<string, string> = {
  gpu: '显卡型号',
  ram: '内存容量',
  play_style: '操作偏好',
  favorite_games: '常玩游戏',
  current_progress: '当前进度',
}

export const PROFILE_PRESET_OPTIONS = [
  { key: 'gpu', label: '显卡型号', placeholder: '例如 RTX 4060 笔记本' },
  { key: 'ram', label: '内存容量', placeholder: '例如 16G / 32G' },
  { key: 'play_style', label: '操作偏好', placeholder: '例如 手残逃课流 / 动作硬核' },
  { key: 'favorite_games', label: '常玩游戏', placeholder: '例如 黑神话：悟空, 云顶之弈' },
  { key: 'current_progress', label: '当前进度', placeholder: '例如 黑神话第二回卡在虎先锋' },
]

export function formatProfileKey(key: string): string {
  return PROFILE_FIELD_LABELS[key] || key
}

export function formatCategoryLabel(cat?: ProductCategory | string): string {
  if (cat === 'cdkey') return '正版 CDKey'
  if (cat === 'accelerator') return '游戏加速器'
  if (cat === 'peripheral') return '动作外设'
  return '平台自营'
}

export function calcDiscountPercent(orig: number, sale: number): number {
  if (!orig || orig <= sale) return 0
  return Math.round(((orig - sale) / orig) * 100)
}

export function detectGameArtTheme(
  text: string,
  category?: string,
  sku?: string,
): GameArtTheme {
  const s = `${sku || ''} ${text || ''}`.toLowerCase()
  if (s.includes('截图') || s.includes('视觉')) return 'vision'
  if (category === 'peripheral' || s.includes('手柄') || s.includes('冰原狼') || s.includes('xbox')) {
    return s.includes('xbox') || s.includes('elite') ? 'pad-elite' : 'pad-pro'
  }
  if (s.includes('黑神话') || s.includes('悟空') || s.includes('虎先锋') || s.includes('bmw')) {
    return s.includes('豪华') || s.includes('dlx') || s.includes('铜云棒') ? 'bmw-dlx' : 'bmw'
  }
  if (s.includes('影之刃') || s.includes('绝影') || s.includes('pbz')) return 'pbz'
  if (s.includes('云顶') || s.includes('pbe') || s.includes('tft')) return 'tft'
  if (category === 'accelerator' || s.includes('加速')) return 'acc'
  return 'bmw'
}

export function deriveProductCoverCaption(product: {
  sku?: string
  category?: ProductCategory | string
  game_tag?: string
  title?: string
}): string {
  const sku = (product.sku || '').toUpperCase()
  const title = product.title || ''
  if (sku === 'CDKEY-BMW-DLX' || title.includes('豪华版')) return '黑神话：悟空 豪华版'
  if (sku === 'CDKEY-BMW-STD') return '黑神话：悟空 标准版'
  if (sku === 'CDKEY-PBZ-STD') return '影之刃 典藏礼包'
  if (sku === 'ACC-TFT-PBE-30') return '云顶 PBE 双线专线'
  if (sku === 'ACC-ALL-90') return '极光全平台加速季卡'
  if (sku === 'PERIPH-PAD-ELITE' || title.toLowerCase().includes('xbox')) return 'Xbox 无线手柄套装'
  if (sku === 'PERIPH-PAD-PRO' || title.includes('冰原狼')) return '飞智冰原狼 3 霍尔版'

  if (product.category === 'peripheral') return '动作游戏特调外设'
  if (product.category === 'accelerator') return '电竞低延迟加速'
  if (product.game_tag && product.game_tag !== '通用') {
    return product.game_tag.split(',')[0]
  }
  return formatCategoryLabel(product.category)
}

export function formatGameTagDisplay(tag?: string): string {
  return (tag || '通用平台').replace(/,/g, ' / ')
}

export function detectSessionDotColor(title: string): string {
  const s = (title || '').toLowerCase()
  if (s.includes('截图')) return 'var(--color-agent-vision)'
  if (s.includes('黑神话') || s.includes('悟空') || s.includes('虎先锋')) return 'var(--color-gold)'
  if (s.includes('影之刃') || s.includes('绝影')) return 'var(--color-highlight)'
  if (s.includes('云顶') || s.includes('pbe')) return 'var(--color-link)'
  return 'var(--color-muted)'
}

export function detectTraceNodeColor(stepName: string): string {
  const s = (stepName || '').toLowerCase()
  if (s.includes('视觉') || s.includes('vl')) return 'var(--color-agent-vision)'
  if (s.includes('market') || s.includes('行情')) return 'var(--color-agent-market)'
  if (s.includes('guide') || s.includes('攻略')) return 'var(--color-agent-guide)'
  if (s.includes('commerce') || s.includes('商城')) return 'var(--color-agent-commerce)'
  return 'var(--color-highlight)'
}

export function friendlyTraceTitle(rawStep: string): string {
  return rawStep
    .replace('GameMarketAssistant', '行情与硬件代理')
    .replace('GameGuideAssistant', '攻略与配装代理')
    .replace('GameCommerceAssistant', '自营商城代理')
    .replace('->', '·')
}
