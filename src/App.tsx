import React, { useState } from 'react';
import { BarChart2, BookOpen, List, Swords } from 'lucide-react';
import { OfflineIndicator, PWAInstallButton } from './components/PWAInstallButton';
import { SettingsModal } from './components/SettingsModal';
import { StudyProvider, useStudy } from './data/studyContext';
import { LibraryScreen } from './screens/LibraryScreen';
import { QuestScreen } from './screens/QuestScreen';
import { StatsScreen } from './screens/StatsScreen';
import { StudyMode, StudyScreen } from './screens/StudyScreen';
import { LibraryFilter } from './types/lexicon';

type TabKey = 'study' | 'quest' | 'library' | 'stats';

const AmbientOrganicBackdrop: React.FC = () => (
  <div
    className="pointer-events-none fixed inset-0 overflow-hidden select-none"
    aria-hidden="true"
  >
    <div
      className="absolute inset-0"
      style={{
        background:
          'radial-gradient(circle at 50% 42%, #36155E 0%, #230F45 48%, #130829 100%)',
      }}
    />
    <div
      className="absolute -top-28 -left-24 w-[460px] h-[340px] rounded-[48%_52%_62%_38%/42%_58%_42%_58%] opacity-85"
      style={{
        background: 'linear-gradient(145deg, #0D1B69 0%, #1B3F96 65%, #111F5E 100%)',
        filter: 'blur(2px)',
      }}
    />
    <div
      className="absolute top-[20%] -left-24 w-[320px] h-[420px] rounded-[60%_40%_55%_45%/45%_60%_40%_55%] opacity-45"
      style={{
        background: 'linear-gradient(135deg, #C7542A 0%, #7B1E5C 70%, transparent 100%)',
        filter: 'blur(26px)',
      }}
    />
    <div
      className="absolute -top-16 -right-24 w-[400px] h-[380px] rounded-[42%_58%_38%_62%/55%_40%_60%_45%] opacity-65"
      style={{
        background: 'linear-gradient(190deg, #CE5B2B 0%, #8A264E 65%, #47144D 100%)',
        filter: 'blur(4px)',
      }}
    />
    <div
      className="hidden sm:block absolute -top-20 right-[18%] w-[210px] h-[160px] rounded-[45%_55%_52%_48%/35%_42%_58%_65%] opacity-55"
      style={{
        background: 'linear-gradient(180deg, #F3A2AB 0%, #FDE2D2 100%)',
        filter: 'blur(6px)',
      }}
    />
    <div
      className="absolute -bottom-32 -left-20 w-[440px] h-[320px] rounded-[58%_42%_35%_65%/48%_52%_48%_52%] opacity-80"
      style={{
        background: 'linear-gradient(35deg, #0E1F6E 0%, #1E47A3 75%, #101E5E 100%)',
        filter: 'blur(3px)',
      }}
    />
    <div
      className="absolute -bottom-28 -right-16 w-[430px] h-[360px] rounded-[44%_56%_60%_40%/58%_38%_62%_42%] opacity-85"
      style={{
        background: 'linear-gradient(320deg, #0E1B5E 0%, #1D3E91 58%, #34155A 100%)',
        filter: 'blur(3px)',
      }}
    />
    <div
      className="hidden sm:block absolute -bottom-24 left-[28%] w-[240px] h-[150px] rounded-[52%_48%_45%_55%/60%_62%_38%_40%] opacity-40"
      style={{
        background: 'linear-gradient(0deg, #F3A3AC 0%, #FDE2D2 100%)',
        filter: 'blur(14px)',
      }}
    />
  </div>
);

const RootWordmarkIcon: React.FC = () => (
  <span
    className="relative inline-flex items-center justify-center w-10 h-7 rounded-[10px] overflow-hidden shadow-[0_6px_14px_rgba(8,4,24,0.45)] shrink-0"
    style={{
      background: 'linear-gradient(145deg, #3B1761 0%, #1E47A3 58%, #B64E29 100%)',
    }}
  >
    <span
      className="pointer-events-none absolute -top-2 -left-2 w-5 h-4 rounded-full opacity-75"
      style={{ background: '#0E1B5E' }}
    />
    <span
      className="pointer-events-none absolute -bottom-2 right-0 w-5 h-3.5 rounded-full opacity-65"
      style={{ background: '#F5B4B8' }}
    />
    <span className="relative z-10 text-[13px] font-extrabold tracking-wider text-[#FFD438] leading-none">
      词根
    </span>
  </span>
);

