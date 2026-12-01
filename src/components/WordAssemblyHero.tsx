import React, { useEffect, useMemo, useState } from 'react';
import { ArrowLeft, ArrowRight, Plus, RotateCcw } from 'lucide-react';
import { roleColor, WordEntry, WordPart } from '../types/lexicon';

interface WordAssemblyHeroProps {
  word: WordEntry;
  showGloss: boolean;
  onSpeakWord: () => void;
  onSelectPart: (part: WordPart) => void;
}

interface AlignedSegment {
  text: string;
  partIndex: number;
  role: string;
  isPrimaryRoot: boolean;
  isSeparator?: boolean;
}

function normalizeSurface(surface: string): string {
  return surface.replaceAll('-', '').replaceAll(',', '').trim();
}

/**
 * Determine which part index is the Primary Root (主字根) for this word.
 * Prioritizes the root matching word.rootMeta, then the longest root stem,
 * and falls back to the first non-affix part.
 */
export function resolvePrimaryRootIndex(word: WordEntry): number {
  const { parts, rootMeta } = word;
  if (parts.length <= 1) return 0;

  const rootIndices = parts
    .map((p, idx) => ({ p, idx }))
    .filter(({ p }) => p.role === 'root' || p.role === 'whole');

  if (rootIndices.length === 0) return 0;
  if (rootIndices.length === 1) return rootIndices[0].idx;

  if (rootMeta?.key) {
    const keyTokens = rootMeta.key
      .toLowerCase()
      .split(/[/,\s]+/)
      .filter(Boolean);
    const matched = rootIndices.find(({ p }) => {
      const clean = normalizeSurface(p.canonical || p.surface).toLowerCase();
      return keyTokens.some((tok) => clean === tok || clean.includes(tok) || tok.includes(clean));
    });
    if (matched) return matched.idx;
  }

  // Prefer the root with longest substantive stem
  let best = rootIndices[0];
  for (const item of rootIndices) {
    if (normalizeSurface(item.p.surface).length > normalizeSurface(best.p.surface).length) {
      best = item;
    }
  }
  return best.idx;
}

/**
 * Aligns each character of `word.lemma` onto `word.parts` using sequence alignment
 * so assimilated prefixes (ad- -> ab-) and stem changes (abdomen -> abdomin)
 * still highlight and animate in sync with their corresponding morphemes.
 */
