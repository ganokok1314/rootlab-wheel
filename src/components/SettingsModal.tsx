import React, { useState } from 'react';
import { RotateCcw, X } from 'lucide-react';
import { PWAInstallButton } from './PWAInstallButton';
import { BookId, useStudy } from '../data/studyContext';

interface SettingsModalProps {
  open: boolean;
  onClose: () => void;
}

const GOAL_OPTIONS = [5, 10, 15, 20, 30];

const BOOK_OPTIONS: { id: BookId; label: string; desc: string }[] = [
  {
    id: 'full150',
    label: '全套资源 150 词',
    desc: '含真人例句 MP3 + 生活场景 GIF + 词素关联库',
  },
  {
    id: 'core100',
    label: '精修核心 100 词',
    desc: '含人工词源审计（按进度表暂无 GIF）',
  },
];

export const SettingsModal: React.FC<SettingsModalProps> = ({ open, onClose }) => {
  const {
    bookId,
    setBookId,
    voiceEnabled,
    autoPlayAnimation,
    dailyGoal,
    version,
    total,
    setVoice,
    setAutoPlay,
    setDailyGoal,
    resetProgress,
  } = useStudy();

  const [confirmReset, setConfirmReset] = useState(false);

  if (!open) return null;

  return (
    <div
      className="absolute inset-0 z-50 flex items-end justify-center bg-[#0D051F]/78 backdrop-blur-md"
      onClick={() => {
        setConfirmReset(false);
        onClose();
      }}
    >
      <div
        className="w-full max-h-[88%] overflow-y-auto rounded-t-[26px] block-stage p-5 pb-6 border-0"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-[17px] font-bold text-[#FBF5EE]">学习设置</h2>
          <button
            type="button"
            onClick={() => {
              setConfirmReset(false);
              onClose();
            }}
            aria-label="关闭"
            className="p-1.5 rounded-full text-[#CFC3DF] hover:text-[#FBF5EE] bg-white/5 hover:bg-white/10 cursor-pointer border-0"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Book Selector */}
        <div className="mb-5">
          <div className="text-[13px] font-semibold text-[#FBF5EE]">词库切换</div>
          <div className="mt-2 grid grid-cols-1 gap-2">
            {BOOK_OPTIONS.map((b) => {
              const selected = bookId === b.id;
              return (
                <button
                  key={b.id}
                  type="button"
                  onClick={() => setBookId(b.id)}
                  className={`p-3.5 rounded-[16px] text-left transition-all cursor-pointer border-0 ${
                    selected
                      ? 'block-cobalt text-[#FBF5EE] ring-2 ring-[#FFD438]/75'
                      : 'block-elevated text-[#CFC3DF] hover:brightness-110'
                  }`}
                >
                  <div
                    className={`text-[13px] font-bold ${
                      selected ? 'text-[#FFD438]' : 'text-[#FBF5EE]'
                    }`}
                  >
                    {b.label}
                  </div>
                  <div className="mt-1 text-[11px] text-[#CFC3DF] leading-snug">
                    {b.desc}
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Daily Goal Selector */}
        <div className="mb-6">
          <div className="text-[14px] font-semibold text-[#FBF5EE]">每日新学目标</div>
          <div className="text-[12px] text-[#CFC3DF] mt-0.5">
            调整每日计划学习单词数，预计用时与剩余天数会同步更新
          </div>
          <div className="mt-3 flex items-center gap-1.5 p-1.5 block-plum rounded-[14px] border-0">
            {GOAL_OPTIONS.map((g) => (
              <button
                key={g}
                type="button"
                onClick={() => setDailyGoal(g)}
                className={`flex-1 py-2 rounded-[10px] text-[13px] font-semibold font-num transition-all cursor-pointer border-0 whitespace-nowrap ${
                  dailyGoal === g
                    ? 'block-cobalt text-[#FFD438]'
                    : 'bg-transparent text-[#CFC3DF] hover:text-[#FBF5EE]'
                }`}
              >
                {g} 词
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-4">
          <SettingToggle
            title="语音朗读"
            subtitle="切词朗读单词发音，选错时自动播报真人例句 MP3"
            checked={voiceEnabled}
            onChange={setVoice}
          />
          <SettingToggle
            title="显示词元中文含义"
            subtitle="在单词下方直接显示词根/词缀分段释义"
            checked={autoPlayAnimation}
            onChange={setAutoPlay}
          />
        </div>

        <div className="mt-5">
          <PWAInstallButton variant="settings" />
        </div>

        <p className="mt-5 text-[12px] text-[#9E8EB8] leading-relaxed">
          词库 v{version} · {total} 词 · 按词根家族分组排列
        </p>

        <div className="mt-4">
          {!confirmReset ? (
            <button
              type="button"
              onClick={() => setConfirmReset(true)}
              className="w-full py-2.5 rounded-[14px] flex items-center justify-center gap-2 text-[14px] font-medium text-[#F5B4B8] bg-[#B64E29]/20 hover:bg-[#B64E29]/35 transition-colors cursor-pointer border-0"
            >
              <RotateCcw className="w-4 h-4" />
              <span>重置学习记录</span>
            </button>
          ) : (
            <div className="rounded-[18px] block-terracotta p-4 border-0">
              <div className="text-[15px] font-semibold text-[#FBF5EE]">
                重置学习记录？
              </div>
              <div className="mt-1 text-[12px] text-[#FDE2D2]">
                将清空掌握度、收藏与学习流水，词库内容不受影响。
              </div>
              <div className="mt-3 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setConfirmReset(false)}
                  className="px-4 py-1.5 rounded-lg text-[13px] text-[#FDE2D2] hover:bg-black/15 cursor-pointer bg-transparent border-0"
                >
                  取消
                </button>
                <button
                  type="button"
                  onClick={() => {
                    resetProgress();
                    setConfirmReset(false);
                  }}
                  className="px-4 py-1.5 rounded-lg text-[13px] font-bold bg-[#FFD438] text-[#1B0D35] hover:brightness-105 cursor-pointer border-0"
                >
                  确认重置
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

interface SettingToggleProps {
  title: string;
  subtitle: string;
  checked: boolean;
  onChange: (value: boolean) => void;
}

const SettingToggle: React.FC<SettingToggleProps> = ({
  title,
  subtitle,
  checked,
  onChange,
}) => (
  <div className="flex items-center justify-between gap-4 rounded-[16px] block-elevated px-4 py-3 border-0">
    <div>
      <div className="text-[15px] text-[#FBF5EE] font-medium">{title}</div>
      <div className="text-[12px] text-[#CFC3DF] mt-0.5">{subtitle}</div>
    </div>
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className={`relative w-12 h-7 rounded-full transition-all shrink-0 cursor-pointer border-0 ${
        checked ? 'bg-[#FFD438]' : 'bg-[#150A2B]'
      }`}
    >
      <span
        className={`absolute top-1 left-1 w-5 h-5 rounded-full transition-transform ${
          checked
            ? 'translate-x-5 bg-[#1B0D35]'
            : 'translate-x-0 bg-[#CFC3DF]'
        }`}
      />
    </button>
  </div>
);
