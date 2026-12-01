export const Mastery = {
  NONE: 0,
  UNKNOWN: 1,
  FUZZY: 2,
  KNOWN: 3,
} as const;

export type MasteryValue = (typeof Mastery)[keyof typeof Mastery];

export function masteryLabel(value: number): string {
  switch (value) {
    case Mastery.KNOWN:
      return '认识';
    case Mastery.FUZZY:
      return '模糊';
    case Mastery.UNKNOWN:
      return '不认识';
    default:
      return '未学';
  }
}

export type PartRole = 'prefix' | 'root' | 'suffix' | 'combining' | 'whole';

export interface WordPart {
  surface: string;
  gloss: string;
  role: PartRole | string;
  partIndex: number;
  morphemeId?: string;
  canonical?: string;
}

export interface AudioMeta {
  voice?: string;
  gender?: string;
  region?: string;
  mood?: string;
}

export interface WordEntry {
  seq: number;
  wordId: string;
  lemma: string;
  pos: string;
  ipa: string;
  syllables: number;
  gradeBand: string;
  freqRank: number;
  meaningZh: string;
  auditSeg: string;
  verdict: string;
  reason: string;
  principles: string;
  kind: 'split' | 'whole' | string;
  synthesis: string;
  derivation: string;
  narrative: string;
  example: string;
  lifeExample?: string;
  lifeExampleZh?: string;
  audioFile?: string;
  gifFile?: string;
  audioMeta?: AudioMeta;
  rootMeta?: {
    key: string;
    display: string;
    gloss: string;
  };
  parts: WordPart[];
  extensions: string[];
}

export interface MorphemeInfo {
  form: string;
  display: string;
  gloss: string;
  role: string;
  wordCount: number;
  variants?: string;
  externalExamples?: string[];
}

export interface LexiconData {
  version: string;
  meta: Record<string, string>;
  words: WordEntry[];
  morphemes: Record<string, MorphemeInfo>;
  wordMorphemes: Record<string, string[]>;
}

export interface WordProgress {
  wordId: string;
  mastery: MasteryValue;
  reviewCount: number;
  starred: boolean;
  firstSeen: string;
  lastSeen: string;
}

export interface StudyEvent {
  wordId: string;
  action: string;
  createdAt: string;
}

export interface StudyStats {
  total: number;
  learned: number;
  known: number;
  fuzzy: number;
  unknown: number;
  starred: number;
  reviews: number;
  recentDays: number[];
}

export type LibraryFilter =
  | 'all'
  | 'unlearned'
  | 'unknown'
  | 'fuzzy'
  | 'known'
  | 'starred'
  | 'review';

export function partForm(part: WordPart): string {
  return part.morphemeId || part.surface.replaceAll('-', '').toLowerCase();
}

export function splitLabel(word: WordEntry): string {
  return word.parts.map((p) => p.surface).join(' + ');
}

export function roleColor(role: string): string {
  switch (role) {
    case 'prefix':
      return '#8BB2FF'; // Luminous Cobalt Sky
    case 'suffix':
      return '#F07D48'; // Warm Copper Terracotta
    case 'combining':
      return '#F7B7BC'; // Blush Peach Rose
    case 'whole':
      return '#FFD438'; // Solar Gold
    default:
      return '#FFD438'; // Solar Gold Root Highlight
  }
}

export function roleLabel(role: string): string {
  switch (role) {
    case 'prefix':
      return '前缀';
    case 'suffix':
      return '后缀';
    case 'combining':
      return '组合形式';
    case 'whole':
      return '整词';
    default:
      return '词根 / 词基';
  }
}

export function buildSpeechText(word: WordEntry): string {
  const partsText = word.parts
    .filter((p) => p.role !== 'whole')
    .map((p) => `${p.surface.replaceAll('-', '')}，${p.gloss}；`)
    .join('');
  let text = `${partsText}合在一起，${word.synthesis}。`;
  if (word.extensions.length > 0) {
    text += `由此推生，${word.extensions.join('；')}。`;
  }
  return text;
}