export function alignLemmaSegments(
  word: WordEntry,
  primaryRootIdx: number
): AlignedSegment[] {
  const { lemma, parts } = word;
  if (parts.length <= 1) {
    const p = parts[0];
    return [
      {
        text: lemma,
        partIndex: 0,
        role: p ? p.role : 'whole',
        isPrimaryRoot: true,
      },
    ];
  }

  const cleanForms = parts.map((p) => normalizeSurface(p.surface));
  const joined = cleanForms.join('').toLowerCase();
  if (joined === lemma.toLowerCase()) {
    let offset = 0;
    return parts.map((p, idx) => {
      const len = cleanForms[idx].length;
      const slice = lemma.slice(offset, offset + len);
      offset += len;
      return {
        text: slice,
        partIndex: idx,
        role: p.role,
        isPrimaryRoot: idx === primaryRootIdx,
      };
    });
  }

  // Build flat target character array with partIndex provenance
  const targetChars: { ch: string; partIndex: number }[] = [];
  parts.forEach((p, idx) => {
    const form = normalizeSurface(p.surface).toLowerCase();
    for (const ch of form) {
      targetChars.push({ ch, partIndex: idx });
    }
  });

  if (targetChars.length === 0) {
    return [{ text: lemma, partIndex: 0, role: 'root', isPrimaryRoot: true }];
  }

  const lemmaChars = Array.from(lemma);
  const n = lemmaChars.length;
  const m = targetChars.length;

  // Needleman-Wunsch DP matrix
  const dp: number[][] = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0));
  const bt: number[][] = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0));
  // bt codes: 1 = diag (match/sub), 2 = up (skip lemma char / insertion), 3 = left (skip target char / deletion)

  for (let i = 1; i <= n; i++) {
    dp[i][0] = dp[i - 1][0] - 2;
    bt[i][0] = 2;
  }
  for (let j = 1; j <= m; j++) {
    dp[0][j] = dp[0][j - 1] - 2;
    bt[0][j] = 3;
  }

  for (let i = 1; i <= n; i++) {
    const lc = lemmaChars[i - 1].toLowerCase();
    const isSep = lc === ' ' || lc === '-' || lc === ',' || lc === '&';
    for (let j = 1; j <= m; j++) {
      const tc = targetChars[j - 1].ch;
      const diagScore =
        dp[i - 1][j - 1] + (lc === tc ? 4 : isSep ? -4 : -1);
      const upScore = dp[i - 1][j] + (isSep ? 0 : -2);
      const leftScore = dp[i][j - 1] - 2;

      if (diagScore >= upScore && diagScore >= leftScore) {
        dp[i][j] = diagScore;
        bt[i][j] = 1;
      } else if (upScore >= leftScore) {
        dp[i][j] = upScore;
        bt[i][j] = 2;
      } else {
        dp[i][j] = leftScore;
        bt[i][j] = 3;
      }
    }
  }

  // Backtrack to assign each lemma character to a partIndex (or -1 for separator)
  const assignedPart = new Array<number>(n).fill(-1);
  let i = n;
  let j = m;
  while (i > 0 || j > 0) {
    const move = bt[i][j];
    if (i > 0 && j > 0 && move === 1) {
      const lc = lemmaChars[i - 1];
      if (lc === ' ' || lc === '-') {
        assignedPart[i - 1] = -1;
      } else {
        assignedPart[i - 1] = targetChars[j - 1].partIndex;
      }
      i--;
      j--;
    } else if (i > 0 && (j === 0 || move === 2)) {
      const lc = lemmaChars[i - 1];
      if (lc !== ' ' && lc !== '-') {
        assignedPart[i - 1] = j > 0 ? targetChars[j - 1].partIndex : 0;
      }
      i--;
    } else {
      j--;
    }
  }

  // Forward fill any leftover unassigned non-separator chars to nearest neighbor
  for (let k = 0; k < n; k++) {
    if (assignedPart[k] === -1 && lemmaChars[k] !== ' ' && lemmaChars[k] !== '-') {
      assignedPart[k] = k > 0 && assignedPart[k - 1] !== -1 ? assignedPart[k - 1] : 0;
    }
  }

  // Group contiguous characters sharing the same partIndex
  const segments: AlignedSegment[] = [];
  for (let k = 0; k < n; k++) {
    const pIdx = assignedPart[k];
    const ch = lemmaChars[k];
    const isSep = pIdx === -1;
    const part = isSep ? undefined : parts[pIdx];
    const last = segments[segments.length - 1];
    if (last && last.partIndex === pIdx && !!last.isSeparator === isSep) {
      last.text += ch;
    } else {
      segments.push({
        text: ch,
        partIndex: pIdx,
        role: part ? part.role : 'whole',
        isPrimaryRoot: !isSep && pIdx === primaryRootIdx,
        isSeparator: isSep,
      });
    }
  }

  return segments;
}

function getPartTiming(
  part: WordPart,
  idx: number,
  primaryRootIdx: number,
  parts: WordPart[]
): {
  animClass: string;
  delayMs: number;
  importanceTag: string;
  isPrimary: boolean;
} {
  if (parts.length === 1) {
    if (part.role === 'prefix') {
      return {
        animClass: 'anim-morph-prefix',
        delayMs: 40,
        importanceTag: '独立前缀',
        isPrimary: false,
      };
    }
    if (part.role === 'suffix') {
      return {
        animClass: 'anim-morph-suffix',
        delayMs: 40,
        importanceTag: '独立后缀',
        isPrimary: false,
      };
    }
    if (part.role === 'combining') {
      return {
        animClass: 'anim-morph-root',
        delayMs: 40,
        importanceTag: '连缀词素',
        isPrimary: true,
      };
    }
    return {
      animClass: 'anim-morph-root',
      delayMs: 40,
      importanceTag: part.role === 'whole' ? '核心整词' : '核心字根',
      isPrimary: true,
    };
  }

  if (idx === primaryRootIdx) {
    return {
      animClass: 'anim-morph-root',
      delayMs: 60,
      importanceTag: '主字根',
      isPrimary: true,
    };
  }

  if (part.role === 'prefix') {
    const prefixOrder = parts
      .slice(0, idx)
      .filter((p) => p.role === 'prefix').length;
    return {
      animClass: 'anim-morph-prefix',
      delayMs: 280 + prefixOrder * 90,
      importanceTag: '前缀 · 限定',
      isPrimary: false,
    };
  }

  if (part.role === 'suffix' || part.role === 'combining') {
    const suffixOrder = parts
      .slice(0, idx)
      .filter((p) => p.role === 'suffix' || p.role === 'combining').length;
    return {
      animClass: 'anim-morph-suffix',
      delayMs: 440 + suffixOrder * 90,
      importanceTag: part.role === 'combining' ? '连缀形式' : '后缀 · 词性',
      isPrimary: false,
    };
  }

  // Secondary root in compound words
  const sideAnim = idx < primaryRootIdx ? 'anim-morph-prefix' : 'anim-morph-suffix';
  return {
    animClass: sideAnim,
    delayMs: 220 + idx * 70,
    importanceTag: '字根',
    isPrimary: false,
  };
}

