import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Check,
  ChevronRight,
  Clock,
  Layers,
  Star,
  Volume2,
  X,
} from 'lucide-react';
import { PartSheet } from '../components/PartSheet';
import { WordAssemblyHero } from '../components/WordAssemblyHero';
import { WordIllustration } from '../components/WordIllustration';
import { useStudy } from '../data/studyContext';
import { shortMeaning, WORD_EXTRAS } from '../data/wordExtras100';
import {
  Mastery,
  partForm,
  WordEntry,
  WordPart,
} from '../types/lexicon';
import { speechService } from '../utils/speech';

export type StudyMode = 'plan' | 'quiz';

interface StudyScreenProps {
  mode: StudyMode;
  onChangeMode: (mode: StudyMode) => void;
  onOpenLibrary: () => void;
  onOpenSettings: () => void;
}

function buildOptionsForWord(target: WordEntry, allWords: WordEntry[]): WordEntry[] {
  const pool = allWords.filter(
    (w) =>
      w.wordId !== target.wordId &&
      w.meaningZh !== target.meaningZh &&
      w.synthesis !== target.synthesis
  );
  const picked: WordEntry[] = [];
  const usedIds = new Set<string>([target.wordId]);
  const copy = [...pool];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  for (const w of copy) {
    if (!usedIds.has(w.wordId)) {
      picked.push(w);
      usedIds.add(w.wordId);
    }
    if (picked.length === 3) break;
  }
  const combined = [target, ...picked];
  for (let i = combined.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [combined[i], combined[j]] = [combined[j], combined[i]];
  }
  return combined;
}

function renderHighlightedSentence(sentence: string, lemma: string): React.ReactNode {
  if (!sentence) return null;

  if (sentence.includes('<c>')) {
    const tagParts = sentence.split(/(<c>.*?<\/c>)/gi);
    return tagParts.map((chunk, i) => {
      if (chunk.toLowerCase().startsWith('<c>') && chunk.toLowerCase().endsWith('</c>')) {
        return (
          <span
            key={i}
            className="font-bold text-[#FFD438] underline decoration-[#FFD438]/45 underline-offset-4"
          >
            {chunk.slice(3, -4)}
          </span>
        );
      }
      return <span key={i}>{chunk}</span>;
    });
  }

  const escaped = lemma.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const splitRegex = new RegExp(`(\\b${escaped}\\w*)`, 'gi');
  const matchRegex = new RegExp(`^${escaped}\\w*$`, 'i');
  const parts = sentence.split(splitRegex);
  return parts.map((chunk, i) =>
    matchRegex.test(chunk) ? (
      <span
        key={i}
        className="font-bold text-[#FFD438] underline decoration-[#FFD438]/45 underline-offset-4"
      >
        {chunk}
      </span>
    ) : (
      <span key={i}>{chunk}</span>
    )
  );
}

function verdictLabel(verdict: string): string {
  switch (verdict) {
    case 'pass':
      return '词素切分（pass）';
    case 'fix':
      return '已修正（fix）';
    case 'whole':
      return '不可再拆，整词记忆（whole）';
    default:
      return verdict;
  }
}

