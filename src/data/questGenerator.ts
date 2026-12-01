import { resolvePrimaryRootIndex } from '../components/WordAssemblyHero';
import { RootGroupedWord, RootSection } from './rootGrouping';
import { shortMeaning, WORD_EXTRAS } from './wordExtras100';
import { MorphemeInfo, partForm, WordPart } from '../types/lexicon';

export interface QuestPartToken {
  key: string;
  surface: string;
  gloss: string;
  role: string;
  isPrimary: boolean;
}

export interface QuestForgeTile {
  key: string;
  surface: string;
  gloss: string;
  role: string;
}

export interface QuestForgeWord {
  word: RootGroupedWord;
  primaryRootIdx: number;
  parts: QuestPartToken[];
  requiredTileKeys: string[];
  bridge: string;
  exampleEn: string;
  exampleZh: string;
}

export interface QuestAssemblyItem {
  poolId: string;
  key: string;
  surface: string;
  gloss: string;
  role: string;
}

export interface QuestChoiceOption {
  label: string;
  sub: string;
  speakText?: string;
}

export interface QuestChallenge {
  id: string;
  type: 'assembly' | 'choice';
  kind: 'assembly' | 'context' | 'formula' | 'visual';
  badge: string;
  prompt: string;
  subPrompt?: string;
  targetWord?: RootGroupedWord;
  answerSequence?: QuestPartToken[];
  pool?: QuestAssemblyItem[];
  formula?: QuestPartToken[];
  visualWord?: RootGroupedWord;
  options?: QuestChoiceOption[];
  answerIndex?: number;
}

export interface QuestStage {
  id: string;
  stageNum: number;
  rootKey: string;
  rootDisplay: string;
  title: string;
  coreMeaning: string;
  originHint: string;
  xpReward: number;
  offsetX: number;
  familyWords: RootGroupedWord[];
  forgeWords: QuestForgeWord[];
  forgeTiles: QuestForgeTile[];
  challenges: QuestChallenge[];
}

