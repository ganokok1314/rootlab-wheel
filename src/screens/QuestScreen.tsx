import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowRight,
  Check,
  Crown,
  Flame,
  Heart,
  Lock,
  Sparkles,
  Star,
  Swords,
  Volume2,
  VolumeX,
  X,
  Zap,
} from 'lucide-react';
import { WordIllustration } from '../components/WordIllustration';
import {
  generateQuestStages,
  QuestAssemblyItem,
  QuestForgeWord,
  QuestStage,
} from '../data/questGenerator';
import { BookId, useStudy } from '../data/studyContext';
import { shortMeaning } from '../data/wordExtras100';
import { roleColor } from '../types/lexicon';
import { soundFx } from '../utils/soundFx';
import { speechService } from '../utils/speech';

type QuestView = 'map' | 'stage';
type QuestPhase = 'summon' | 'forge' | 'battle' | 'victory';

interface PersistedQuestState {
  streak: number;
  hearts: number;
  gems: number;
  clearedByBook: Record<BookId, string[]>;
}

const QUEST_STORAGE_KEY = 'rootlab_quest_state_v1';

const DEFAULT_QUEST_STATE: PersistedQuestState = {
  streak: 1,
  hearts: 5,
  gems: 0,
  clearedByBook: {
    full150: [],
    core100: [],
  },
};

function loadQuestState(): PersistedQuestState {
  try {
    const raw = localStorage.getItem(QUEST_STORAGE_KEY);
    if (!raw) return DEFAULT_QUEST_STATE;
    const parsed = JSON.parse(raw) as Partial<PersistedQuestState>;
    return {
      streak: typeof parsed.streak === 'number' ? parsed.streak : 1,
      hearts: typeof parsed.hearts === 'number' ? parsed.hearts : 5,
      gems: typeof parsed.gems === 'number' ? parsed.gems : 0,
      clearedByBook: {
        full150: Array.isArray(parsed.clearedByBook?.full150)
          ? parsed.clearedByBook.full150
          : [],
        core100: Array.isArray(parsed.clearedByBook?.core100)
          ? parsed.clearedByBook.core100
          : [],
      },
    };
  } catch {
    return DEFAULT_QUEST_STATE;
  }
}