const HomeShell: React.FC = () => {
  const [tab, setTab] = useState<TabKey>('study');
  const [studyMode, setStudyMode] = useState<StudyMode>('quiz');
  const [settingsOpen, setSettingsOpen] = useState(false);
  const { setLibraryFilter, setLibraryQuery } = useStudy();

  const goLibrary = (filter: LibraryFilter = 'all') => {
    setLibraryFilter(filter);
    setLibraryQuery('');
    setTab('library');
  };

  return (
    <div className="relative min-h-dvh h-dvh w-full flex items-center justify-center bg-[#150A2B] text-[#FBF5EE] overflow-hidden sm:p-3">
      <AmbientOrganicBackdrop />

      {/* Mobile Phone Screen Simulation Chassis (full-bleed on real phones, centered 398px phone viewport on desktop) */}
      <div
        className="relative z-10 flex flex-col w-full h-full sm:w-[398px] sm:h-[min(836px,calc(100dvh-24px))] sm:rounded-[44px] sm:p-[10px] sm:bg-[#0D051F] sm:shadow-[0_32px_90px_rgba(5,2,16,0.78),inset_0_1px_0_rgba(253,226,210,0.18)]"
      >
        {/* Minimal Phone Earpiece Notch on Desktop Simulator */}
        <div className="hidden sm:flex items-center justify-center pt-1 pb-2 shrink-0">
          <span className="w-20 h-1.5 rounded-full bg-[#26144A]" />
        </div>

        {/* Phone Inner Screen */}
        <div className="relative flex-1 min-h-0 w-full flex flex-col bg-[#150A2B] sm:rounded-[34px] overflow-hidden shadow-[inset_0_1px_0_rgba(253,226,210,0.1)]">
          {/* Compact Top Navigation Bar */}
          <header className="relative z-20 shrink-0 h-12 px-2.5 bg-[#180C32]/85 backdrop-blur-xl shadow-[0_8px_24px_rgba(8,4,24,0.32)] flex items-center justify-between gap-1.5">
            <button
              type="button"
              onClick={() => {
                setTab('study');
                setStudyMode('quiz');
              }}
              aria-label="词根"
              className="whitespace-nowrap shrink-0 bg-transparent border-0 p-0 cursor-pointer flex items-center transition-transform hover:scale-[1.03]"
            >
              <RootWordmarkIcon />
            </button>

            <nav className="flex items-center gap-2.5">
              <TopNavLink
                active={tab === 'study'}
                onClick={() => {
                  setTab('study');
                  setStudyMode('quiz');
                }}
                icon={<BookOpen className="w-3.5 h-3.5" />}
                label="背单词"
              />
              <TopNavLink
                active={tab === 'quest'}
                onClick={() => setTab('quest')}
                icon={<Swords className="w-3.5 h-3.5" />}
                label="闯关"
              />
              <TopNavLink
                active={tab === 'library'}
                onClick={() => goLibrary('all')}
                icon={<List className="w-3.5 h-3.5" />}
                label="词表"
              />
              <TopNavLink
                active={tab === 'stats'}
                onClick={() => setTab('stats')}
                icon={<BarChart2 className="w-3.5 h-3.5" />}
                label="进度"
              />
            </nav>

            <button
              type="button"
              onClick={() => setSettingsOpen(true)}
              className="px-2 py-1 text-[11.5px] font-semibold text-[#FBF5EE] block-cobalt rounded-lg transition-transform hover:-translate-y-0.5 whitespace-nowrap shrink-0 cursor-pointer border-0"
            >
              设置
            </button>
          </header>

          {/* Offline / In-App Install Banner */}
          <OfflineIndicator />
          <PWAInstallButton variant="banner" />

          {/* Main Content */}
          <main className="relative z-10 flex-1 flex flex-col min-h-0 overflow-hidden">
            {tab === 'study' && (
              <StudyScreen
                mode={studyMode}
                onChangeMode={setStudyMode}
                onOpenLibrary={() => goLibrary('all')}
                onOpenSettings={() => setSettingsOpen(true)}
              />
            )}
            {tab === 'quest' && <QuestScreen />}
            {tab === 'library' && (
              <LibraryScreen
                onGoStudy={() => {
                  setStudyMode('quiz');
                  setTab('study');
                }}
                onOpenSettings={() => setSettingsOpen(true)}
              />
            )}
            {tab === 'stats' && (
              <StatsScreen onOpenReview={() => goLibrary('review')} />
            )}
          </main>

          {/* Subtle Phone Home Indicator */}
          <div className="hidden sm:flex items-center justify-center py-1.5 shrink-0 bg-[#140928]/90">
            <span className="w-24 h-1 rounded-full bg-white/20" />
          </div>

          <SettingsModal
            open={settingsOpen}
            onClose={() => setSettingsOpen(false)}
          />
        </div>
      </div>
    </div>
  );
};

interface TopNavLinkProps {
  active: boolean;
  onClick: () => void;
  icon: React.ReactNode;
  label: string;
}

const TopNavLink: React.FC<TopNavLinkProps> = ({
  active,
  onClick,
  icon,
  label,
}) => (
  <button
    type="button"
    onClick={onClick}
    className={`relative inline-flex items-center gap-1 py-1.5 text-[12.5px] font-semibold whitespace-nowrap shrink-0 transition-colors cursor-pointer bg-transparent border-0 ${
      active
        ? 'text-[#FFD438]'
        : 'text-[#CFC3DF] hover:text-[#FBF5EE]'
    }`}
  >
    {icon}
    <span>{label}</span>
    {active && (
      <span
        className="absolute bottom-0 inset-x-0 h-[2px] rounded-full"
        style={{
          background: 'linear-gradient(90deg, #F5B4B8 0%, #FFD438 100%)',
        }}
      />
    )}
  </button>
);

export function App() {
  return (
    <StudyProvider>
      <HomeShell />
    </StudyProvider>
  );
}

export default App;
