import React from 'react';
import { ChevronRight, X } from 'lucide-react';
import {
  MorphemeInfo,
  roleColor,
  roleLabel,
  splitLabel,
  WordEntry,
  WordPart,
} from '../types/lexicon';

interface PartSheetProps {
  part: WordPart | null;
  info: MorphemeInfo | null;
  related: WordEntry[];
  onClose: () => void;
  onSelectWord: (wordId: string) => void;
}

export const PartSheet: React.FC<PartSheetProps> = ({
  part,
  info,
  related,
  onClose,
  onSelectWord,
}) => {
  if (!part) return null;

  const color = roleColor(part.role);
  const display = info?.display ?? part.canonical ?? part.surface;
  const gloss = info?.gloss ?? part.gloss;
  const externalOnly = (info?.externalExamples ?? []).filter(
    (w) => !related.some((rw) => rw.lemma === w)
  );

  return (
    <div
      className="absolute inset-0 z-50 flex items-end justify-center bg-[#0D051F]/78 backdrop-blur-md"
      onClick={onClose}
    >
      <div
        className="w-full max-h-[86%] overflow-y-auto rounded-t-[26px] block-stage p-5 pb-6 border-0"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-3">
          <div className="text-[11px] font-semibold tracking-[1.4px] text-[#CFC3DF]">
            词元详情 · 词素关联库
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="关闭"
            className="p-1.5 rounded-full text-[#CFC3DF] hover:text-[#FBF5EE] bg-white/5 hover:bg-white/10 cursor-pointer border-0"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div
          style={{ color }}
          className="font-serif-word text-[32px] font-bold tracking-tight"
        >
          {display}
        </div>
        <div className="mt-1.5 text-[15px] text-[#FBF5EE]">
          {roleLabel(part.role)} · {gloss}
        </div>
        {info?.variants && info.variants !== display && (
          <div className="mt-1 text-[12px] text-[#CFC3DF]">
            拼写变体：{info.variants}
          </div>
        )}
        <div className="mt-1.5 text-[12px] text-[#9E8EB8]">
          {part.role === 'whole'
            ? '这个词按词根表不可再拆，按整词记忆更准确。'
            : `当前词表中有 ${related.length} 个词使用该词元${
                info?.wordCount ? `（全库共 ${info.wordCount} 个衍生词）` : ''
              }。`}
        </div>

        <div className="mt-5 text-[12px] tracking-[1.4px] text-[#CFC3DF]">
          当前词表同词元词
        </div>

        <div className="mt-2.5 space-y-2">
          {related.length === 0 ? (
            <div className="py-4 text-[12px] text-[#9E8EB8]">暂无其它收录词</div>
          ) : (
            related.map((w) => (
              <button
                key={w.wordId}
                type="button"
                onClick={() => {
                  onSelectWord(w.wordId);
                  onClose();
                }}
                className="w-full py-3 px-3.5 rounded-[14px] block-elevated hover:brightness-115 flex items-center justify-between text-left transition-all cursor-pointer border-0"
              >
                <div className="min-w-0 pr-3">
                  <div className="text-[15px] font-semibold text-[#FBF5EE] font-serif-word">
                    {w.lemma}
                  </div>
                  <div className="text-[12px] text-[#CFC3DF] truncate mt-0.5">
                    {splitLabel(w)} → {w.synthesis}
                  </div>
                </div>
                <ChevronRight className="w-4 h-4 text-[#FFD438] shrink-0" />
              </button>
            ))
          )}
        </div>

        {externalOnly.length > 0 && (
          <div className="mt-6">
            <div className="text-[12px] tracking-[1.2px] text-[#CFC3DF]">
              词素关联库扩展例词（morpheme-relations.sqlite）
            </div>
            <div className="mt-2.5 flex flex-wrap gap-2">
              {externalOnly.map((w) => (
                <span
                  key={w}
                  className="px-3 py-1 rounded-xl block-cobalt text-[12px] text-[#FBF5EE] font-serif-word"
                >
                  {w}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
