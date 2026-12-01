import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import rawLexicon100 from './lexicon100.json';
import rawLexiconFull150 from './lexiconFull150.json';
import {
  groupWordsByRoot,
  RootGroupedWord,
  RootSection,
} from './rootGrouping';
import {
  LexiconData,
  LibraryFilter,
  Mastery,
  MasteryValue,
  MorphemeInfo,
  splitLabel,
  StudyEvent,
  StudyStats,
  WordEntry,
  WordProgress,
} from '../types/lexicon';

export type BookId = 'full150' | 'core100';

const BOOKS: Record<BookId, LexiconData> = {
  full150: rawLexiconFull150 as LexiconData,
  core100: rawLexicon100 as LexiconData,
};

const STORAGE_PROGRESS_KEY = 'rootlab_user_progress_v1';
const STORAGE_EVENTS_KEY = 'rootlab_user_events_v1';
const STORAGE_SETTINGS_KEY = 'rootlab_app_settings_v3';

interface AppSettings {
  bookId: BookId;
  voiceEnabled: boolean;
  autoAdvance: boolean;
  autoPlayAnimation: boolean;
  dailyGoal: number;
  lastWordId: string;
}

const DEFAULT_SETTINGS: AppSettings = {
  bookId: 'full150',
  voiceEnabled: true,
  autoAdvance: false,
  autoPlayAnimation: true,
  dailyGoal: 10,
  lastWordId: '',
};

function loadJson<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return fallback;
    return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
}

function saveJson<T>(key: string, value: T): void {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Ignore storage quota errors
  }
}

function computeStats(
  words: WordEntry[],
  progress: Record<string, WordProgress>,
  events: StudyEvent[]
): StudyStats {
  let known = 0;
  let fuzzy = 0;
  let unknown = 0;
  let starred = 0;
  let reviews = 0;
  let learned = 0;

  const bookIds = new Set(words.map((w) => w.wordId));

  for (const p of Object.values(progress)) {
    if (!bookIds.has(p.wordId)) continue;
    reviews += p.reviewCount;
    if (p.starred) starred++;
    switch (p.mastery) {
      case Mastery.KNOWN:
        known++;
        learned++;
        break;
      case Mastery.FUZZY:
        fuzzy++;
        learned++;
        break;
      case Mastery.UNKNOWN:
        unknown++;
        learned++;
        break;
      default:
        break;
    }
  }

  const today = new Date();
  const days: Date[] = Array.from({ length: 7 }, (_, i) => {
    return new Date(today.getFullYear(), today.getMonth(), today.getDate() - (6 - i));
  });
  const buckets = [0, 0, 0, 0, 0, 0, 0];

  for (const ev of events) {
    if (!ev.action.startsWith('mastery:')) continue;
    const when = new Date(ev.createdAt);
    if (Number.isNaN(when.getTime())) continue;
    for (let i = 0; i < days.length; i++) {
      const d = days[i];
      if (
        when.getFullYear() === d.getFullYear() &&
        when.getMonth() === d.getMonth() &&
        when.getDate() === d.getDate()
      ) {
        buckets[i]++;
      }
    }
  }

  return {
    total: words.length,
    learned,
    known,
    fuzzy,
    unknown,
    starred,
    reviews,
    recentDays: buckets,
  };
}

interface StudyContextValue {
  bookId: BookId;
  setBookId: (id: BookId) => void;
  words: RootGroupedWord[];
  rootSections: RootSection[];
  version: string;
  index: number;
  total: number;
  current: RootGroupedWord | null;
  currentRootSection: RootSection | null;
  progress: Record<string, WordProgress>;
  stats: StudyStats;
  voiceEnabled: boolean;
  autoAdvance: boolean;
  autoPlayAnimation: boolean;
  dailyGoal: number;
  libraryFilter: LibraryFilter;
  libraryQuery: string;
  masteryOf: (wordId: string) => MasteryValue;
  isStarred: (wordId: string) => boolean;
  next: () => void;
  previous: () => void;
  jumpTo: (idx: number) => void;
  jumpToWordId: (wordId: string) => void;
  recordMastery: (mastery: MasteryValue, advance?: boolean) => void;
  toggleStar: (wordId: string) => void;
  setVoice: (value: boolean) => void;
  setAutoAdvance: (value: boolean) => void;
  setAutoPlay: (value: boolean) => void;
  setDailyGoal: (value: number) => void;
  setLibraryFilter: (filter: LibraryFilter) => void;
  setLibraryQuery: (query: string) => void;
  filteredWords: () => RootGroupedWord[];
  filteredSections: () => RootSection[];
  relatedWords: (form: string) => WordEntry[];
  morphemeInfo: (form: string) => MorphemeInfo | null;
  resetProgress: () => void;
}

const StudyContext = createContext<StudyContextValue | null>(null);