export const WordAssemblyHero: React.FC<WordAssemblyHeroProps> = ({
  word,
  showGloss,
  onSpeakWord,
  onSelectPart,
}) => {
  const [replayCount, setReplayCount] = useState(0);

  useEffect(() => {
    setReplayCount(0);
  }, [word.wordId]);

  const primaryRootIdx = useMemo(() => resolvePrimaryRootIndex(word), [word]);
  const segments = useMemo(
    () => alignLemmaSegments(word, primaryRootIdx),
    [word, primaryRootIdx]
  );

  const isMultiPart = word.parts.length > 1;
  const animKey = `${word.wordId}-${replayCount}`;
  const headwordSizeClass =
    word.lemma.length > 18
      ? 'text-[24px]'
      : word.lemma.length > 12
      ? 'text-[30px]'
      : 'text-[35px]';

  return (
    <div key={animKey} className="mt-1.5 flex flex-col items-center text-center w-full min-w-0">
      {/* Assembled Headword Row */}
      <div className="relative inline-flex items-center justify-center gap-1.5 max-w-full">
        {/* Soft solar radial glow anchored behind the word */}
        <div
          className="pointer-events-none absolute -inset-x-5 -inset-y-1.5 rounded-full anim-root-aura"
          style={{
            background:
              'radial-gradient(ellipse at center, rgba(255, 212, 56, 0.18) 0%, rgba(216, 98, 50, 0.08) 45%, transparent 75%)',
          }}
        />

        <button
          type="button"
          onClick={onSpeakWord}
          className="relative z-10 cursor-pointer bg-transparent border-0 p-0 group max-w-full"
          title="点击发音"
        >
          <h1
            className={`${headwordSizeClass} font-bold tracking-tight leading-tight font-serif-word word-hero-gold transition-transform group-hover:scale-[1.02] break-words`}
          >
            {segments.map((seg, sIdx) => {
              if (seg.isSeparator) {
                return (
                  <span key={sIdx} className="text-[#CFC3DF]">
                    {seg.text}
                  </span>
                );
              }
              const part = word.parts[seg.partIndex];
              const timing = part
                ? getPartTiming(part, seg.partIndex, primaryRootIdx, word.parts)
                : { animClass: 'anim-morph-root', delayMs: 60, isPrimary: true };
              const color = seg.isPrimaryRoot
                ? '#FFD438'
                : seg.role === 'root'
                ? '#FDE2D2'
                : roleColor(seg.role);

              return (
                <span
                  key={sIdx}
                  className={`inline-block ${timing.animClass}`}
                  style={{
                    color,
                    animationDelay: `${timing.delayMs}ms`,
                    textShadow: seg.isPrimaryRoot
                      ? '0 4px 20px rgba(255, 212, 56, 0.42), 0 2px 8px rgba(10, 4, 28, 0.8)'
                      : undefined,
                  }}
                >
                  {seg.text}
                </span>
              );
            })}
          </h1>
        </button>

        {isMultiPart && (
          <button
            type="button"
            onClick={() => setReplayCount((c) => c + 1)}
            title="重播字根组词动画"
            aria-label="重播字根组词动画"
            className="relative z-10 p-1.5 rounded-lg text-[#B8A8CF] hover:text-[#FFD438] bg-white/[0.06] hover:bg-white/[0.14] border-0 cursor-pointer transition-colors shrink-0"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        )}
      </div>

      {/* Morpheme Assembly Track — Visual Hierarchy of Main Root vs. Prefix/Suffix */}
      <div className="mt-2 flex items-center justify-center gap-1 flex-wrap w-full">
        {word.parts.map((part, idx) => {
          const timing = getPartTiming(part, idx, primaryRootIdx, word.parts);
          const prevPart = idx > 0 ? word.parts[idx - 1] : null;
          const isPrefix = part.role === 'prefix';
          const isSuffix = part.role === 'suffix' || part.role === 'combining';

          // Connector between previous morpheme and current morpheme
          let connectorIcon: React.ReactNode = null;
          let connectorDelay = timing.delayMs;
          if (idx > 0 && prevPart) {
            if (prevPart.role === 'prefix' && idx === primaryRootIdx) {
              connectorIcon = <ArrowRight className="w-3 h-3 text-[#8BB2FF]" />;
              connectorDelay = 340;
            } else if (idx - 1 === primaryRootIdx && isSuffix) {
              connectorIcon = <ArrowLeft className="w-3 h-3 text-[#F07D48]" />;
              connectorDelay = 480;
            } else {
              connectorIcon = <Plus className="w-2.5 h-2.5 text-[#B8A8CF]" />;
              connectorDelay = Math.max(220, timing.delayMs - 40);
            }
          }

          // Block surface & scale encode importance:
          // Primary Root = largest, sunlit terracotta-gold pedestal, strongest elevation
          // Secondary Root = medium plum-warm block
          // Prefix / Suffix = compact subordinate dock blocks
          const containerClasses = timing.isPrimary
            ? 'px-3 py-1.5 rounded-[14px] shadow-[0_10px_22px_rgba(244,196,25,0.24),inset_0_1px_0_rgba(255,235,156,0.45)] hover:-translate-y-0.5'
            : isPrefix
            ? 'px-2 py-1 rounded-[11px] block-cobalt hover:brightness-115'
            : isSuffix
            ? 'px-2 py-1 rounded-[11px] bg-[#3A1652]/90 shadow-[0_6px_14px_rgba(10,4,28,0.38),inset_0_1px_0_rgba(240,125,72,0.22)] hover:bg-[#491B66]'
            : 'px-2.5 py-1 rounded-[11px] block-plum hover:brightness-110';

          const primaryStyle = timing.isPrimary
            ? {
                background:
                  'linear-gradient(145deg, rgba(204, 92, 46, 0.92) 0%, rgba(128, 35, 68, 0.96) 55%, rgba(62, 23, 98, 0.98) 100%)',
                animationDelay: `${timing.delayMs}ms`,
              }
            : {
                animationDelay: `${timing.delayMs}ms`,
              };

          return (
            <React.Fragment key={`${word.wordId}-morph-${idx}`}>
              {connectorIcon && (
                <span
                  aria-hidden="true"
                  className="inline-flex items-center justify-center anim-morph-connector select-none"
                  style={{ animationDelay: `${connectorDelay}ms` }}
                >
                  {connectorIcon}
                </span>
              )}

              <button
                type="button"
                onClick={() => onSelectPart(part)}
                style={primaryStyle}
                title="点击查看词素关联库详情"
                className={`relative flex flex-col items-center text-center cursor-pointer border-0 transition-transform ${timing.animClass} ${containerClasses}`}
              >
                <span
                  className={`text-[9px] font-bold tracking-wide leading-none ${
                    timing.isPrimary
                      ? 'text-[#FFE89E]'
                      : isPrefix
                      ? 'text-[#A6C4FF]'
                      : isSuffix
                      ? 'text-[#F5A382]'
                      : 'text-[#F5B4B8]'
                  }`}
                >
                  {timing.importanceTag}
                </span>

                <span
                  className={`mt-0.5 font-serif-word leading-none ${
                    timing.isPrimary
                      ? 'text-[15px] font-extrabold text-[#FFD438]'
                      : 'text-[12px] font-semibold'
                  }`}
                  style={
                    timing.isPrimary
                      ? undefined
                      : { color: part.role === 'root' ? '#FDE2D2' : roleColor(part.role) }
                  }
                >
                  {part.surface}
                </span>

                {showGloss && (
                  <span
                    className={`mt-0.5 leading-tight truncate ${
                      timing.isPrimary
                        ? 'text-[10.5px] font-semibold text-[#FBF5EE] max-w-[116px]'
                        : 'text-[9.5px] text-[#CFC3DF] max-w-[82px]'
                    }`}
                  >
                    {part.gloss}
                  </span>
                )}
              </button>
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
};