export const StudyScreen: React.FC<StudyScreenProps> = ({
  mode,
  onChangeMode,
  onOpenLibrary,
  onOpenSettings,
}) => {
  const {
    bookId,
    words,
    index,
    total,
    current,
    currentRootSection,
    stats,
    dailyGoal,
    voiceEnabled,
    autoPlayAnimation,
    isStarred,
    next,
    jumpToWordId,
    recordMastery,
    toggleStar,
    relatedWords,
    morphemeInfo,
  } = useStudy();

  const [wrongIds, setWrongIds] = useState<string[]>([]);
  const [solved, setSolved] = useState(false);
  const [activePart, setActivePart] = useState<WordPart | null>(null);
  const [showEtymology, setShowEtymology] = useState(false);
  const advanceTimerRef = useRef<number | null>(null);

  const options = useMemo(() => {
    if (!current) return [];
    return buildOptionsForWord(current, words);
  }, [current?.wordId, words]);

  useEffect(() => {
    setWrongIds([]);
    setSolved(false);
    setShowEtymology(false);
    if (advanceTimerRef.current !== null) {
      window.clearTimeout(advanceTimerRef.current);
      advanceTimerRef.current = null;
    }
    return () => {
      if (advanceTimerRef.current !== null) {
        window.clearTimeout(advanceTimerRef.current);
      }
    };
  }, [current?.wordId]);

  useEffect(() => {
    if (mode === 'quiz' && current && voiceEnabled) {
      speechService.speak(current.lemma, 'en-US');
    }
  }, [mode, current?.wordId, voiceEnabled]);

  if (!current) {
    return (
      <div className="flex-1 flex items-center justify-center text-[#CFC3DF]">
        词库为空
      </div>
    );
  }

  // Page 1: Landing / Today's Plan — Borderless Color-Block Architecture
  if (mode === 'plan') {
    const remainingUnlearned = Math.max(0, total - stats.learned);
    const newToLearn = Math.min(dailyGoal, remainingUnlearned);
    const needReview = stats.unknown + stats.fuzzy;
    const daysRemaining =
      remainingUnlearned === 0 ? 0 : Math.ceil(remainingUnlearned / Math.max(1, dailyGoal));
    const estMinutes = Math.max(1, Math.ceil((newToLearn + needReview) * 0.4));
    const progressPct = total === 0 ? 0 : Math.round((stats.learned / total) * 100);

    return (
      <div className="flex-1 overflow-y-auto px-3.5 py-3 flex items-center justify-center">
        <div className="relative w-full rounded-[24px] block-stage overflow-hidden p-5">
          {/* Ambient volumetric light blobs inside stage */}
          <div
            className="pointer-events-none absolute -top-16 -right-16 w-48 h-48 rounded-full opacity-35"
            style={{
              background: 'radial-gradient(circle, #D86232 0%, transparent 72%)',
            }}
          />
          <div
            className="pointer-events-none absolute -bottom-20 -left-12 w-52 h-52 rounded-full opacity-35"
            style={{
              background: 'radial-gradient(circle, #1E47A3 0%, transparent 72%)',
            }}
          />

          <div className="relative z-10">
            {/* Book Header */}
            <div className="flex items-start gap-4">
              {/* Borderless Color-Block Book Cover + Floating Tooltip */}
              <div className="relative shrink-0">
                <button
                  type="button"
                  onClick={onOpenLibrary}
                  aria-label="查看本书单词"
                  className="group relative w-[72px] h-[94px] rounded-[16px] overflow-hidden shadow-[0_14px_30px_rgba(7,12,46,0.5)] cursor-pointer transition-transform hover:-translate-y-1 text-left p-0 border-0"
                  style={{
                    background: 'linear-gradient(155deg, #1E449E 0%, #3E1762 58%, #9D393B 100%)',
                  }}
                >
                  <div className="absolute left-0 top-0 bottom-0 w-2 bg-[#0C1547]/55" />
                  <div className="px-3 pt-2 text-[10px] font-bold text-[#FDE2D2]">
                    {bookId === 'full150' ? '图音' : '精修'}
                  </div>
                  <div className="mx-auto mt-2.5 w-10 h-6 rounded-md bg-[#160B2E]/35 flex items-center justify-center">
                    <div className="flex gap-1">
                      <span className="w-1.5 h-1.5 rounded-full bg-[#FFD438]" />
                      <span className="w-1.5 h-1.5 rounded-full bg-[#F5B4B8]" />
                      <span className="w-1.5 h-1.5 rounded-full bg-[#8BB2FF]" />
                    </div>
                  </div>
                  <div
                    className="absolute bottom-0 inset-x-0 h-5 flex items-center px-2.5"
                    style={{
                      background: 'linear-gradient(90deg, #F4C018 0%, #DF7733 100%)',
                    }}
                  >
                    <span className="text-[10px] font-bold text-[#1B0D35] tracking-wide font-num">
                      {total} 词
                    </span>
                  </div>
                </button>

                {/* Borderless Cobalt Tooltip Bubble */}
                <button
                  type="button"
                  onClick={onOpenLibrary}
                  className="absolute left-0 top-[102px] z-10 whitespace-nowrap block-cobalt hover:brightness-110 text-[#FBF5EE] text-[10.5px] font-medium px-2.5 py-1 rounded-xl shadow-lg cursor-pointer border-0 transition-all"
                >
                  <span className="absolute -top-1 left-5 w-2 h-2 bg-[#193580] rotate-45" />
                  <span className="relative">点这里，查看本书单词</span>
                </button>
              </div>

              {/* Book Info & Progress */}
              <div className="flex-1 min-w-0 pt-0.5">
                <div className="flex items-start justify-between gap-1.5">
                  <h1 className="text-[18px] font-bold text-[#FBF5EE] tracking-tight leading-snug">
                    {bookId === 'full150' ? (
                      <>
                        <span className="font-serif-word text-[#FFD438]">全套图文音</span>
                        <span className="block text-[15px] text-[#E6DCF2]">词根联想记忆</span>
                      </>
                    ) : (
                      <>
                        <span className="font-serif-word text-[#FFD438]">精修核心</span>
                        <span className="block text-[15px] text-[#E6DCF2]">词根联想记忆</span>
                      </>
                    )}
                  </h1>
                  <button
                    type="button"
                    onClick={onOpenSettings}
                    className="inline-flex items-center gap-0.5 text-[12px] font-medium text-[#CFC3DF] hover:text-[#FFD438] cursor-pointer bg-transparent border-0 p-1 whitespace-nowrap shrink-0 transition-colors"
                  >
                    <span>修改</span>
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>

                <div className="mt-3 h-2 w-full rounded-full bg-[#120826]/80 overflow-hidden shadow-inner">
                  <div
                    className="h-full rounded-full transition-all duration-300"
                    style={{
                      width: `${Math.max(progressPct, 3)}%`,
                      background: 'linear-gradient(90deg, #F5B4B8 0%, #FFD438 65%, #E47533 100%)',
                    }}
                  />
                </div>

                <div className="mt-2 flex items-center justify-between text-[12px] text-[#CFC3DF] font-num">
                  <span>
                    {stats.learned} / {total}
                  </span>
                  <span>剩余 {daysRemaining} 天</span>
                </div>
              </div>
            </div>

            {/* Today's Plan Section */}
            <div className="mt-11">
              <h2 className="text-[16px] font-bold text-[#FBF5EE]">今日计划</h2>

              <div className="mt-3.5 grid grid-cols-2 gap-3.5">
                <div className="rounded-[18px] block-cobalt p-4 border-0">
                  <div className="text-[12px] text-[#C8DAFF]">需新学</div>
                  <div className="mt-1.5 flex items-baseline gap-1">
                    <span className="text-[36px] font-extrabold font-num text-[#FFD438] leading-none">
                      {newToLearn}
                    </span>
                    <span className="text-[13px] font-medium text-[#C8DAFF]">词</span>
                  </div>
                </div>

                <div className="rounded-[18px] block-magenta p-4 border-0">
                  <div className="text-[12px] text-[#F7CDD2]">需复习</div>
                  <div className="mt-1.5 flex items-baseline gap-1">
                    <span className="text-[36px] font-extrabold font-num text-[#FDE2D2] leading-none">
                      {needReview}
                    </span>
                    <span className="text-[13px] font-medium text-[#F7CDD2]">词</span>
                  </div>
                </div>
              </div>

              <div className="mt-5 flex items-center justify-center gap-1.5 text-[11.5px] text-[#CFC3DF] text-center">
                <Clock className="w-3.5 h-3.5 text-[#FFD438] shrink-0" />
                <span>
                  预计 {estMinutes} 分钟 · 按同词根分组
                  {bookId === 'full150' ? ' · MP3 + GIF' : ''}
                </span>
              </div>

              <button
                type="button"
                onClick={() => {
                  onChangeMode('quiz');
                  if (voiceEnabled) {
                    speechService.speak(current.lemma, 'en-US');
                  }
                }}
                className="mt-3.5 w-full h-12 rounded-[16px] btn-solar-gold active:scale-[0.99] text-[15px] font-extrabold transition-all cursor-pointer border-0"
              >
                开始背单词吧!
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Page 2: Study Quiz — Mobile-First 4-Card Frame (Zero Image Overflow)
  const extra = WORD_EXTRAS[current.wordId];
  const exampleEn =
    current.lifeExample ||
    extra?.exampleEn ||
    current.example ||
    `This word expresses "${current.synthesis}".`;
  const exampleZh =
    current.lifeExampleZh || extra?.exampleZh || current.synthesis;
  const wrongCount = wrongIds.length;
  const revealCorrectCard = solved || wrongCount >= 3;
  const starred = isStarred(current.wordId);

  const playExampleVoice = () => {
    speechService.playAudioFile(current.audioFile, exampleEn);
  };

  const handleSelectOption = (opt: WordEntry) => {
    if (solved) return;

    if (opt.wordId === current.wordId) {
      setSolved(true);
      const resultMastery =
        wrongCount === 0
          ? Mastery.KNOWN
          : wrongCount <= 2
          ? Mastery.FUZZY
          : Mastery.UNKNOWN;

      advanceTimerRef.current = window.setTimeout(() => {
        recordMastery(resultMastery, true);
      }, 420);
      return;
    }

    if (wrongIds.includes(opt.wordId)) return;
    const nextWrongIds = [...wrongIds, opt.wordId];
    setWrongIds(nextWrongIds);

    if (nextWrongIds.length === 1) {
      playExampleVoice();
    }
  };

  const handleSkipOrContinue = () => {
    if (wrongCount >= 3 && !solved) {
      recordMastery(Mastery.UNKNOWN, true);
    } else {
      next();
    }
  };

  const partFormKey = activePart ? partForm(activePart) : '';
  const activePartInfo = activePart ? morphemeInfo(partFormKey) : null;
  const activeRelated = activePart ? relatedWords(partFormKey) : [];

  return (
    <div className="relative flex-1 min-h-0 flex flex-col px-2.5 py-2 overflow-hidden">
      <div className="relative w-full flex-1 min-h-0 rounded-[22px] block-stage overflow-hidden p-3 flex flex-col">
        {/* Soft inner volumetric glow */}
        <div
          className="pointer-events-none absolute -top-20 left-1/2 -translate-x-1/2 w-[300px] h-[140px] rounded-full opacity-25"
          style={{
            background: 'radial-gradient(circle, #F4C419 0%, #B64E29 45%, transparent 72%)',
          }}
        />

        <div className="relative z-10 flex-1 min-h-0 overflow-y-auto no-scrollbar flex flex-col justify-between">
          {/* Top Section: Controls + Sibling Strip + Animated Word Assembly */}
          <div className="shrink-0">
            {/* Top Bar */}
            <div className="flex items-center justify-between gap-2">
              <button
                type="button"
                onClick={() => {
                  speechService.stop();
                  onChangeMode('plan');
                }}
                className="inline-flex items-center gap-1 text-[11.5px] font-medium text-[#CFC3DF] hover:text-[#FBF5EE] cursor-pointer bg-white/6 hover:bg-white/12 border-0 px-2 py-1 rounded-lg transition-colors whitespace-nowrap shrink-0"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                <span>今日计划</span>
              </button>

              <div className="flex items-center gap-1.5 text-[11.5px] font-num font-semibold text-[#FDE2D2] min-w-0 truncate">
                <span className="shrink-0">
                  {String(index + 1).padStart(2, '0')} / {total}
                </span>
                {currentRootSection && (
                  <>
                    <span className="text-[#9E8EB8] shrink-0">·</span>
                    <span className="text-[#FFD438] font-serif-word truncate">
                      {currentRootSection.meta.display}
                    </span>
                  </>
                )}
              </div>

              <div className="flex items-center gap-1 shrink-0">
                <button
                  type="button"
                  onClick={() => speechService.speak(current.lemma, 'en-US')}
                  title="朗读单词"
                  className="p-1.5 rounded-lg text-[#CFC3DF] hover:text-[#FFD438] bg-white/6 hover:bg-white/12 cursor-pointer border-0 transition-colors"
                >
                  <Volume2 className="w-3.5 h-3.5" />
                </button>
                <button
                  type="button"
                  onClick={() => toggleStar(current.wordId)}
                  title={starred ? '取消收藏' : '收藏'}
                  className={`p-1.5 rounded-lg bg-white/6 hover:bg-white/12 cursor-pointer border-0 transition-colors ${
                    starred ? 'text-[#FFD438]' : 'text-[#9E8EB8] hover:text-[#FFD438]'
                  }`}
                >
                  <Star className="w-3.5 h-3.5" fill={starred ? 'currentColor' : 'none'} />
                </button>
              </div>
            </div>

            {/* Single-Line Scrollable Root-Family Sibling Strip */}
            {currentRootSection && currentRootSection.words.length > 1 && (
              <div className="mt-1.5 flex items-center gap-1 overflow-x-auto no-scrollbar whitespace-nowrap pb-0.5">
                <span className="inline-flex items-center gap-1 text-[10.5px] text-[#CFC3DF] shrink-0 mr-0.5">
                  <Layers className="w-3 h-3 text-[#FFD438]" />
                  <span>同根词</span>
                </span>
                {currentRootSection.words.map((sib) => {
                  const isCurrent = sib.wordId === current.wordId;
                  return (
                    <button
                      key={sib.wordId}
                      type="button"
                      onClick={() => jumpToWordId(sib.wordId)}
                      className={`px-2 py-0.5 rounded-md text-[10.5px] font-medium transition-all cursor-pointer border-0 shrink-0 ${
                        isCurrent
                          ? 'bg-[#FFD438] text-[#1B0D35] font-bold'
                          : 'bg-white/7 text-[#CFC3DF] hover:bg-white/14 hover:text-[#FBF5EE]'
                      }`}
                    >
                      {sib.lemma}
                    </button>
                  );
                })}
              </div>
            )}

            {/* Center Hero Word + Animated Root Formation */}
            <WordAssemblyHero
              word={current}
              showGloss={autoPlayAnimation}
              onSpeakWord={() => speechService.speak(current.lemma, 'en-US')}
              onSelectPart={(part) => setActivePart(part)}
            />

            {/* Progressive Wrong-Attempt Hint Area */}
            <div className="mt-2 flex flex-col items-center justify-center">
              {wrongCount === 0 && !solved && (
                <p className="text-[11px] text-[#B8A8CF]">
                  选择下方与单词含义相符的图片
                </p>
              )}

              {solved && (
                <div className="px-3.5 py-1 rounded-xl bg-[#14533C]/90 text-[#A7F3D0] text-[12px] font-semibold flex items-center gap-1.5 shadow-md">
                  <Check className="w-3.5 h-3.5 text-[#34D399]" />
                  <span>回答正确，即将进入下一个单词…</span>
                </div>
              )}

              {wrongCount >= 1 && !solved && (
                <div className="w-full max-h-[96px] overflow-y-auto no-scrollbar rounded-[14px] block-plum px-3 py-2 text-center space-y-1.5 border-0">
                  <div className="flex items-center justify-center gap-1.5">
                    <p className="text-[12.5px] font-medium text-[#FBF5EE] leading-snug">
                      {renderHighlightedSentence(exampleEn, current.lemma)}
                    </p>
                    <button
                      type="button"
                      onClick={playExampleVoice}
                      aria-label="播报例句语音"
                      title={
                        current.audioFile
                          ? `播放人声 MP3（${current.audioMeta?.voice || '配音'}）`
                          : '播报例句语音'
                      }
                      className="p-1 rounded-full bg-[#FFD438]/15 text-[#FFD438] hover:bg-[#FFD438]/25 shrink-0 cursor-pointer border-0 transition-colors"
                    >
                      <Volume2 className="w-3.5 h-3.5" />
                    </button>
                  </div>

                  {wrongCount >= 2 && (
                    <p className="text-[11.5px] text-[#FDE2D2] bg-black/15 rounded-lg px-2.5 py-1">
                      {exampleZh}
                    </p>
                  )}

                  {wrongCount >= 3 && (
                    <div className="rounded-lg bg-[#160B2E]/55 px-2.5 py-1.5">
                      <div className="text-[12.5px] font-bold text-[#FFD438]">
                        {current.pos ? `${current.pos} ` : ''}
                        {current.meaningZh}
                      </div>
                      <div className="mt-0.5 text-[10.5px] text-[#CFC3DF]">
                        词根合义：{current.synthesis}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* 2x2 Four-Image Card Grid (Exact 4:3 Ratio Matching Native GIFs, Zero Overflow) */}
          <div className="my-auto py-2 w-full">
            <div className="w-full grid grid-cols-2 gap-2.5">
              {options.map((opt) => {
                const isTarget = opt.wordId === current.wordId;
                const isWrongPicked = wrongIds.includes(opt.wordId);
                const isHighlightedCorrect = isTarget && revealCorrectCard;

                let cardEffectClass =
                  'shadow-[0_10px_22px_rgba(8,4,24,0.48)] hover:-translate-y-0.5 hover:shadow-[0_14px_28px_rgba(244,196,25,0.24)]';
                if (isHighlightedCorrect) {
                  cardEffectClass =
                    'ring-3 ring-[#34D399] shadow-[0_12px_28px_rgba(52,211,153,0.38)]';
                } else if (isWrongPicked) {
                  cardEffectClass = 'opacity-45 cursor-not-allowed saturate-50';
                }

                return (
                  <button
                    key={`${current.wordId}-opt-${opt.wordId}`}
                    type="button"
                    disabled={isWrongPicked || solved}
                    onClick={() => handleSelectOption(opt)}
                    className={`group relative block w-full aspect-[4/3] min-w-0 min-h-0 rounded-[14px] overflow-hidden border-0 text-left transition-all duration-200 cursor-pointer bg-[#120826] p-0 ${cardEffectClass}`}
                  >
                    <WordIllustration
                      wordId={opt.wordId}
                      lemma={opt.lemma}
                      gifFile={opt.gifFile}
                    />

                    {/* Bottom gradient scrim + Chinese meaning */}
                    <div className="absolute inset-x-0 bottom-0 z-20 bg-gradient-to-t from-[#120726]/95 via-[#170A31]/72 to-transparent px-2.5 pt-5 pb-1.5">
                      <div className="text-[#FBF5EE] text-[11px] font-medium truncate">
                        {shortMeaning(opt.pos, opt.meaningZh)}
                      </div>
                    </div>

                    {/* State badge */}
                    {isWrongPicked && (
                      <div className="absolute top-1.5 right-1.5 z-20 inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded-md bg-[#C94B38] text-[#FBF5EE] text-[9.5px] font-bold shadow-md">
                        <X className="w-2.5 h-2.5" />
                        <span>选错了</span>
                      </div>
                    )}

                    {isHighlightedCorrect && (
                      <div className="absolute top-1.5 right-1.5 z-20 inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded-md bg-[#22C55E] text-[#0A1F14] text-[9.5px] font-bold shadow-md">
                        <Check className="w-2.5 h-2.5" />
                        <span>正确答案</span>
                      </div>
                    )}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Footer Controls */}
          <div className="shrink-0 pt-1 flex items-center justify-between gap-2">
            <button
              type="button"
              onClick={() => setShowEtymology(true)}
              className="inline-flex items-center gap-1 text-[11.5px] font-medium text-[#CFC3DF] hover:text-[#FFD438] cursor-pointer bg-white/6 hover:bg-white/12 border-0 px-2.5 py-1.5 rounded-xl transition-colors whitespace-nowrap"
            >
              <BookOpen className="w-3.5 h-3.5" />
              <span>查看拆分与例句详情</span>
            </button>

            <button
              type="button"
              onClick={handleSkipOrContinue}
              className={`inline-flex items-center gap-1 px-3.5 py-1.5 rounded-xl text-[11.5px] font-bold transition-all cursor-pointer border-0 whitespace-nowrap ${
                wrongCount >= 3
                  ? 'btn-solar-gold'
                  : 'block-cobalt text-[#FBF5EE] hover:brightness-115'
              }`}
            >
              <span>{wrongCount >= 3 ? '继续下一词' : '跳过此词'}</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* Etymology & Dictionary Example Bottom Sheet (keeps 4-card stage geometry intact) */}
      {showEtymology && (
        <div
          className="absolute inset-0 z-40 flex items-end justify-center bg-[#0D051F]/78 backdrop-blur-md"
          onClick={() => setShowEtymology(false)}
        >
          <div
            className="w-full max-h-[82%] overflow-y-auto rounded-t-[26px] block-stage p-5 pb-6 space-y-2.5 border-0 text-[13px] text-[#E6DCF2]"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold tracking-[1.2px] text-[#CFC3DF]">
                词根拆解与例句详情
              </span>
              <button
                type="button"
                onClick={() => setShowEtymology(false)}
                aria-label="关闭"
                className="p-1.5 rounded-full text-[#CFC3DF] hover:text-[#FBF5EE] bg-white/5 hover:bg-white/10 cursor-pointer border-0"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="font-serif-word text-[22px] font-bold text-[#FFD438]">
              {current.lemma}
            </div>
            <div className="font-bold text-[#FDE2D2]">
              合成基本含义：{current.synthesis}
            </div>
            <p className="leading-relaxed text-[#E6DCF2] text-[12.5px]">{current.narrative}</p>
            {current.example && (
              <div className="text-[12.5px] text-[#E6DCF2] rounded-xl bg-[#160B2E]/55 px-3 py-2">
                <span className="text-[#CFC3DF]">词典例句：</span>
                {renderHighlightedSentence(current.example, current.lemma)}
              </div>
            )}
            {current.extensions.length > 0 && (
              <div className="text-[11.5px] text-[#CFC3DF]">
                衍生义项：{current.extensions.join('；')}
              </div>
            )}
            <div className="pt-1 text-[11px] text-[#9E8EB8] space-y-0.5">
              <div>切分方案：{current.auditSeg}</div>
              <div>类型：{verdictLabel(current.verdict)}</div>
              <div>{current.reason}</div>
            </div>
          </div>
        </div>
      )}

      {/* Morpheme Related Words Sheet */}
      <PartSheet
        part={activePart}
        info={activePartInfo}
        related={activeRelated}
        onClose={() => setActivePart(null)}
        onSelectWord={(wid) => jumpToWordId(wid)}
      />
    </div>
  );
};
