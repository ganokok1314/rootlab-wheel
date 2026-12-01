import React from 'react';
import { Award, Flame, Repeat } from 'lucide-react';
import { useStudy } from '../data/studyContext';

interface StatsScreenProps {
  onOpenReview: () => void;
}

function calcStreak(days: number[]): number {
  let streak = 0;
  for (let i = days.length - 1; i >= 0; i--) {
    if (days[i] > 0) streak++;
    else break;
  }
  return streak;
}

export const StatsScreen: React.FC<StatsScreenProps> = ({ onOpenReview }) => {
  const { stats, version, total, rootSections } = useStudy();
  const ratio = stats.total === 0 ? 0 : Math.min(1, stats.learned / stats.total);
  const reviewCount = stats.unknown + stats.fuzzy;
  const streak = calcStreak(stats.recentDays);
  const multiWordGroups = rootSections.filter((s) => s.words.length > 1).length;

  const ringSize = 168;
  const stroke = 11;
  const r = (ringSize - stroke) / 2;
  const circumference = 2 * Math.PI * r;
  const dashOffset = circumference * (1 - ratio);

  const maxDayVal = Math.max(1, ...stats.recentDays);
  const now = new Date();
  const dayLabels = Array.from({ length: 7 }, (_, i) => {
    const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - (6 - i));
    return `${d.getMonth() + 1}/${d.getDate()}`;
  });

  return (
    <div className="flex-1 overflow-y-auto px-3.5 py-4">
      <div className="max-w-full mx-auto space-y-4 pb-6">
        {/* Header */}
        <div className="flex items-center justify-between gap-2">
          <h1 className="text-[20px] font-bold text-[#FBF5EE]">
            <span className="font-serif-word text-[#FFD438]">学习进度</span>
          </h1>
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-xl block-magenta text-[12px] font-semibold text-[#FDE2D2] font-num">
            <Flame className="w-3.5 h-3.5 text-[#FFD438]" />
            <span>连续学习 {streak} 天</span>
          </div>
        </div>

        {/* Overview Card — Borderless Stage + Color-Block Stat Tiles */}
        <div className="rounded-[22px] block-stage p-5 flex flex-col items-center gap-5 border-0">
          <div className="relative w-[168px] h-[168px] flex items-center justify-center shrink-0">
            <svg
              width={ringSize}
              height={ringSize}
              viewBox={`0 0 ${ringSize} ${ringSize}`}
              className="-rotate-90"
            >
              <defs>
                <linearGradient id="solarPeachSweep" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stopColor="#F5B4B8" />
                  <stop offset="50%" stopColor="#FFD438" />
                  <stop offset="100%" stopColor="#E07533" />
                </linearGradient>
              </defs>
              <circle
                cx={ringSize / 2}
                cy={ringSize / 2}
                r={r}
                fill="none"
                stroke="#180B33"
                strokeWidth={stroke}
              />
              {ratio > 0 && (
                <circle
                  cx={ringSize / 2}
                  cy={ringSize / 2}
                  r={r}
                  fill="none"
                  stroke="url(#solarPeachSweep)"
                  strokeWidth={stroke}
                  strokeLinecap="round"
                  strokeDasharray={circumference}
                  strokeDashoffset={dashOffset}
                  className="transition-all duration-500"
                />
              )}
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <div className="text-[38px] font-extrabold font-num text-[#FFD438] leading-none">
                {stats.learned}
              </div>
              <div className="mt-1.5 text-[12px] text-[#CFC3DF] font-num">
                / {stats.total} 词已学
              </div>
            </div>
          </div>

          <div className="flex-1 w-full grid grid-cols-2 gap-3.5">
            <StatCard label="认识" value={stats.known} color="#34D399" blockClass="block-cobalt" />
            <StatCard label="模糊" value={stats.fuzzy} color="#FFD438" blockClass="block-plum" />
            <StatCard label="不认识" value={stats.unknown} color="#FDE2D2" blockClass="block-terracotta" />
            <StatCard label="收藏" value={stats.starred} color="#F5B4B8" blockClass="block-magenta" />
          </div>
        </div>

        {/* Organic Peach-Blush & Plum Milestone Card */}
        <div
          className="relative overflow-hidden rounded-[26px] p-6 flex items-center justify-between gap-4 flex-wrap border-0 shadow-[0_18px_46px_rgba(8,4,24,0.45)]"
          style={{
            background: 'linear-gradient(135deg, #5F185E 0%, #271352 58%, #16337E 100%)',
          }}
        >
          {/* Decorative organic peach curve inspired by reference art */}
          <div
            className="pointer-events-none absolute -right-8 -top-10 w-36 h-36 rounded-full opacity-90 flex items-end justify-start p-7"
            style={{
              background: 'linear-gradient(180deg, #F4A5AE 0%, #FDE2D2 100%)',
            }}
          >
            <div className="flex gap-3">
              <span className="w-1.5 h-1.5 rounded-full bg-[#2C124B]" />
              <span className="w-1.5 h-1.5 rounded-full bg-[#2C124B]" />
            </div>
          </div>

          <div className="relative z-10 flex items-center gap-4">
            <div className="w-12 h-12 rounded-2xl bg-[#FFD438]/15 flex items-center justify-center shrink-0">
              <Award className="w-6 h-6 text-[#FFD438]" />
            </div>
            <div>
              <div className="text-[15px] font-bold text-[#FBF5EE]">
                同根联想记忆路径已启用
              </div>
              <div className="text-[12px] text-[#E6DCF2] mt-0.5 font-num">
                共整理 {rootSections.length} 组词根（含 {multiWordGroups} 组多词共享词根族）
              </div>
            </div>
          </div>
          <div className="relative z-10 text-[24px] font-extrabold font-num text-[#FFD438] pr-16 sm:pr-24">
            {total === 0 ? 0 : Math.round((stats.known / total) * 100)}% 掌握率
          </div>
        </div>

        {/* 7-Day Bar Chart — Borderless Stage */}
        <div className="rounded-[26px] block-stage p-6 border-0">
          <div className="flex items-center justify-between">
            <div className="text-[15px] font-bold text-[#FBF5EE]">
              最近 7 天 · 标记次数
            </div>
            <div className="text-[12px] text-[#CFC3DF] font-num">
              累计标记 {stats.reviews} 次
            </div>
          </div>
          <div className="mt-5 h-[126px] grid grid-cols-7 gap-2.5 items-end">
            {stats.recentDays.map((v, i) => {
              const heightPx = v === 0 ? 6 : 18 + 74 * (v / maxDayVal);
              return (
                <div key={i} className="flex flex-col items-center justify-end h-full">
                  <div className="text-[11px] text-[#FDE2D2] font-num h-4 leading-4">
                    {v === 0 ? '' : v}
                  </div>
                  <div
                    className="mt-1.5 w-full max-w-[30px] rounded-lg transition-all duration-300"
                    style={{
                      height: `${heightPx}px`,
                      background:
                        v === 0
                          ? '#26134B'
                          : 'linear-gradient(180deg, #FFD438 0%, #DF7733 55%, #F5B4B8 100%)',
                    }}
                  />
                  <div className="mt-2 text-[11px] text-[#9E8EB8] font-num">
                    {dayLabels[i]}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Review CTA */}
        <button
          type="button"
          disabled={reviewCount === 0}
          onClick={onOpenReview}
          className={`w-full h-13 rounded-[18px] flex items-center justify-center gap-2 text-[15px] font-extrabold transition-all border-0 ${
            reviewCount === 0
              ? 'block-elevated text-[#9E8EB8] cursor-not-allowed'
              : 'btn-solar-gold cursor-pointer'
          }`}
        >
          <span>{reviewCount === 0 ? '暂无待复习词' : `查看待复习词表 · ${reviewCount} 词`}</span>
          {reviewCount > 0 && <Repeat className="w-4 h-4" />}
        </button>

        {/* About Lexicon Card */}
        <div className="rounded-[24px] block-elevated p-5 border-0">
          <div className="text-[15px] font-semibold text-[#FBF5EE]">关于词库</div>
          <p className="mt-2 text-[13px] leading-[1.7] text-[#CFC3DF]">
            v{version} · {total} 词 · 词素拆分、生活例句、人声 MP3 与生活场景 GIF 均直接来自词库资源，按同根家族连续编排，学习进度保存在本地浏览器存储中。
          </p>
        </div>
      </div>
    </div>
  );
};

interface StatCardProps {
  label: string;
  value: number;
  color: string;
  blockClass: string;
}

const StatCard: React.FC<StatCardProps> = ({ label, value, color, blockClass }) => (
  <div className={`rounded-[18px] ${blockClass} px-4 py-3.5 flex items-center justify-between border-0`}>
    <span className="text-[13px] text-[#FBF5EE]/85">{label}</span>
    <span className="text-[26px] font-extrabold font-num leading-none" style={{ color }}>
      {value}
    </span>
  </div>
);