function hashSeed(str: string): number {
  let h = 2166136261;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function createRng(seedStr: string): () => number {
  let a = hashSeed(seedStr) || 1;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function seededShuffle<T>(items: T[], rng: () => number): T[] {
  const arr = [...items];
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}

function cleanSurface(surface: string): string {
  return surface.replaceAll('-', '').trim().toLowerCase();
}

function makePartKey(part: WordPart): string {
  const roleGroup =
    part.role === 'prefix'
      ? 'prefix'
      : part.role === 'suffix' || part.role === 'combining'
      ? 'suffix'
      : 'root';
  return `${roleGroup}:${part.surface.trim().toLowerCase()}`;
}

function resolvePartGloss(
  part: WordPart,
  sectionGloss: string,
  morphemeLookup: (form: string) => MorphemeInfo | null
): string {
  const raw = (part.gloss || '').trim();
  const clean = cleanSurface(part.surface);
  if (raw && raw.toLowerCase() !== clean) {
    return raw;
  }
  const info = morphemeLookup(partForm(part));
  if (info?.gloss && info.gloss.toLowerCase() !== clean) {
    return info.gloss;
  }
  return sectionGloss || raw || clean;
}

function buildBridgeText(parts: QuestPartToken[], word: RootGroupedWord): string {
  const sum = parts.map((p) => `${p.surface} (${p.gloss})`).join(' + ');
  const synth = word.synthesis || shortMeaning(word.pos, word.meaningZh);
  return `${sum} → ${synth}`;
}

function getWordExample(word: RootGroupedWord): { en: string; zh: string } {
  const extra = WORD_EXTRAS[word.wordId];
  const en =
    word.lifeExample ||
    extra?.exampleEn ||
    word.example ||
    `Learn the root pattern in "${word.lemma}".`;
  const zh =
    word.lifeExampleZh ||
    extra?.exampleZh ||
    word.synthesis ||
    shortMeaning(word.pos, word.meaningZh);
  return { en, zh };
}

function maskWordInSentence(sentence: string, lemma: string): string {
  if (!sentence) return '';
  if (sentence.includes('<c>')) {
    return sentence.replace(/<c>.*?<\/c>/gi, '______');
  }
  const escaped = lemma.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const regex = new RegExp(`\\b${escaped}\\w*`, 'gi');
  const replaced = sentence.replace(regex, '______');
  if (replaced !== sentence) return replaced;
  return `${sentence.replace(/<\/?c>/g, '')} ( ______ )`;
}

function isSplittableWord(w: RootGroupedWord): boolean {
  if (w.parts.length < 2) return false;
  return w.parts.some((p) => p.role === 'prefix' || p.role === 'suffix' || p.role === 'combining');
}

function buildStageTitle(display: string, gloss: string): string {
  const shortDisplay = display.split('/')[0].trim();
  const firstGloss = gloss.split(/[、，,;；/]/)[0]?.trim() || '构词';
  return `${shortDisplay} · ${firstGloss}之境`;
}

const PATH_OFFSETS = [0, 44, -42, 36, -38, 12];

export function generateQuestStages(
  bookId: string,
  sections: RootSection[],
  allWords: RootGroupedWord[],
  morphemeLookup: (form: string) => MorphemeInfo | null
): QuestStage[] {
  // Select meaningful root families with real affix-based derivation
  const candidates = sections.filter((sec) => {
    const key = sec.meta.key.toLowerCase();
    if (key.startsWith('whole:') || key === 'a' || sec.meta.display.trim().toLowerCase() === 'a') {
      return false;
    }
    const splittables = sec.words.filter(isSplittableWord);
    if (splittables.length === 0) return false;
    // Prefer families with >=2 words (or >=2 splittables)
    return sec.words.length >= 2 && splittables.length >= 1;
  });

  // Sort by number of splittable words first, then family size
  const ranked = [...candidates].sort((a, b) => {
    const aSplit = a.words.filter(isSplittableWord).length;
    const bSplit = b.words.filter(isSplittableWord).length;
    const aMulti = aSplit >= 2 ? 1 : 0;
    const bMulti = bSplit >= 2 ? 1 : 0;
    if (aMulti !== bMulti) return bMulti - aMulti;
    if (bSplit !== aSplit) return bSplit - aSplit;
    return b.words.length - a.words.length;
  });

  const maxStages = 12;
  const chosenSections = ranked.slice(0, maxStages);

  // Collect global pool of affixes for realistic distractors
  const globalAffixes: QuestForgeTile[] = [];
  const seenGlobalAffix = new Set<string>();
  for (const w of allWords) {
    for (const p of w.parts) {
      if (p.role !== 'prefix' && p.role !== 'suffix') continue;
      const key = makePartKey(p);
      if (seenGlobalAffix.has(key)) continue;
      seenGlobalAffix.add(key);
      globalAffixes.push({
        key,
        surface: p.surface,
        gloss: resolvePartGloss(p, '', morphemeLookup),
        role: p.role,
      });
    }
  }

  return chosenSections.map((sec, idx) => {
    const stageId = `${bookId}:${sec.meta.key}`;
    const rng = createRng(stageId);

    // Pick up to 4 forge words: single-word splittables (2-4 parts) first, then compounds
    const splittables = sec.words.filter(isSplittableWord);
    const rankedForge = [...splittables].sort((a, b) => {
      const aPhrase = a.lemma.includes(' ') || a.lemma.includes('-') ? 1 : 0;
      const bPhrase = b.lemma.includes(' ') || b.lemma.includes('-') ? 1 : 0;
      if (aPhrase !== bPhrase) return aPhrase - bPhrase;
      const aSimple = a.parts.length <= 3 ? 0 : 1;
      const bSimple = b.parts.length <= 3 ? 0 : 1;
      if (aSimple !== bSimple) return aSimple - bSimple;
      return a.parts.length - b.parts.length;
    });

    const pickedForgeRaw = rankedForge.slice(0, 4);
    const forgeWords: QuestForgeWord[] = pickedForgeRaw.map((w) => {
      const primaryIdx = resolvePrimaryRootIndex(w);
      const parts: QuestPartToken[] = w.parts.map((p, pIdx) => ({
        key: makePartKey(p),
        surface: p.surface,
        gloss: resolvePartGloss(p, sec.meta.gloss, morphemeLookup),
        role: p.role,
        isPrimary: pIdx === primaryIdx,
      }));
      const requiredTileKeys = parts
        .filter((pt) => !pt.isPrimary)
        .map((pt) => pt.key);
      const ex = getWordExample(w);
      return {
        word: w,
        primaryRootIdx: primaryIdx,
        parts,
        requiredTileKeys,
        bridge: buildBridgeText(parts, w),
        exampleEn: ex.en,
        exampleZh: ex.zh,
      };
    });

    // Build forgeTiles tray: all required non-primary tiles + distractors up to 5-6 tiles
    const tileMap = new Map<string, QuestForgeTile>();
    for (const fw of forgeWords) {
      for (const pt of fw.parts) {
        if (pt.isPrimary) continue;
        if (!tileMap.has(pt.key)) {
          tileMap.set(pt.key, {
            key: pt.key,
            surface: pt.surface,
            gloss: pt.gloss,
            role: pt.role,
          });
        }
      }
    }

    const desiredTileCount = Math.max(4, Math.min(6, tileMap.size + 2));
    const distractorCandidates = seededShuffle(
      globalAffixes.filter((a) => !tileMap.has(a.key)),
      rng
    );
    for (const d of distractorCandidates) {
      if (tileMap.size >= desiredTileCount) break;
      tileMap.set(d.key, d);
    }
    const forgeTiles = seededShuffle(Array.from(tileMap.values()), rng);

    // Helper to build distractor word options (preferring same root family first, then same book)
    const pickWordDistractors = (target: RootGroupedWord, count: number): RootGroupedWord[] => {
      const sameFamily = sec.words.filter(
        (w) => w.wordId !== target.wordId && w.meaningZh !== target.meaningZh
      );
      const otherWords = allWords.filter(
        (w) =>
          w.wordId !== target.wordId &&
          w.rootMeta.key !== sec.meta.key &&
          w.meaningZh !== target.meaningZh
      );
      const merged = [
        ...seededShuffle(sameFamily, rng),
        ...seededShuffle(otherWords, rng),
      ];
      const unique: RootGroupedWord[] = [];
      const usedLemmas = new Set<string>([target.lemma.toLowerCase()]);
      for (const w of merged) {
        if (usedLemmas.has(w.lemma.toLowerCase())) continue;
        usedLemmas.add(w.lemma.toLowerCase());
        unique.push(w);
        if (unique.length >= count) break;
      }
      return unique;
    };

    const challenges: QuestChallenge[] = [];

    // Challenge 1: Morpheme Assembly (拼词破阵)
    const assemblyTarget =
      forgeWords.find((fw) => fw.parts.length >= 2 && fw.parts.length <= 4) ?? forgeWords[0];
    if (assemblyTarget) {
      const targetKeys = new Set(assemblyTarget.parts.map((p) => p.key));
      const extraAffixes = seededShuffle(
        forgeTiles.filter((t) => !targetKeys.has(t.key)),
        rng
      ).slice(0, 2);
      const rawPool: QuestAssemblyItem[] = [
        ...assemblyTarget.parts.map((pt, pIdx) => ({
          poolId: `${stageId}-asm-t-${pIdx}`,
          key: pt.key,
          surface: pt.surface,
          gloss: pt.gloss,
          role: pt.role,
        })),
        ...extraAffixes.map((t, aIdx) => ({
          poolId: `${stageId}-asm-d-${aIdx}`,
          key: t.key,
          surface: t.surface,
          gloss: t.gloss,
          role: t.role,
        })),
      ];
      challenges.push({
        id: `${stageId}-c1`,
        type: 'assembly',
        kind: 'assembly',
        badge: '第 1 关 · 拼词破阵',
        prompt: `${assemblyTarget.word.pos ? `${assemblyTarget.word.pos} ` : ''}${shortMeaning(
          assemblyTarget.word.pos,
          assemblyTarget.word.meaningZh
        )}`,
        subPrompt: `语境提示：${maskWordInSentence(
          assemblyTarget.exampleEn,
          assemblyTarget.word.lemma
        )}`,
        targetWord: assemblyTarget.word,
        answerSequence: assemblyTarget.parts,
        pool: seededShuffle(rawPool, rng),
      });
    }

    // Challenge 2: Context Choice (语境对决)
    const contextWord =
      sec.words.find(
        (w) =>
          w.wordId !== assemblyTarget?.word.wordId &&
          Boolean(w.lifeExample || w.example || WORD_EXTRAS[w.wordId]?.exampleEn)
      ) ?? sec.words[0];
    if (contextWord) {
      const ex = getWordExample(contextWord);
      const distractors = pickWordDistractors(contextWord, 3);
      const allOpts = seededShuffle([contextWord, ...distractors], rng);
      const answerIndex = allOpts.findIndex((o) => o.wordId === contextWord.wordId);
      challenges.push({
        id: `${stageId}-c2`,
        type: 'choice',
        kind: 'context',
        badge: '第 2 关 · 语境对决',
        prompt: maskWordInSentence(ex.en, contextWord.lemma),
        subPrompt: `句意线索：${ex.zh}`,
        targetWord: contextWord,
        options: allOpts.map((o) => ({
          label: o.lemma,
          sub: shortMeaning(o.pos, o.meaningZh),
          speakText: o.lemma,
        })),
        answerIndex,
      });
    }

    // Challenge 3: Morpheme Formula Deduction (构词推义)
    const formulaTarget =
      forgeWords.find(
        (fw) =>
          fw.word.wordId !== assemblyTarget?.word.wordId &&
          fw.word.wordId !== contextWord?.wordId
      ) ??
      forgeWords[forgeWords.length - 1] ??
      forgeWords[0];
    if (formulaTarget) {
      const distractors = pickWordDistractors(formulaTarget.word, 3);
      const allOpts = seededShuffle([formulaTarget.word, ...distractors], rng);
      const answerIndex = allOpts.findIndex((o) => o.wordId === formulaTarget.word.wordId);
      challenges.push({
        id: `${stageId}-c3`,
        type: 'choice',
        kind: 'formula',
        badge: '第 3 关 · 词素推义',
        prompt: `根据构词公式推断 ${formulaTarget.word.lemma} 的含义`,
        targetWord: formulaTarget.word,
        formula: formulaTarget.parts,
        options: allOpts.map((o) => ({
          label: shortMeaning(o.pos, o.meaningZh),
          sub: `${o.lemma} · ${o.synthesis}`,
          speakText: formulaTarget.word.lemma,
        })),
        answerIndex,
      });
    }

    // Challenge 4: Visual / Resonance Trial (图景共鸣)
    const visualWord =
      sec.words.find(
        (w) =>
          Boolean(w.gifFile) &&
          w.wordId !== contextWord?.wordId
      ) ??
      sec.words.find((w) => w.wordId !== contextWord?.wordId) ??
      sec.words[0];
    if (visualWord) {
      const distractors = pickWordDistractors(visualWord, 3);
      const allOpts = seededShuffle([visualWord, ...distractors], rng);
      const answerIndex = allOpts.findIndex((o) => o.wordId === visualWord.wordId);
      challenges.push({
        id: `${stageId}-c4`,
        type: 'choice',
        kind: 'visual',
        badge: visualWord.gifFile ? '第 4 关 · 图景辨词' : '第 4 关 · 词根共鸣',
        prompt: visualWord.gifFile
          ? '观察动态场景，选出对应的同族单词'
          : `哪一个词对应「${visualWord.synthesis}」？`,
        subPrompt: visualWord.gifFile
          ? `释义线索：${shortMeaning(visualWord.pos, visualWord.meaningZh)}`
          : `核心词素：${visualWord.parts.map((p) => p.surface).join(' + ')}`,
        visualWord,
        targetWord: visualWord,
        options: allOpts.map((o) => ({
          label: o.lemma,
          sub: shortMeaning(o.pos, o.meaningZh),
          speakText: o.lemma,
        })),
        answerIndex,
      });
    }

    const sampleReason =
      sec.words.find((w) => w.narrative)?.narrative ||
      sec.words[0]?.reason ||
      `本关卡聚焦核心词根 ${sec.meta.display}（${sec.meta.gloss}）。`;

    const primaryOriginSnippet =
      sampleReason.length > 74 ? `${sampleReason.slice(0, 74)}…` : sampleReason;

    return {
      id: stageId,
      stageNum: idx + 1,
      rootKey: sec.meta.key,
      rootDisplay: sec.meta.display,
      title: buildStageTitle(sec.meta.display, sec.meta.gloss),
      coreMeaning: sec.meta.gloss,
      originHint: `共收录 ${sec.words.length} 个同族词 · ${primaryOriginSnippet}`,
      xpReward: 90 + forgeWords.length * 15,
      offsetX: PATH_OFFSETS[idx % PATH_OFFSETS.length],
      familyWords: sec.words,
      forgeWords,
      forgeTiles,
      challenges,
    };
  });
}