export const StudyProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [settings, setSettings] = useState<AppSettings>(() => {
    const saved = loadJson<Partial<AppSettings>>(STORAGE_SETTINGS_KEY, {});
    const bookId: BookId = saved.bookId === 'core100' ? 'core100' : 'full150';
    return {
      bookId,
      voiceEnabled: saved.voiceEnabled ?? DEFAULT_SETTINGS.voiceEnabled,
      autoAdvance: saved.autoAdvance ?? DEFAULT_SETTINGS.autoAdvance,
      autoPlayAnimation: saved.autoPlayAnimation ?? DEFAULT_SETTINGS.autoPlayAnimation,
      dailyGoal: saved.dailyGoal ?? DEFAULT_SETTINGS.dailyGoal,
      lastWordId: saved.lastWordId ?? '',
    };
  });

  const activeLexicon = BOOKS[settings.bookId];

  const { orderedWords: words, sections: rootSections } = useMemo(
    () => groupWordsByRoot(activeLexicon.words),
    [activeLexicon]
  );
  const total = words.length;

  const [progress, setProgress] = useState<Record<string, WordProgress>>(() =>
    loadJson<Record<string, WordProgress>>(STORAGE_PROGRESS_KEY, {})
  );
  const [events, setEvents] = useState<StudyEvent[]>(() =>
    loadJson<StudyEvent[]>(STORAGE_EVENTS_KEY, [])
  );

  const [libraryFilter, setLibraryFilter] = useState<LibraryFilter>('all');
  const [libraryQuery, setLibraryQuery] = useState<string>('');

  const index = useMemo(() => {
    const idx = words.findIndex((w) => w.wordId === settings.lastWordId);
    return idx >= 0 ? idx : 0;
  }, [words, settings.lastWordId]);

  const current = total > 0 ? words[index] ?? words[0] : null;

  const currentRootSection = useMemo(() => {
    if (!current) return null;
    return rootSections.find((s) => s.meta.key === current.rootMeta.key) ?? null;
  }, [current, rootSections]);

  useEffect(() => {
    saveJson(STORAGE_SETTINGS_KEY, settings);
  }, [settings]);

  useEffect(() => {
    saveJson(STORAGE_PROGRESS_KEY, progress);
  }, [progress]);

  useEffect(() => {
    saveJson(STORAGE_EVENTS_KEY, events);
  }, [events]);

  const stats = useMemo(
    () => computeStats(words, progress, events),
    [words, progress, events]
  );

  const masteryOf = useCallback(
    (wordId: string): MasteryValue => progress[wordId]?.mastery ?? Mastery.NONE,
    [progress]
  );

  const isStarred = useCallback(
    (wordId: string): boolean => progress[wordId]?.starred ?? false,
    [progress]
  );

  const recordView = useCallback((wordId: string) => {
    const now = new Date().toISOString();
    setEvents((prev) => [...prev.slice(-1999), { wordId, action: 'view', createdAt: now }]);
  }, []);

  const jumpTo = useCallback(
    (idx: number) => {
      if (total === 0 || idx < 0 || idx >= total) return;
      const wid = words[idx].wordId;
      setSettings((prev) => ({ ...prev, lastWordId: wid }));
      recordView(wid);
    },
    [total, words, recordView]
  );

  const next = useCallback(() => {
    if (total === 0) return;
    const nextIdx = (index + 1) % total;
    jumpTo(nextIdx);
  }, [index, total, jumpTo]);

  const previous = useCallback(() => {
    if (total === 0) return;
    const prevIdx = (index - 1 + total) % total;
    jumpTo(prevIdx);
  }, [index, total, jumpTo]);

  const jumpToWordId = useCallback(
    (wordId: string) => {
      const idx = words.findIndex((w) => w.wordId === wordId);
      if (idx >= 0) {
        jumpTo(idx);
      }
    },
    [words, jumpTo]
  );

  const setBookId = useCallback((bookId: BookId) => {
    const nextGrouped = groupWordsByRoot(BOOKS[bookId].words).orderedWords;
    setSettings((prev) => ({
      ...prev,
      bookId,
      lastWordId: nextGrouped[0]?.wordId ?? '',
    }));
  }, []);

  const recordMastery = useCallback(
    (mastery: MasteryValue, advance = false) => {
      if (!current) return;
      const now = new Date().toISOString();
      const wid = current.wordId;
      setProgress((prev) => {
        const existing = prev[wid];
        return {
          ...prev,
          [wid]: {
            wordId: wid,
            mastery,
            reviewCount: (existing?.reviewCount ?? 0) + 1,
            starred: existing?.starred ?? false,
            firstSeen: existing?.firstSeen ?? now,
            lastSeen: now,
          },
        };
      });
      setEvents((prev) => [
        ...prev.slice(-1999),
        { wordId: wid, action: `mastery:${mastery}`, createdAt: now },
      ]);
      if (advance) {
        next();
      }
    },
    [current, next]
  );

  const toggleStar = useCallback((wordId: string) => {
    const now = new Date().toISOString();
    setProgress((prev) => {
      const existing = prev[wordId];
      return {
        ...prev,
        [wordId]: {
          wordId,
          mastery: existing?.mastery ?? Mastery.NONE,
          reviewCount: existing?.reviewCount ?? 0,
          starred: !(existing?.starred ?? false),
          firstSeen: existing?.firstSeen ?? now,
          lastSeen: now,
        },
      };
    });
  }, []);

  const setVoice = useCallback((value: boolean) => {
    setSettings((prev) => ({ ...prev, voiceEnabled: value }));
  }, []);

  const setAutoAdvance = useCallback((value: boolean) => {
    setSettings((prev) => ({ ...prev, autoAdvance: value }));
  }, []);

  const setAutoPlay = useCallback((value: boolean) => {
    setSettings((prev) => ({ ...prev, autoPlayAnimation: value }));
  }, []);

  const setDailyGoal = useCallback((value: number) => {
    setSettings((prev) => ({ ...prev, dailyGoal: Math.max(5, Math.min(50, value)) }));
  }, []);

  const matchesWord = useCallback(
    (w: RootGroupedWord) => {
      const m = masteryOf(w.wordId);
      const matchesFilter =
        libraryFilter === 'unlearned'
          ? m === Mastery.NONE
          : libraryFilter === 'unknown'
          ? m === Mastery.UNKNOWN
          : libraryFilter === 'fuzzy'
          ? m === Mastery.FUZZY
          : libraryFilter === 'known'
          ? m === Mastery.KNOWN
          : libraryFilter === 'starred'
          ? isStarred(w.wordId)
          : libraryFilter === 'review'
          ? m === Mastery.UNKNOWN || m === Mastery.FUZZY
          : true;

      if (!matchesFilter) return false;
      const q = libraryQuery.trim().toLowerCase();
      if (!q) return true;
      return (
        w.lemma.toLowerCase().includes(q) ||
        w.meaningZh.toLowerCase().includes(q) ||
        splitLabel(w).toLowerCase().includes(q) ||
        w.synthesis.toLowerCase().includes(q) ||
        w.rootMeta.display.toLowerCase().includes(q) ||
        w.rootMeta.gloss.toLowerCase().includes(q)
      );
    },
    [libraryFilter, libraryQuery, masteryOf, isStarred]
  );

  const filteredWords = useCallback(() => {
    return words.filter(matchesWord);
  }, [words, matchesWord]);

  const filteredSections = useCallback(() => {
    return rootSections
      .map((sec) => ({
        meta: sec.meta,
        words: sec.words.filter(matchesWord),
      }))
      .filter((sec) => sec.words.length > 0);
  }, [rootSections, matchesWord]);

  const relatedWords = useCallback(
    (form: string): WordEntry[] => {
      const ids = activeLexicon.wordMorphemes[form] ?? [];
      const byId = new Map(words.map((w) => [w.wordId, w]));
      return ids
        .map((id) => byId.get(id))
        .filter((w): w is RootGroupedWord => Boolean(w));
    },
    [activeLexicon, words]
  );

  const morphemeInfo = useCallback(
    (form: string): MorphemeInfo | null => {
      return activeLexicon.morphemes[form] ?? null;
    },
    [activeLexicon]
  );

  const resetProgress = useCallback(() => {
    setProgress({});
    setEvents([]);
  }, []);

  const value: StudyContextValue = {
    bookId: settings.bookId,
    setBookId,
    words,
    rootSections,
    version: activeLexicon.version,
    index,
    total,
    current,
    currentRootSection,
    progress,
    stats,
    voiceEnabled: settings.voiceEnabled,
    autoAdvance: settings.autoAdvance,
    autoPlayAnimation: settings.autoPlayAnimation,
    dailyGoal: settings.dailyGoal,
    libraryFilter,
    libraryQuery,
    masteryOf,
    isStarred,
    next,
    previous,
    jumpTo,
    jumpToWordId,
    recordMastery,
    toggleStar,
    setVoice,
    setAutoAdvance,
    setAutoPlay,
    setDailyGoal,
    setLibraryFilter,
    setLibraryQuery,
    filteredWords,
    filteredSections,
    relatedWords,
    morphemeInfo,
    resetProgress,
  };

  return <StudyContext.Provider value={value}>{children}</StudyContext.Provider>;
};

export function useStudy(): StudyContextValue {
  const ctx = useContext(StudyContext);
  if (!ctx) {
    throw new Error('useStudy must be used inside StudyProvider');
  }
  return ctx;
}