function saveQuestState(state: PersistedQuestState): void {
  try {
    localStorage.setItem(QUEST_STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Ignore storage quota errors
  }
}

interface XpPopup {
  id: number;
  text: string;
}

const RuneStoneEmblem: React.FC<{ rootDisplay: string }> = ({ rootDisplay }) => {
  const shortRoot = rootDisplay.split('/')[0].trim().slice(0, 7);
  return (
    <div className="relative mx-auto w-32 h-24 flex items-center justify-center anim-bob">
      <svg
        viewBox="0 0 180 124"
        className="w-full h-full drop-shadow-[0_12px_22px_rgba(8,4,24,0.6)]"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id="questRuneGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#FFE15D" />
            <stop offset="52%" stopColor="#E47533" />
            <stop offset="100%" stopColor="#8E303D" />
          </linearGradient>
          <linearGradient id="questInnerGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#2A124C" />
            <stop offset="100%" stopColor="#140829" />
          </linearGradient>
        </defs>
        <polygon
          points="90,8 152,38 138,108 42,108 28,38"
          fill="url(#questRuneGrad)"
        />
        <polygon
          points="90,18 140,43 128,99 52,99 40,43"
          fill="url(#questInnerGrad)"
        />
        <circle cx="90" cy="40" r="3" fill="#FFD438" opacity="0.85" />
      </svg>
      <span className="absolute inset-0 flex items-center justify-center pt-2 font-serif-word font-extrabold text-[19px] text-[#FFD438] tracking-tight">
        {shortRoot}
      </span>
    </div>
  );
};

export const QuestScreen: React.FC = () => {
  const { bookId, words, rootSections, morphemeInfo, stats, voiceEnabled } = useStudy();

  const stages = useMemo(
    () => generateQuestStages(bookId, rootSections, words, morphemeInfo),
    [bookId, rootSections, words, morphemeInfo]
  );

  const [persisted, setPersisted] = useState<PersistedQuestState>(() => loadQuestState());
  const [view, setView] = useState<QuestView>('map');
  const [activeStageIdx, setActiveStageIdx] = useState<number>(0);
  const [phase, setPhase] = useState<QuestPhase>('summon');

  // Forge state
  const [forgeWordIdx, setForgeWordIdx] = useState(0);
  const [placedTileKeys, setPlacedTileKeys] = useState<string[]>([]);
  const [forgeCompleted, setForgeCompleted] = useState(false);

  // Battle state
  const [battleIdx, setBattleIdx] = useState(0);
  const [assembledItems, setAssembledItems] = useState<QuestAssemblyItem[]>([]);
  const [selectedChoice, setSelectedChoice] = useState<number | null>(null);
  const [battleAnswered, setBattleAnswered] = useState(false);
  const [battleCorrect, setBattleCorrect] = useState(false);
  const [combo, setCombo] = useState(0);

  // FX & feedback state
  const [muted, setMuted] = useState(() => !voiceEnabled);
  const [popups, setPopups] = useState<XpPopup[]>([]);
  const [shakeTarget, setShakeTarget] = useState<string | null>(null);

  const confettiCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const popupIdRef = useRef(0);
  const confettiRafRef = useRef<number | null>(null);

  useEffect(() => {
    saveQuestState(persisted);
  }, [persisted]);

  useEffect(() => {
    soundFx.setMuted(muted);
  }, [muted]);

  // Reset to map when user switches lexicon book in Settings
  useEffect(() => {
    setView('map');
    setPhase('summon');
    speechService.stop();
  }, [bookId]);

  useEffect(() => {
    return () => {
      speechService.stop();
      if (confettiRafRef.current !== null) {
        cancelAnimationFrame(confettiRafRef.current);
      }
    };
  }, []);

  const clearedSet = useMemo(
    () => new Set(persisted.clearedByBook[bookId] ?? []),
    [persisted.clearedByBook, bookId]
  );

  // First un-cleared stage is current; cleared stages stay playable; later stages are locked
  const currentUnlockedIdx = useMemo(() => {
    const idx = stages.findIndex((s) => !clearedSet.has(s.id));
    return idx === -1 ? Math.max(0, stages.length - 1) : idx;
  }, [stages, clearedSet]);

  const activeStreak = useMemo(() => {
    const recentActiveDays = stats.recentDays.filter((d) => d > 0).length;
    return Math.max(persisted.streak, recentActiveDays, clearedSet.size > 0 ? 1 : 0);
  }, [persisted.streak, stats.recentDays, clearedSet.size]);

  const spawnXpPopup = useCallback((text: string) => {
    const id = ++popupIdRef.current;
    setPopups((prev) => [...prev, { id, text }]);
    window.setTimeout(() => {
      setPopups((prev) => prev.filter((p) => p.id !== id));
    }, 900);
  }, []);

  const triggerShake = useCallback((key: string) => {
    setShakeTarget(null);
    window.requestAnimationFrame(() => {
      setShakeTarget(key);
    });
    window.setTimeout(() => {
      setShakeTarget((cur) => (cur === key ? null : cur));
    }, 400);
  }, []);

  const launchConfetti = useCallback(() => {
    const canvas = confettiCanvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    canvas.width = canvas.offsetWidth;
    canvas.height = canvas.offsetHeight;
    const colors = ['#FFD438', '#8BB2FF', '#F07D48', '#F5B4B8', '#34D399'];
    const particles = Array.from({ length: 68 }, () => ({
      x: canvas.width / 2,
      y: canvas.height * 0.38,
      vx: (Math.random() - 0.5) * 13,
      vy: (Math.random() - 0.78) * 14,
      size: Math.random() * 6.5 + 3.5,
      color: colors[Math.floor(Math.random() * colors.length)],
      rot: Math.random() * 360,
      vRot: (Math.random() - 0.5) * 12,
    }));

    let frame = 0;
    const tick = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      for (const p of particles) {
        p.x += p.vx;
        p.y += p.vy;
        p.vy += 0.4;
        p.rot += p.vRot;
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate((p.rot * Math.PI) / 180);
        ctx.fillStyle = p.color;
        ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size * 0.65);
        ctx.restore();
      }
      frame++;
      if (frame < 80) {
        confettiRafRef.current = requestAnimationFrame(tick);
      } else {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
      }
    };
    if (confettiRafRef.current !== null) {
      cancelAnimationFrame(confettiRafRef.current);
    }
    confettiRafRef.current = requestAnimationFrame(tick);
  }, []);

  const activeStage: QuestStage | undefined = stages[activeStageIdx];

  const handleEnterStage = (idx: number) => {
    const st = stages[idx];
    if (!st) return;
    const isLocked = idx > currentUnlockedIdx && !clearedSet.has(st.id);
    if (isLocked) {
      soundFx.play('error');
      triggerShake(`map-node-${idx}`);
      return;
    }

    soundFx.play('pop');
    setActiveStageIdx(idx);
    setPhase('summon');
    setForgeWordIdx(0);
    setPlacedTileKeys([]);
    setForgeCompleted(false);
    setBattleIdx(0);
    setAssembledItems([]);
    setSelectedChoice(null);
    setBattleAnswered(false);
    setBattleCorrect(false);
    setCombo(0);
    setPersisted((prev) => ({
      ...prev,
      hearts: prev.hearts <= 0 ? 5 : prev.hearts,
    }));
    setView('stage');
  };

  const handleExitToMap = () => {
    soundFx.play('pop');
    speechService.stop();
    setView('map');
  };

  const handleStartForge = () => {
    soundFx.play('success');
    setPhase('forge');
    setForgeWordIdx(0);
    setPlacedTileKeys([]);
    setForgeCompleted(false);
  };

  const handleTapForgeTile = (tileKey: string) => {
    if (!activeStage || forgeCompleted) return;
    const fw: QuestForgeWord | undefined = activeStage.forgeWords[forgeWordIdx];
    if (!fw) return;

    const neededCount = fw.requiredTileKeys.filter((k) => k === tileKey).length;
    const placedCount = placedTileKeys.filter((k) => k === tileKey).length;

    if (neededCount > placedCount) {
      const nextPlaced = [...placedTileKeys, tileKey];
      setPlacedTileKeys(nextPlaced);
      soundFx.play('pop');

      if (nextPlaced.length >= fw.requiredTileKeys.length) {
        setForgeCompleted(true);
        setPersisted((prev) => ({ ...prev, gems: prev.gems + 10 }));
        soundFx.play('success');
        spawnXpPopup('+10 XP');
        window.setTimeout(() => {
          if (!muted) speechService.speak(fw.word.lemma, 'en-US');
        }, 160);
      }
    } else {
      soundFx.play('error');
      triggerShake(`forge-tile-${tileKey}`);
    }
  };

  const handleNextForgeWord = () => {
    if (!activeStage) return;
    if (forgeWordIdx < activeStage.forgeWords.length - 1) {
      soundFx.play('pop');
      setForgeWordIdx((i) => i + 1);
      setPlacedTileKeys([]);
      setForgeCompleted(false);
    } else {
      soundFx.play('success');
      setPhase('battle');
      setBattleIdx(0);
      setAssembledItems([]);
      setSelectedChoice(null);
      setBattleAnswered(false);
      setBattleCorrect(false);
    }
  };

  const handleTapAssemblyPool = (item: QuestAssemblyItem) => {
    if (battleAnswered) return;
    if (assembledItems.some((a) => a.poolId === item.poolId)) return;
    soundFx.play('pop');
    setAssembledItems((prev) => [...prev, item]);
  };

  const handleRemoveAssemblyAt = (idx: number) => {
    if (battleAnswered) return;
    soundFx.play('pop');
    setAssembledItems((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleSelectChoice = (idx: number) => {
    if (battleAnswered) return;
    soundFx.play('pop');
    setSelectedChoice(idx);
  };

  const handleCheckBattle = () => {
    if (!activeStage) return;
    const ch = activeStage.challenges[battleIdx];
    if (!ch) return;

    let isRight = false;
    if (ch.type === 'assembly') {
      if (assembledItems.length === 0 || !ch.answerSequence) return;
      isRight =
        assembledItems.length === ch.answerSequence.length &&
        assembledItems.every((item, idx) => item.key === ch.answerSequence![idx].key);
    } else {
      if (selectedChoice === null) return;
      isRight = selectedChoice === ch.answerIndex;
    }

    setBattleAnswered(true);
    setBattleCorrect(isRight);

    if (isRight) {
      const nextCombo = combo + 1;
      const bonus = 15 + nextCombo * 5;
      setCombo(nextCombo);
      setPersisted((prev) => ({ ...prev, gems: prev.gems + bonus }));
      soundFx.play('success');
      spawnXpPopup(`+${bonus} XP`);
      if (!muted) {
        if (ch.targetWord) {
          speechService.speak(ch.targetWord.lemma, 'en-US');
        } else if (ch.options && ch.answerIndex !== undefined && ch.options[ch.answerIndex]?.speakText) {
          speechService.speak(ch.options[ch.answerIndex].speakText!, 'en-US');
        }
      }
    } else {
      setCombo(0);
      setPersisted((prev) => ({
        ...prev,
        hearts: Math.max(0, prev.hearts - 1),
      }));
      soundFx.play('error');
      triggerShake('battle-card');
    }
  };

  const handleNextBattleStep = () => {
    if (!activeStage) return;
    if (persisted.hearts <= 0) {
      soundFx.play('pop');
      setPersisted((prev) => ({ ...prev, hearts: 5 }));
      setBattleIdx(0);
      setAssembledItems([]);
      setSelectedChoice(null);
      setBattleAnswered(false);
      setBattleCorrect(false);
      return;
    }

    if (battleIdx < activeStage.challenges.length - 1) {
      soundFx.play('pop');
      setBattleIdx((i) => i + 1);
      setAssembledItems([]);
      setSelectedChoice(null);
      setBattleAnswered(false);
      setBattleCorrect(false);
    } else {
      const alreadyCleared = clearedSet.has(activeStage.id);
      setPersisted((prev) => {
        const curList = prev.clearedByBook[bookId] ?? [];
        const nextList = alreadyCleared ? curList : [...curList, activeStage.id];
        return {
          ...prev,
          gems: prev.gems + activeStage.xpReward,
          streak: Math.max(1, prev.streak),
          clearedByBook: {
            ...prev.clearedByBook,
            [bookId]: nextList,
          },
        };
      });
      setPhase('victory');
      soundFx.play('fanfare');
      window.setTimeout(launchConfetti, 80);
    }
  };

  // Build exact SVG S-curve path through stage medallion centers
  const mapRowStride = 152;
  const mapSvgHeight = Math.max(400, stages.length * mapRowStride + 40);
  const mapPathD = useMemo(() => {
    if (stages.length === 0) return '';
    const coords = stages.map((st, idx) => ({
      x: 180 + st.offsetX,
      y: 66 + idx * mapRowStride,
    }));
    let d = `M ${coords[0].x} ${coords[0].y}`;
    for (let i = 1; i < coords.length; i++) {
      const prev = coords[i - 1];
      const curr = coords[i];
      const midY = (prev.y + curr.y) / 2;
      d += ` C ${prev.x} ${midY}, ${curr.x} ${midY}, ${curr.x} ${curr.y}`;
    }
    return d;
  }, [stages]);

  // Empty guard
  if (stages.length === 0) {
    return (
      <div className="flex-1 flex items-center justify-center p-6 text-center text-[#CFC3DF] text-[13px]">
        当前词书暂无足够可拆解的同根词族关卡，可在设置中切换「全套图文音」。
      </div>
    );
  }

  // Render View 1: Quest Map
  if (view === 'map') {
    const clearedCount = stages.filter((s) => clearedSet.has(s.id)).length;

    return (
      <div className="relative flex-1 min-h-0 flex flex-col px-2.5 py-2 overflow-hidden">
        <div className="relative w-full flex-1 min-h-0 rounded-[22px] block-stage overflow-hidden flex flex-col">
          {/* Ambient inner volumetric glow */}
          <div
            className="pointer-events-none absolute -top-24 -right-20 w-56 h-56 rounded-full opacity-25"
            style={{
              background: 'radial-gradient(circle, #D86232 0%, transparent 72%)',
            }}
          />
          <div
            className="pointer-events-none absolute -bottom-24 -left-16 w-60 h-60 rounded-full opacity-25"
            style={{
              background: 'radial-gradient(circle, #1E47A3 0%, transparent 72%)',
            }}
          />

          {/* Top 3-Metric Status Strip (Borderless Color Blocks) */}
          <div className="relative z-20 shrink-0 px-3 pt-3 pb-2 flex items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-[12px] block-terracotta">
              <Flame className="w-3.5 h-3.5 text-[#FFD438]" />
              <span className="text-[12px] font-extrabold font-num text-[#FBF5EE]">
                {activeStreak}
              </span>
            </div>

            <div className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-[12px] block-magenta">
              <Heart className="w-3.5 h-3.5 text-[#F5B4B8]" fill="currentColor" />
              <span className="text-[12px] font-extrabold font-num text-[#FBF5EE]">
                {persisted.hearts}
              </span>
            </div>

            <div className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-[12px] block-cobalt">
              <Sparkles className="w-3.5 h-3.5 text-[#FFD438]" />
              <span className="text-[12px] font-extrabold font-num text-[#8BB2FF]">
                {persisted.gems} XP
              </span>
            </div>

            <div className="text-[11px] font-num font-semibold text-[#CFC3DF] pl-1 whitespace-nowrap">
              {clearedCount}/{stages.length} 关
            </div>
          </div>

          {/* Scrollable S-Curved Vertical Adventure Path */}
          <div className="relative z-10 flex-1 min-h-0 overflow-y-auto no-scrollbar px-4 pt-2 pb-10">
            <div className="relative mx-auto w-full max-w-[360px]" style={{ minHeight: mapSvgHeight }}>
              {/* S-curve glowing path */}
              <svg
                viewBox={`0 0 360 ${mapSvgHeight}`}
                className="pointer-events-none absolute inset-x-0 top-0 w-full"
                style={{ height: mapSvgHeight }}
                preserveAspectRatio="xMidYMin slice"
                aria-hidden="true"
              >
                <path
                  d={mapPathD}
                  fill="none"
                  stroke="#130829"
                  strokeOpacity="0.65"
                  strokeWidth="16"
                  strokeLinecap="round"
                />
                <path
                  d={mapPathD}
                  fill="none"
                  stroke="#8BB2FF"
                  strokeOpacity="0.28"
                  strokeWidth="3.5"
                  strokeDasharray="8 10"
                  strokeLinecap="round"
                />
              </svg>

              {/* Stage Nodes positioned along the S-path */}
              {stages.map((st, idx) => {
                const isCleared = clearedSet.has(st.id);
                const isCurrent = !isCleared && idx === currentUnlockedIdx;
                const isLocked = !isCleared && idx > currentUnlockedIdx;
                const isShaking = shakeTarget === `map-node-${idx}`;
                const topPx = 18 + idx * mapRowStride;
                const shortRoot = st.rootDisplay.split('/')[0].trim();

                return (
                  <div
                    key={st.id}
                    className="absolute inset-x-0 flex flex-col items-center"
                    style={{
                      top: topPx,
                      transform: `translateX(${st.offsetX}px)`,
                    }}
                  >
                    {/* Active Stage Floating START Prompt */}
                    {isCurrent && (
                      <div className="mb-1.5 inline-flex items-center gap-1 px-2.5 py-0.5 rounded-xl block-cobalt shadow-lg anim-bob">
                        <Swords className="w-3 h-3 text-[#FFD438]" />
                        <span className="text-[10.5px] font-extrabold tracking-wider text-[#FFD438]">
                          START
                        </span>
                      </div>
                    )}

                    {/* Circular Stage Medallion */}
                    <div className={`relative flex items-center justify-center ${isCurrent ? '' : 'mt-5'}`}>
                      {isCurrent && (
                        <div
                          className="pointer-events-none absolute inset-0 rounded-full anim-node-ring"
                          style={{ background: 'rgba(255, 212, 56, 0.35)' }}
                        />
                      )}
                      <button
                        type="button"
                        onClick={() => handleEnterStage(idx)}
                        className={`relative z-10 w-[86px] h-[86px] rounded-full flex flex-col items-center justify-center border-0 cursor-pointer transition-transform active:scale-95 ${
                          isShaking ? 'anim-shake' : ''
                        } ${
                          isCleared
                            ? 'btn-solar-gold'
                            : isCurrent
                            ? 'block-terracotta shadow-[0_14px_30px_rgba(204,92,46,0.48),inset_0_1px_0_rgba(255,225,93,0.45)]'
                            : 'bg-[#241247]/90 shadow-[0_10px_22px_rgba(8,4,24,0.45),inset_0_1px_0_rgba(253,226,210,0.08)] text-[#8A79A8]'
                        }`}
                      >
                        {isLocked ? (
                          <>
                            <Lock className="w-4 h-4 text-[#9E8EB8] mb-0.5" />
                            <span className="font-serif-word text-[14px] font-bold text-[#9E8EB8] max-w-[70px] truncate">
                              {shortRoot}
                            </span>
                          </>
                        ) : (
                          <>
                            <span
                              className={`text-[9px] font-extrabold font-num tracking-wider uppercase ${
                                isCleared ? 'text-[#4B230B]/80' : 'text-[#FDE2D2]/85'
                              }`}
                            >
                              STAGE {st.stageNum}
                            </span>
                            <span
                              className={`font-serif-word font-extrabold leading-none my-0.5 max-w-[74px] truncate ${
                                shortRoot.length > 6 ? 'text-[15px]' : 'text-[19px]'
                              } ${isCleared ? 'text-[#1B0D35]' : 'text-[#FFD438]'}`}
                            >
                              {shortRoot}
                            </span>
                            {isCleared ? (
                              <Crown className="w-3.5 h-3.5 text-[#1B0D35]" />
                            ) : (
                              <span className="text-[9.5px] font-bold text-[#FBF5EE]/90 font-num">
                                {st.familyWords.length} 词
                              </span>
                            )}
                          </>
                        )}
                      </button>
                    </div>

                    {/* Stage Label Block */}
                    <div
                      onClick={() => handleEnterStage(idx)}
                      className="mt-2 px-3 py-1 rounded-[12px] block-elevated text-center cursor-pointer max-w-[164px]"
                    >
                      <div className="text-[11.5px] font-bold text-[#FBF5EE] truncate">
                        {st.title}
                      </div>
                      <div className="text-[10px] text-[#CFC3DF] truncate">
                        {st.coreMeaning}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Render View 2: Focus Stage Mode
  if (!activeStage) return null;

  const totalSteps = 1 + activeStage.forgeWords.length + activeStage.challenges.length;
  let currentStep = 0;
  if (phase === 'summon') {
    currentStep = 1;
  } else if (phase === 'forge') {
    currentStep = 1 + forgeWordIdx + (forgeCompleted ? 1 : 0.4);
  } else if (phase === 'battle') {
    currentStep =
      1 +
      activeStage.forgeWords.length +
      battleIdx +
      (battleAnswered && battleCorrect ? 1 : 0.35);
  } else {
    currentStep = totalSteps;
  }
  const progressPct = Math.min(100, Math.round((currentStep / totalSteps) * 100));

  const currentForgeWord: QuestForgeWord | undefined = activeStage.forgeWords[forgeWordIdx];
  const currentChallenge = activeStage.challenges[battleIdx];

  const renderMorphemeChipStyle = (role: string, isPrimary: boolean): string => {
    if (isPrimary) {
      return 'text-[#FFD438] shadow-[0_8px_20px_rgba(244,196,25,0.24),inset_0_1px_0_rgba(255,235,156,0.45)]';
    }
    if (role === 'prefix') {
      return 'block-cobalt text-[#8BB2FF]';
    }
    return 'bg-[#3A1652]/95 text-[#F07D48] shadow-[0_6px_14px_rgba(10,4,28,0.4),inset_0_1px_0_rgba(240,125,72,0.22)]';
  };

  const renderPrimaryBg = (isPrimary: boolean) =>
    isPrimary
      ? {
          background:
            'linear-gradient(145deg, rgba(204, 92, 46, 0.94) 0%, rgba(128, 35, 68, 0.96) 55%, rgba(62, 23, 98, 0.98) 100%)',
        }
      : undefined;

  return (
    <div className="relative flex-1 min-h-0 flex flex-col px-2.5 py-2 overflow-hidden">
      {/* Victory Confetti Canvas */}
      <canvas
        ref={confettiCanvasRef}
        className="pointer-events-none absolute inset-0 z-40 w-full h-full"
      />

      {/* Floating +XP Popups */}
      <div className="pointer-events-none absolute inset-0 z-40 overflow-hidden">
        {popups.map((p) => (
          <div
            key={p.id}
            className="absolute left-1/2 top-[42%] px-3 py-1 rounded-full btn-solar-gold font-extrabold font-num text-[12px] shadow-xl anim-xp-popup"
          >
            {p.text}
          </div>
        ))}
      </div>

      <div className="relative w-full flex-1 min-h-0 rounded-[22px] block-stage overflow-hidden p-3 flex flex-col">
        {/* Soft volumetric stage glow */}
        <div
          className="pointer-events-none absolute -top-20 left-1/2 -translate-x-1/2 w-[300px] h-[140px] rounded-full opacity-25"
          style={{
            background: 'radial-gradient(circle, #F4C419 0%, #B64E29 45%, transparent 72%)',
          }}
        />

        {/* Focus Top Bar */}
        <div className="relative z-20 shrink-0 flex items-center gap-2.5 pb-2">
          <button
            type="button"
            onClick={handleExitToMap}
            aria-label="退出关卡"
            className="w-8 h-8 rounded-[10px] block-elevated flex items-center justify-center text-[#CFC3DF] hover:text-[#FBF5EE] cursor-pointer border-0 shrink-0"
          >
            <X className="w-4 h-4" />
          </button>

          {/* Segmented Progress Bar */}
          <div className="flex-1 h-3 rounded-full bg-[#120826]/85 overflow-hidden p-0.5">
            <div
              className="h-full rounded-full transition-all duration-300"
              style={{
                width: `${Math.max(progressPct, 6)}%`,
                background: 'linear-gradient(90deg, #F5B4B8 0%, #FFD438 60%, #E47533 100%)',
              }}
            />
          </div>

          {combo >= 2 && (
            <span className="px-2 py-0.5 rounded-[8px] block-terracotta text-[11px] font-extrabold font-num text-[#FFD438] shrink-0">
              x{combo}
            </span>
          )}

          <button
            type="button"
            onClick={() => setMuted((m) => !m)}
            aria-label={muted ? '开启音效' : '静音'}
            className="w-8 h-8 rounded-[10px] block-elevated flex items-center justify-center text-[#CFC3DF] hover:text-[#FFD438] cursor-pointer border-0 shrink-0"
          >
            {muted ? <VolumeX className="w-3.5 h-3.5" /> : <Volume2 className="w-3.5 h-3.5" />}
          </button>

          <div className="flex items-center gap-1 text-[#F5B4B8] font-extrabold font-num text-[12.5px] shrink-0">
            <Heart className="w-3.5 h-3.5" fill="currentColor" />
            <span>{persisted.hearts}</span>
          </div>
        </div>

        {/* Phase Content */}
        <div className="relative z-10 flex-1 min-h-0 flex flex-col justify-between overflow-y-auto no-scrollbar">
          {/* PHASE 1: SUMMON THE ROOT */}
          {phase === 'summon' && (
            <>
              <div className="flex-1 flex flex-col items-center justify-center text-center py-2 space-y-4 anim-slam">
                <span className="px-3 py-1 rounded-[10px] block-plum text-[11px] font-bold tracking-wider text-[#FFD438]">
                  STAGE {activeStage.stageNum} · 唤醒核心词根
                </span>

                <div className="w-full rounded-[20px] block-elevated p-5 space-y-3.5">
                  <RuneStoneEmblem rootDisplay={activeStage.rootDisplay} />

                  <div>
                    <button
                      type="button"
                      onClick={() => {
                        const speakTarget =
                          activeStage.familyWords[0]?.lemma ||
                          activeStage.rootDisplay.split('/')[0].trim();
                        speechService.speak(speakTarget, 'en-US');
                      }}
                      className="inline-flex items-center gap-2 px-5 py-2 rounded-[16px] cursor-pointer border-0 transition-transform active:scale-95 shadow-[0_12px_26px_rgba(244,196,25,0.22)]"
                      style={{
                        background:
                          'linear-gradient(145deg, rgba(204, 92, 46, 0.92) 0%, rgba(128, 35, 68, 0.96) 55%, rgba(62, 23, 98, 0.98) 100%)',
                      }}
                    >
                      <span className="font-serif-word text-[30px] font-extrabold text-[#FFD438] leading-none">
                        {activeStage.rootDisplay}
                      </span>
                      <Volume2 className="w-4 h-4 text-[#FFE89E]" />
                    </button>

                    <div className="mt-3 text-[19px] font-extrabold text-[#FBF5EE]">
                      {activeStage.coreMeaning}
                    </div>
                  </div>

                  <p className="rounded-[14px] block-plum px-3.5 py-2.5 text-[12px] leading-relaxed text-[#E6DCF2]">
                    {activeStage.originHint}
                  </p>
                </div>
              </div>

              <button
                type="button"
                onClick={handleStartForge}
                className="mt-2 w-full h-12 rounded-[16px] btn-solar-gold font-extrabold text-[15px] flex items-center justify-center gap-1.5 cursor-pointer border-0 shrink-0 active:scale-[0.99] transition-transform"
              >
                <Zap className="w-4 h-4" />
                <span>激活词根能量</span>
              </button>
            </>
          )}

          {/* PHASE 2: MORPHEME FORGE */}
          {phase === 'forge' && currentForgeWord && (
            <>
              <div className="flex items-center justify-between gap-2 pb-1.5 shrink-0">
                <span className="text-[11.5px] font-bold font-num text-[#CFC3DF]">
                  词素熔炉 ({forgeWordIdx + 1}/{activeStage.forgeWords.length})
                </span>
                <span className="px-2.5 py-0.5 rounded-[10px] block-cobalt text-[11px] font-bold text-[#8BB2FF] truncate max-w-[215px]">
                  目标：{currentForgeWord.word.pos ? `${currentForgeWord.word.pos} ` : ''}
                  {shortMeaning(currentForgeWord.word.pos, currentForgeWord.word.meaningZh)}
                </span>
              </div>

              {/* Central Forge Altar */}
              <div className="flex-1 min-h-0 flex flex-col items-center justify-center rounded-[20px] block-elevated p-3.5 text-center overflow-y-auto no-scrollbar">
                {!forgeCompleted ? (
                  <div className="w-full space-y-3.5">
                    <div className="text-[11.5px] font-semibold text-[#CFC3DF]">
                      点击下方词素积木，吸附到主字根合成单词
                    </div>

                    {/* Forge Assembly Slots */}
                    <div className="flex flex-wrap items-center justify-center gap-2 py-2">
                      {(() => {
                        const consumedCounts = new Map<string, number>();
                        return currentForgeWord.parts.map((pt, idx) => {
                          if (pt.isPrimary) {
                            return (
                              <div
                                key={`${currentForgeWord.word.wordId}-slot-${idx}`}
                                style={renderPrimaryBg(true)}
                                className="px-3.5 py-2.5 rounded-[14px] shadow-[0_10px_24px_rgba(244,196,25,0.24),inset_0_1px_0_rgba(255,235,156,0.45)] flex flex-col items-center"
                              >
                                <span className="text-[9px] font-bold text-[#FFE89E]">
                                  主字根
                                </span>
                                <span className="font-serif-word text-[22px] font-extrabold text-[#FFD438] leading-tight">
                                  {pt.surface}
                                </span>
                              </div>
                            );
                          }

                          const totalPlacedForKey = placedTileKeys.filter(
                            (k) => k === pt.key
                          ).length;
                          const seenSoFar = consumedCounts.get(pt.key) ?? 0;
                          consumedCounts.set(pt.key, seenSoFar + 1);
                          const isPlaced = seenSoFar < totalPlacedForKey;

                          if (isPlaced) {
                            return (
                              <div
                                key={`${currentForgeWord.word.wordId}-slot-${idx}`}
                                className={`px-3 py-2 rounded-[12px] anim-slam flex flex-col items-center ${renderMorphemeChipStyle(
                                  pt.role,
                                  false
                                )}`}
                              >
                                <span className="text-[9px] font-bold opacity-85">
                                  {pt.role === 'prefix' ? '前缀' : '后缀'}
                                </span>
                                <span className="font-serif-word text-[17px] font-bold leading-tight">
                                  {pt.surface}
                                </span>
                              </div>
                            );
                          }

                          const isPref = pt.role === 'prefix';
                          return (
                            <div
                              key={`${currentForgeWord.word.wordId}-slot-${idx}`}
                              className={`px-3.5 py-2.5 rounded-[12px] text-[12px] font-bold ${
                                isPref
                                  ? 'bg-[#1B3B8C]/25 text-[#8BB2FF] ring-1 ring-dashed ring-[#8BB2FF]/45'
                                  : 'bg-[#CC5C2E]/20 text-[#F5A382] ring-1 ring-dashed ring-[#F07D48]/45'
                              }`}
                            >
                              {isPref ? '+ 前缀' : '+ 后缀'}
                            </div>
                          );
                        });
                      })()}
                    </div>

                    <div className="inline-block rounded-[10px] block-plum px-3 py-1.5 text-[11.5px] font-medium text-[#FDE2D2]">
                      提示线索：{currentForgeWord.bridge.split('→')[0].trim()}
                    </div>
                  </div>
                ) : (
                  /* Completed Word Reveal Card with Real GIF & Audio Example */
                  <div className="w-full space-y-2.5 anim-slam">
                    <div className="flex items-center justify-center gap-1.5 flex-wrap">
                      <span className="font-serif-word text-[28px] font-extrabold leading-none text-[#FFD438] word-hero-gold">
                        {currentForgeWord.word.lemma}
                      </span>
                      <button
                        type="button"
                        onClick={() =>
                          speechService.speak(currentForgeWord.word.lemma, 'en-US')
                        }
                        aria-label="朗读单词"
                        className="w-7 h-7 rounded-full block-cobalt flex items-center justify-center text-[#8BB2FF] cursor-pointer border-0"
                      >
                        <Volume2 className="w-3.5 h-3.5" />
                      </button>
                    </div>

                    {/* Color-coded Morpheme Formula */}
                    <div className="flex items-center justify-center gap-1 flex-wrap text-[12px]">
                      {currentForgeWord.parts.map((pt, idx) => (
                        <React.Fragment key={idx}>
                          {idx > 0 && <span className="text-[#9E8EB8]">+</span>}
                          <span
                            className="font-semibold"
                            style={{
                              color: pt.isPrimary ? '#FFD438' : roleColor(pt.role),
                            }}
                          >
                            {pt.surface}
                          </span>
                        </React.Fragment>
                      ))}
                    </div>

                    <div className="text-[14px] font-bold text-[#FBF5EE]">
                      <span className="text-[#F07D48] text-[12px] mr-1">
                        {currentForgeWord.word.pos}
                      </span>
                      {currentForgeWord.word.meaningZh}
                    </div>

                    <div className="rounded-[10px] block-plum px-2.5 py-1 text-[11px] text-[#FDE2D2]">
                      {currentForgeWord.bridge}
                    </div>

                    {/* Real GIF / Artwork Scene */}
                    <div className="relative w-full max-w-[196px] aspect-[4/3] mx-auto rounded-[12px] overflow-hidden bg-[#120826] shadow-[0_10px_22px_rgba(8,4,24,0.5)]">
                      <WordIllustration
                        wordId={currentForgeWord.word.wordId}
                        lemma={currentForgeWord.word.lemma}
                        gifFile={currentForgeWord.word.gifFile}
                      />
                    </div>

                    {/* Real MP3 / Speech Life Example */}
                    <button
                      type="button"
                      onClick={() =>
                        speechService.playAudioFile(
                          currentForgeWord.word.audioFile,
                          currentForgeWord.exampleEn
                        )
                      }
                      className="w-full rounded-[12px] block-plum hover:brightness-110 px-3 py-2 text-left cursor-pointer border-0 transition-all"
                    >
                      <div className="flex items-start gap-1.5 text-[11.5px] font-semibold text-[#FBF5EE] leading-snug">
                        <Volume2 className="w-3.5 h-3.5 text-[#FFD438] shrink-0 mt-0.5" />
                        <span>{currentForgeWord.exampleEn.replace(/<\/?c>/g, '')}</span>
                      </div>
                      <div className="text-[10.5px] text-[#CFC3DF] mt-0.5 pl-5">
                        {currentForgeWord.exampleZh}
                      </div>
                    </button>
                  </div>
                )}
              </div>

              {/* Bottom Affix Tile Tray / Next CTA */}
              <div className="mt-2.5 shrink-0">
                {!forgeCompleted ? (
                  <div className="rounded-[18px] block-plum p-2.5">
                    <div className="flex flex-wrap justify-center gap-2">
                      {activeStage.forgeTiles.map((tile) => {
                        const neededCount = currentForgeWord.requiredTileKeys.filter(
                          (k) => k === tile.key
                        ).length;
                        const placedCount = placedTileKeys.filter(
                          (k) => k === tile.key
                        ).length;
                        const isFullyUsed = neededCount > 0 && placedCount >= neededCount;
                        const isTargetNow = neededCount > placedCount;
                        const isShaking = shakeTarget === `forge-tile-${tile.key}`;

                        return (
                          <button
                            key={tile.key}
                            type="button"
                            disabled={isFullyUsed}
                            onClick={() => handleTapForgeTile(tile.key)}
                            className={`px-3 py-2 rounded-[12px] flex flex-col items-center min-w-[68px] border-0 cursor-pointer transition-all active:scale-95 ${renderMorphemeChipStyle(
                              tile.role,
                              false
                            )} ${isTargetNow ? 'anim-target-glow' : ''} ${
                              isFullyUsed ? 'opacity-35 cursor-not-allowed' : ''
                            } ${isShaking ? 'anim-shake' : ''}`}
                          >
                            <span className="font-serif-word text-[14.5px] font-extrabold leading-none">
                              {tile.surface}
                            </span>
                            <span className="text-[9.5px] text-[#CFC3DF] mt-1 max-w-[82px] truncate">
                              {tile.gloss}
                            </span>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={handleNextForgeWord}
                    className="w-full h-11 rounded-[15px] btn-solar-gold font-extrabold text-[14px] flex items-center justify-center gap-1.5 cursor-pointer border-0 active:scale-[0.99] transition-transform"
                  >
                    <span>
                      {forgeWordIdx < activeStage.forgeWords.length - 1
                        ? '锻造下一个词'
                        : '进入守卫试炼'}
                    </span>
                    <ArrowRight className="w-4 h-4" />
                  </button>
                )}
              </div>
            </>
          )}

          {/* PHASE 3: GUARDIAN BATTLE */}
          {phase === 'battle' && currentChallenge && (
            <>
              <div
                className={`flex-1 min-h-0 rounded-[20px] block-elevated p-3.5 flex flex-col justify-between overflow-y-auto no-scrollbar ${
                  shakeTarget === 'battle-card' ? 'anim-shake' : 'anim-slam'
                }`}
              >
                <div className="space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="px-2.5 py-0.5 rounded-[9px] block-magenta text-[11px] font-bold text-[#F5B4B8]">
                      {currentChallenge.badge}
                    </span>
                    <span className="text-[11px] font-bold font-num text-[#CFC3DF]">
                      {battleIdx + 1} / {activeStage.challenges.length}
                    </span>
                  </div>

                  <h3 className="text-[16px] font-extrabold text-[#FBF5EE] leading-snug">
                    {currentChallenge.prompt}
                  </h3>

                  {currentChallenge.subPrompt && (
                    <p className="text-[12px] text-[#CFC3DF] leading-relaxed">
                      {currentChallenge.subPrompt}
                    </p>
                  )}

                  {/* Formula clue row for formula challenge */}
                  {currentChallenge.formula && (
                    <div className="flex flex-wrap items-center justify-center gap-1.5 rounded-[14px] block-plum p-2.5">
                      {currentChallenge.formula.map((f, idx) => (
                        <React.Fragment key={idx}>
                          {idx > 0 && <span className="text-[#9E8EB8] font-bold">+</span>}
                          <span
                            style={renderPrimaryBg(f.isPrimary)}
                            className={`px-2.5 py-1 rounded-[10px] text-[11.5px] font-bold ${renderMorphemeChipStyle(
                              f.role,
                              f.isPrimary
                            )}`}
                          >
                            {f.surface} ({f.gloss})
                          </span>
                        </React.Fragment>
                      ))}
                    </div>
                  )}

                  {/* Visual GIF scene for visual challenge */}
                  {currentChallenge.kind === 'visual' && currentChallenge.visualWord && (
                    <div className="relative w-full max-w-[196px] aspect-[4/3] mx-auto rounded-[12px] overflow-hidden bg-[#120826] shadow-[0_10px_22px_rgba(8,4,24,0.5)]">
                      <WordIllustration
                        wordId={currentChallenge.visualWord.wordId}
                        lemma={currentChallenge.visualWord.lemma}
                        gifFile={currentChallenge.visualWord.gifFile}
                      />
                    </div>
                  )}

                  {/* Assembly Challenge Mode */}
                  {currentChallenge.type === 'assembly' && currentChallenge.pool && (
                    <div className="space-y-3 pt-1">
                      <div className="min-h-[56px] rounded-[14px] bg-[#140829]/75 ring-1 ring-dashed ring-[#8BB2FF]/45 p-2 flex flex-wrap items-center justify-center gap-1.5">
                        {assembledItems.length === 0 && (
                          <span className="text-[11.5px] text-[#9E8EB8]">
                            按构词顺序点击下方词素积木
                          </span>
                        )}
                        {assembledItems.map((item, idx) => (
                          <button
                            key={item.poolId}
                            type="button"
                            onClick={() => handleRemoveAssemblyAt(idx)}
                            className={`px-3 py-1.5 rounded-[10px] font-serif-word text-[14px] font-bold border-0 cursor-pointer anim-slam ${renderMorphemeChipStyle(
                              item.role,
                              item.role === 'root'
                            )}`}
                            style={renderPrimaryBg(item.role === 'root')}
                          >
                            {item.surface}
                          </button>
                        ))}
                      </div>

                      <div className="flex flex-wrap justify-center gap-2">
                        {currentChallenge.pool.map((item) => {
                          const used = assembledItems.some(
                            (a) => a.poolId === item.poolId
                          );
                          const isRoot = item.role === 'root';
                          return (
                            <button
                              key={item.poolId}
                              type="button"
                              disabled={battleAnswered || used}
                              onClick={() => handleTapAssemblyPool(item)}
                              style={renderPrimaryBg(isRoot)}
                              className={`px-3 py-2 rounded-[12px] flex flex-col items-center border-0 cursor-pointer transition-all active:scale-95 ${renderMorphemeChipStyle(
                                item.role,
                                isRoot
                              )} ${used ? 'opacity-30 cursor-not-allowed' : ''}`}
                            >
                              <span className="font-serif-word text-[14.5px] font-bold leading-none">
                                {item.surface}
                              </span>
                              <span className="text-[9.5px] text-[#CFC3DF] mt-1 max-w-[78px] truncate">
                                {item.gloss}
                              </span>
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* Multiple Choice Mode */}
                  {currentChallenge.type === 'choice' && currentChallenge.options && (
                    <div className="space-y-2 pt-0.5">
                      {currentChallenge.options.map((opt, idx) => {
                        const isPicked = selectedChoice === idx;
                        const isCorrectOpt = idx === currentChallenge.answerIndex;

                        let optClass =
                          'block-plum text-[#FBF5EE] hover:brightness-110';
                        if (battleAnswered) {
                          if (isCorrectOpt) {
                            optClass =
                              'bg-[#14533C] text-[#A7F3D0] shadow-[0_10px_22px_rgba(34,197,94,0.28)]';
                          } else if (isPicked) {
                            optClass =
                              'bg-[#7A1E2E] text-[#FECDD3] shadow-[0_8px_18px_rgba(201,75,56,0.28)]';
                          } else {
                            optClass = 'block-plum opacity-55 text-[#CFC3DF]';
                          }
                        } else if (isPicked) {
                          optClass =
                            'block-cobalt text-[#FFD438] ring-1 ring-[#FFD438]/60';
                        }

                        return (
                          <button
                            key={idx}
                            type="button"
                            disabled={battleAnswered}
                            onClick={() => handleSelectChoice(idx)}
                            className={`w-full px-3.5 py-2.5 rounded-[14px] text-left flex items-center justify-between gap-2 border-0 cursor-pointer transition-all ${optClass}`}
                          >
                            <span className="text-[13.5px] font-bold leading-snug">
                              {opt.label}
                            </span>
                            {battleAnswered && (
                              <span className="text-[11px] opacity-90 shrink-0 max-w-[140px] truncate">
                                {opt.sub}
                              </span>
                            )}
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>

              {/* Bottom Check / Feedback Footer */}
              <div className="mt-2.5 shrink-0">
                {!battleAnswered ? (
                  <button
                    type="button"
                    disabled={
                      currentChallenge.type === 'assembly'
                        ? assembledItems.length === 0
                        : selectedChoice === null
                    }
                    onClick={handleCheckBattle}
                    className="w-full h-11 rounded-[15px] btn-solar-gold disabled:opacity-40 disabled:cursor-not-allowed font-extrabold text-[14px] flex items-center justify-center gap-1.5 cursor-pointer border-0 active:scale-[0.99] transition-transform"
                  >
                    <Swords className="w-4 h-4" />
                    <span>确认出招</span>
                  </button>
                ) : (
                  <div
                    className={`rounded-[16px] p-3 space-y-2 anim-slam ${
                      battleCorrect ? 'bg-[#14533C]/90' : 'bg-[#6B1D2F]/90'
                    }`}
                  >
                    <div className="flex items-center justify-between text-[12.5px] font-bold">
                      <span className="flex items-center gap-1.5 text-[#FBF5EE]">
                        {battleCorrect ? (
                          <>
                            <Check className="w-4 h-4 text-[#34D399]" />
                            <span>破阵成功！</span>
                          </>
                        ) : persisted.hearts <= 0 ? (
                          <span>体力耗尽，立即满血重试</span>
                        ) : (
                          <span>
                            差一点，正确答案：
                            {currentChallenge.targetWord?.lemma}
                          </span>
                        )}
                      </span>
                    </div>

                    <button
                      type="button"
                      onClick={handleNextBattleStep}
                      className="w-full h-10 rounded-[13px] btn-solar-gold font-extrabold text-[13.5px] flex items-center justify-center gap-1.5 cursor-pointer border-0"
                    >
                      <span>
                        {persisted.hearts <= 0
                          ? '满血复活再试一次'
                          : battleIdx < activeStage.challenges.length - 1
                          ? '继续下一关'
                          : '领取通关奖励'}
                      </span>
                      <ArrowRight className="w-4 h-4" />
                    </button>
                  </div>
                )}
              </div>
            </>
          )}

          {/* PHASE 4: STAGE VICTORY */}
          {phase === 'victory' && (
            <>
              <div className="flex-1 flex flex-col items-center justify-center text-center py-2 anim-slam">
                <div className="w-full rounded-[22px] block-elevated p-5 space-y-4">
                  <div className="flex justify-center items-end gap-2">
                    <Star className="w-8 h-8 text-[#FFD438]" fill="currentColor" />
                    <Star className="w-11 h-11 text-[#FFD438]" fill="currentColor" />
                    <Star className="w-8 h-8 text-[#FFD438]" fill="currentColor" />
                  </div>

                  <div>
                    <span className="px-3 py-1 rounded-[10px] block-plum text-[11px] font-bold text-[#FFD438]">
                      STAGE {activeStage.stageNum} 通关达成
                    </span>
                    <h2 className="mt-2.5 text-[22px] font-extrabold text-[#FBF5EE]">
                      征服「{activeStage.title}」
                    </h2>
                    <div className="mt-2 inline-flex items-center gap-1.5 px-3.5 py-1 rounded-[12px] block-cobalt text-[13px] font-extrabold font-num text-[#8BB2FF]">
                      <Sparkles className="w-3.5 h-3.5 text-[#FFD438]" />
                      <span>+{activeStage.xpReward} XP</span>
                    </div>
                  </div>

                  <div className="rounded-[16px] block-plum p-3.5">
                    <div className="text-[11px] font-bold text-[#CFC3DF] mb-2">
                      已解锁 [{activeStage.rootDisplay}] 同根词族：
                    </div>
                    <div className="flex flex-wrap justify-center gap-1.5">
                      {activeStage.familyWords.map((fw) => (
                        <button
                          key={fw.wordId}
                          type="button"
                          onClick={() => speechService.speak(fw.lemma, 'en-US')}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-[10px] block-elevated hover:brightness-115 text-[11.5px] font-bold text-[#FBF5EE] cursor-pointer border-0 active:scale-95 transition-transform"
                        >
                          <span>{fw.lemma}</span>
                          <Volume2 className="w-3 h-3 text-[#FFD438]" />
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              <button
                type="button"
                onClick={handleExitToMap}
                className="mt-2 w-full h-12 rounded-[16px] btn-solar-gold font-extrabold text-[15px] flex items-center justify-center gap-1.5 cursor-pointer border-0 shrink-0 active:scale-[0.99] transition-transform"
              >
                <Crown className="w-4 h-4" />
                <span>返回闯关地图</span>
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
