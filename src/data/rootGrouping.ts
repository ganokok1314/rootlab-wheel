import { WordEntry, WordPart } from '../types/lexicon';

export interface RootGroupMeta {
  key: string;
  display: string;
  gloss: string;
}

/**
 * Canonical root family mapping for the 100-word curated lexicon,
 * ensuring words sharing the same root (e.g. port, duct/duce, part,
 * capt/ceive/cept, ject, act, man, office/fic, nation, soci, spec,
 * differ/fer, way, person) appear consecutively in study order.
 */
const WORD_ROOT_OVERRIDE: Record<string, RootGroupMeta> = {
  // port (带、运、托) - 3 words
  important: { key: 'port', display: 'port', gloss: '带、运、托' },
  report: { key: 'port', display: 'port', gloss: '带、运、托' },
  support: { key: 'port', display: 'port', gloss: '带、运、托' },

  // duct / duce (引、导) - 3 words
  produce: { key: 'duct', display: 'duct / duce', gloss: '引导' },
  product: { key: 'duct', display: 'duct / duce', gloss: '引导' },
  reduce: { key: 'duct', display: 'duct / duce', gloss: '引导' },

  // part (部分) - 3 words
  particular: { key: 'part', display: 'part', gloss: '部分' },
  particularly: { key: 'part', display: 'part', gloss: '部分' },
  department: { key: 'part', display: 'part', gloss: '部分' },

  // office / fic (公职、做) - 3 words
  office: { key: 'office', display: 'office / fic', gloss: '公职、做' },
  official: { key: 'office', display: 'office / fic', gloss: '公职、做' },
  officer: { key: 'office', display: 'office / fic', gloss: '公职、做' },

  // capt / ceive / cept (取、拿) - 2 words
  receive: { key: 'capt', display: 'ceive / cept', gloss: '取、接纳' },
  accept: { key: 'capt', display: 'ceive / cept', gloss: '取、接纳' },

  // ject (投、掷) - 2 words
  subject: { key: 'ject', display: 'ject', gloss: '投、掷' },
  project: { key: 'ject', display: 'ject', gloss: '投、掷' },

  // act (做、行动) - 2 words
  actually: { key: 'act', display: 'act', gloss: '做、行动' },
  activity: { key: 'act', display: 'act', gloss: '做、行动' },

  // man (手、管理) - 2 words
  management: { key: 'man', display: 'man', gloss: '手、掌控' },
  manager: { key: 'man', display: 'man', gloss: '手、掌控' },

  // nation (国家、民族) - 2 words
  national: { key: 'nation', display: 'nation', gloss: '国家、民族' },
  international: { key: 'nation', display: 'nation', gloss: '国家、民族' },

  // soci (同伴、社会) - 2 words
  social: { key: 'soci', display: 'soci', gloss: '同伴、社会' },
  society: { key: 'soci', display: 'soci', gloss: '同伴、社会' },

  // spec (看、种类) - 2 words
  special: { key: 'spec', display: 'spec / special', gloss: '看、种类' },
  especially: { key: 'spec', display: 'spec / special', gloss: '看、种类' },

  // differ (分开、不同) - 2 words
  different: { key: 'differ', display: 'differ', gloss: '分开、不同' },
  difference: { key: 'differ', display: 'differ', gloss: '分开、不同' },

  // way (路) - 2 words
  always: { key: 'way', display: 'way', gloss: '路' },
  away: { key: 'way', display: 'way', gloss: '路' },

  // person (人) - 2 words
  person: { key: 'person', display: 'person', gloss: '人' },
  personal: { key: 'person', display: 'person', gloss: '人' },
};

/**
 * Fix role classification for bound roots formatted as `-root-` (like `-port-`, `-duce-`, `-ject-`)
 * or root stems formatted as `stem-` (like `soci-`, `spec-`, `struct-`, `pict-`, `doct-`).
 */
