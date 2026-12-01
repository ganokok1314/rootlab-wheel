import React from 'react';
import { Layers, Search, SlidersHorizontal, Star } from 'lucide-react';
import { useStudy } from '../data/studyContext';
import {
  LibraryFilter,
  Mastery,
  masteryLabel,
  splitLabel,
} from '../types/lexicon';

interface LibraryScreenProps {
  onGoStudy: () => void;
  onOpenSettings: () => void;
}

const FILTERS: { key: LibraryFilter; label: string }[] = [
  { key: 'all', label: '全部' },
  { key: 'unlearned', label: '未学' },
  { key: 'unknown', label: '不认识' },
  { key: 'fuzzy', label: '模糊' },
  { key: 'known', label: '认识' },
  { key: 'starred', label: '收藏' },
  { key: 'review', label: '待复习' },
];

function statusTextClass(mastery: number): string {
  switch (mastery) {
    case Mastery.KNOWN:
      return 'text-[#34D399]';
    case Mastery.FUZZY:
      return 'text-[#FFD438]';
    case Mastery.UNKNOWN:
      return 'text-[#F07D48]';
    default:
      return 'text-[#9E8EB8]';
  }
}

export const LibraryScreen: React.FC<LibraryScreenProps> = ({
  onGoStudy,
  onOpenSettings,
}) => {
  const {
    total,
    stats,
    libraryFilter,
    libraryQuery,
    setLibraryFilter,
    setLibraryQuery,
    filteredSections,
    masteryOf,
    isStarred,
    toggleStar,
    jumpToWordId,
  } = useStudy();

  const sections = filteredSections();
  const visibleCount = sections.reduce((sum, sec) => sum + sec.words.length, 0);

  return (
    <div className="flex-1 overflow-y-auto px-3.5 py-4">
      <div className="max-w-full mx-auto">
        <header className="flex items-center justify-between mb-5">
          <div>
            <h1 className="text-[22px] font-bold text-[#FBF5EE]">
              <span className="font-serif-word text-[#FFD438]">按词根分组词表</span>
              <span className="ml-2 text-[18px] text-[#CFC3DF] font-num">· {total} 词</span>
            </h1>
            <p className="text-[12px] text-[#CFC3DF] mt-1 font-num">
              当前 {visibleCount} 词 · {sections.length} 组词根 · 已学 {stats.learned} / {total}
            </p>
          </div>
          <button
            type="button"
            onClick={onOpenSettings}
            title="设置"
            className="p-2.5 rounded-xl text-[#CFC3DF] hover:text-[#FFD438] block-elevated cursor-pointer border-0 transition-transform hover:-translate-y-0.5"
          >
            <SlidersHorizontal className="w-5 h-5" />
          </button>
        </header>

        {/* Borderless Search Color Block */}
        <div className="relative flex items-center">
          <Search className="w-4.5 h-4.5 text-[#9E8EB8] absolute left-4 pointer-events-none" />
          <input
            type="text"
            value={libraryQuery}
            onChange={(e) => setLibraryQuery(e.target.value)}
            placeholder="搜索单词 / 词根 / 词元 / 释义"
            className="w-full h-12 pl-11 pr-4 rounded-[16px] block-elevated border-0 text-[15px] text-[#FBF5EE] placeholder:text-[#9E8EB8] focus:outline-none focus:ring-2 focus:ring-[#FFD438]/60"
          />
        </div>

        {/* Borderless Filter Segmented Bar */}
        <div className="mt-3.5 flex items-center gap-1.5 p-1.5 block-plum rounded-[16px] overflow-x-auto border-0">
          {FILTERS.map((f) => {
            const selected = libraryFilter === f.key;
            return (
              <button
                key={f.key}
                type="button"
                onClick={() => setLibraryFilter(f.key)}
                className={`px-3.5 py-1.5 rounded-[11px] text-[12px] font-semibold whitespace-nowrap shrink-0 transition-all cursor-pointer border-0 ${
                  selected
                    ? 'block-cobalt text-[#FFD438]'
                    : 'bg-transparent text-[#CFC3DF] hover:text-[#FBF5EE] hover:bg-white/5'
                }`}
              >
                {f.label}
              </button>
            );
          })}
        </div>

        {/* Root-Grouped Word Sections */}
        <div className="mt-6 space-y-7 pb-10">
          {sections.length === 0 ? (
            <div className="py-16 text-center text-[14px] text-[#CFC3DF] block-stage rounded-[24px] border-0">
              没有符合条件的词
            </div>
          ) : (
            sections.map((section) => (
              <section key={section.meta.key} className="space-y-2.5">
                {/* Root Group Header — Color Block Accent */}
                <div className="flex items-center justify-between px-3 py-2 rounded-[14px] block-cobalt border-0">
                  <div className="flex items-center gap-2 min-w-0">
                    <Layers className="w-3.5 h-3.5 text-[#FFD438] shrink-0" />
                    <span className="text-[15px] font-bold text-[#FFD438] font-serif-word">
                      {section.meta.display}
                    </span>
                    <span className="text-[#7896DE]">·</span>
                    <span className="text-[13px] text-[#FBF5EE] truncate">
                      {section.meta.gloss}
                    </span>
                  </div>
                  <span className="text-[11px] font-num text-[#C8DAFF] shrink-0">
                    {section.words.length} 词
                  </span>
                </div>

                {/* Borderless Color-Block Word Cards */}
                <div className="space-y-2.5">
                  {section.words.map((w) => {
                    const mastery = masteryOf(w.wordId);
                    const starred = isStarred(w.wordId);
                    return (
                      <div
                        key={w.wordId}
                        onClick={() => {
                          jumpToWordId(w.wordId);
                          onGoStudy();
                        }}
                        className="rounded-[20px] block-elevated hover:brightness-110 hover:-translate-y-0.5 px-4 py-3.5 flex items-center gap-3.5 cursor-pointer transition-all border-0"
                      >
                        <div className="w-8 text-[12px] text-[#9E8EB8] shrink-0 font-num">
                          {String(w.seq).padStart(2, '0')}
                        </div>

                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2.5 flex-wrap">
                            <span className="text-[19px] font-bold text-[#FBF5EE] font-serif-word">
                              {w.lemma}
                            </span>
                            <span className="text-[12px] text-[#7E6B9E]">·</span>
                            <span className={`text-[12px] font-medium ${statusTextClass(mastery)}`}>
                              {masteryLabel(mastery)}
                            </span>
                            {w.gifFile && w.audioFile && (
                              <>
                                <span className="text-[12px] text-[#7E6B9E]">·</span>
                                <span className="text-[11px] text-[#F5B4B8] font-num">
                                  GIF · MP3
                                </span>
                              </>
                            )}
                          </div>
                          <div className="mt-1 text-[13px] font-medium text-[#FFD438] truncate">
                            {splitLabel(w)}
                          </div>
                          <div className="mt-0.5 text-[12px] text-[#CFC3DF] truncate">
                            {w.synthesis}
                          </div>
                        </div>

                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            toggleStar(w.wordId);
                          }}
                          aria-label={starred ? '取消收藏' : '收藏'}
                          className={`p-2 rounded-full hover:bg-white/10 cursor-pointer bg-transparent border-0 shrink-0 transition-colors ${
                            starred ? 'text-[#FFD438]' : 'text-[#8C7AB0] hover:text-[#FFD438]'
                          }`}
                        >
                          <Star
                            className="w-4.5 h-4.5"
                            fill={starred ? 'currentColor' : 'none'}
                          />
                        </button>
                      </div>
                    );
                  })}
                </div>
              </section>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