export function normalizePartRole(part: WordPart, allParts: WordPart[]): WordPart {
  if (part.morphemeId || part.role === 'whole') return part;
  const s = part.surface.trim();
  // Infix-style bound roots (-port-, -duce-, -fect-, -ject-, -cept-, -ceive-, -scribe-, -mit-, -fort-, -vent-, -cord-, -vers-, -ply-, -cess-, -fic-, -hap-, -sion-)
  if (s.startsWith('-') && s.endsWith('-') && !['-age', '-icul-', '-ual', '-ive'].includes(s)) {
    const clean = s.replaceAll('-', '').toLowerCase();
    const knownBoundRoots = new Set([
      'port', 'fect', 'duce', 'duct', 'cess', 'ject', 'ceive', 'scribe',
      'mit', 'fort', 'vent', 'cept', 'cord', 'ply', 'fic', 'vers', 'hap',
    ]);
    if (knownBoundRoots.has(clean)) {
      return { ...part, role: 'root' };
    }
  }
  // If a word has no 'root' role among its parts, promote the primary stem
  const hasRoot = allParts.some((p) => p.role === 'root');
  if (!hasRoot && part.partIndex === 0 && s.endsWith('-')) {
    return { ...part, role: 'root' };
  }
  return part;
}

export function getRootGroupForWord(word: WordEntry): RootGroupMeta {
  if (word.rootMeta) return word.rootMeta;

  const override = WORD_ROOT_OVERRIDE[word.lemma.toLowerCase()];
  if (override) return override;

  const normalizedParts = word.parts.map((p) => normalizePartRole(p, word.parts));
  const rootPart = normalizedParts.find((p) => p.role === 'root');
  if (rootPart) {
    const clean = rootPart.surface.replaceAll('-', '').toLowerCase();
    return {
      key: clean,
      display: clean,
      gloss: rootPart.gloss,
    };
  }

  if (word.kind === 'whole') {
    return {
      key: `whole:${word.lemma.toLowerCase()}`,
      display: word.lemma,
      gloss: '整词记忆',
    };
  }

  const first = normalizedParts[0];
  if (first) {
    const clean = first.surface.replaceAll('-', '').toLowerCase();
    return {
      key: clean,
      display: clean,
      gloss: first.gloss,
    };
  }

  return {
    key: word.lemma.toLowerCase(),
    display: word.lemma,
    gloss: word.synthesis,
  };
}

export interface RootGroupedWord extends WordEntry {
  rootMeta: RootGroupMeta;
}

export interface RootSection {
  meta: RootGroupMeta;
  words: RootGroupedWord[];
}

/**
 * Group and sort words by root family:
 * 1. Multi-word root families first (largest first, so shared roots appear consecutively at the top).
 * 2. Single-word root families next (by original seq).
 * 3. Whole-word (non-splittable) entries last (by original seq).
 */
export function groupWordsByRoot(words: WordEntry[]): {
  orderedWords: RootGroupedWord[];
  sections: RootSection[];
} {
  const map = new Map<string, RootSection>();

  for (const w of words) {
    const normalizedParts = w.rootMeta
      ? w.parts
      : w.parts.map((p) => normalizePartRole(p, w.parts));
    const meta = getRootGroupForWord(w);
    const enriched: RootGroupedWord = {
      ...w,
      parts: normalizedParts,
      rootMeta: meta,
    };
    const existing = map.get(meta.key);
    if (existing) {
      existing.words.push(enriched);
    } else {
      map.set(meta.key, { meta, words: [enriched] });
    }
  }

  const sections = Array.from(map.values()).sort((a, b) => {
    const aIsWhole = a.meta.key.startsWith('whole:') ? 1 : 0;
    const bIsWhole = b.meta.key.startsWith('whole:') ? 1 : 0;
    if (aIsWhole !== bIsWhole) return aIsWhole - bIsWhole;

    // Multi-word root groups first
    const aMulti = a.words.length > 1 ? 1 : 0;
    const bMulti = b.words.length > 1 ? 1 : 0;
    if (aMulti !== bMulti) return bMulti - aMulti;

    if (a.words.length !== b.words.length) {
      return b.words.length - a.words.length;
    }
    return (a.words[0]?.seq ?? 0) - (b.words[0]?.seq ?? 0);
  });

  const orderedWords: RootGroupedWord[] = [];
  for (const sec of sections) {
    orderedWords.push(...sec.words);
  }

  return { orderedWords, sections };
}
