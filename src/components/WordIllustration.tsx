import React from 'react';
import {
  Anchor,
  ArrowDownRight,
  ArrowLeftRight,
  Award,
  BookOpen,
  Box,
  Brain,
  Briefcase,
  Building2,
  Calendar,
  Camera,
  CheckCircle2,
  Clock,
  Cloud,
  Coins,
  Compass,
  Dices,
  DoorOpen,
  Dumbbell,
  Eye,
  Factory,
  FileText,
  Flag,
  GitFork,
  Globe,
  GraduationCap,
  Handshake,
  HardHat,
  HeartHandshake,
  HelpCircle,
  History,
  Hourglass,
  Inbox,
  Landmark,
  Laptop,
  Layers,
  Lightbulb,
  Link2,
  Lock,
  Mail,
  MapPin,
  Megaphone,
  MessageSquare,
  Mic,
  Mountain,
  MoveRight,
  Network,
  Palette,
  Plane,
  Repeat,
  RotateCcw,
  Route,
  Scale,
  Search,
  Shield,
  ShieldCheck,
  Sparkles,
  Sprout,
  Stamp,
  Star,
  Stethoscope,
  Sun,
  Tag,
  Target,
  TrendingUp,
  Trophy,
  User,
  UserCheck,
  Users,
  Vote,
  Waves,
} from 'lucide-react';
import { WORD_EXTRAS } from '../data/wordExtras100';

interface WordIllustrationProps {
  wordId: string;
  lemma: string;
  gifFile?: string;
}

const TWILIGHT_SCENE_ACCENTS: Record<string, { bg: string; accent: string }> = {
  '#0284C7': { bg: 'from-[#1F274D] to-[#151836]', accent: '#7E8CE0' },
  '#16A34A': { bg: 'from-[#182E3A] to-[#14172E]', accent: '#34D399' },
  '#15803D': { bg: 'from-[#182E3A] to-[#14172E]', accent: '#34D399' },
  '#059669': { bg: 'from-[#182E3A] to-[#14172E]', accent: '#34D399' },
  '#0D9488': { bg: 'from-[#1A2B42] to-[#14142B]', accent: '#34D399' },
  '#0F766E': { bg: 'from-[#1A2B42] to-[#14142B]', accent: '#34D399' },
  '#0891B2': { bg: 'from-[#1C284B] to-[#14142B]', accent: '#7E8CE0' },
  '#0369A1': { bg: 'from-[#1E2448] to-[#14132A]', accent: '#7E8CE0' },
  '#1D4ED8': { bg: 'from-[#22224B] to-[#15132B]', accent: '#7E8CE0' },
  '#1E40AF': { bg: 'from-[#22224B] to-[#15132B]', accent: '#7E8CE0' },
  '#2563EB': { bg: 'from-[#22224B] to-[#15132B]', accent: '#7E8CE0' },
  '#4338CA': { bg: 'from-[#28204D] to-[#15122B]', accent: '#7E8CE0' },
  '#4F46E5': { bg: 'from-[#28204D] to-[#15122B]', accent: '#7E8CE0' },
  '#6D28D9': { bg: 'from-[#2E1E4E] to-[#16122B]', accent: '#F2A7B3' },
  '#7C3AED': { bg: 'from-[#2E1E4E] to-[#16122B]', accent: '#F2A7B3' },
  '#DB2777': { bg: 'from-[#361D46] to-[#18122B]', accent: '#F2A7B3' },
  '#BE185D': { bg: 'from-[#361D46] to-[#18122B]', accent: '#F2A7B3' },
  '#DC2626': { bg: 'from-[#361E38] to-[#191229]', accent: '#FB7185' },
  '#EA580C': { bg: 'from-[#352136] to-[#181329]', accent: '#D96B43' },
  '#C2410C': { bg: 'from-[#352136] to-[#181329]', accent: '#D96B43' },
  '#D97706': { bg: 'from-[#32253C] to-[#18142A]', accent: '#F5B747' },
  '#B45309': { bg: 'from-[#32253C] to-[#18142A]', accent: '#F5B747' },
  '#CA8A04': { bg: 'from-[#30273B] to-[#171429]', accent: '#FAD074' },
  '#334155': { bg: 'from-[#23223F] to-[#141328]', accent: '#9B97B8' },
  '#475569': { bg: 'from-[#23223F] to-[#141328]', accent: '#9B97B8' },
};

function renderSceneArtwork(scene: string, accent: string): React.ReactNode {
  const iconClass = 'w-11 h-11 stroke-[1.75]';
  switch (scene) {
    case 'balance':
      return <Scale className={iconClass} style={{ color: accent }} />;
    case 'sprout':
      return <Sprout className={iconClass} style={{ color: accent }} />;
    case 'capitol':
    case 'landmark':
      return <Landmark className={iconClass} style={{ color: accent }} />;
    case 'spark':
      return <Sparkles className={iconClass} style={{ color: accent }} />;
    case 'repeat':
      return <Repeat className={iconClass} style={{ color: accent }} />;
    case 'contrast':
      return <ArrowLeftRight className={iconClass} style={{ color: accent }} />;
    case 'clock':
    case 'clock_usual':
      return <Clock className={iconClass} style={{ color: accent }} />;
    case 'question':
      return <HelpCircle className={iconClass} style={{ color: accent }} />;
    case 'community':
    case 'users':
      return <Users className={iconClass} style={{ color: accent }} />;
    case 'star':
    case 'star_high':
    case 'gem':
      return <Star className={iconClass} style={{ color: accent }} />;
    case 'chart':
    case 'growth':
      return <TrendingUp className={iconClass} style={{ color: accent }} />;
    case 'document':
      return <FileText className={iconClass} style={{ color: accent }} />;
    case 'calendar':
    case 'calendar_event':
      return <Calendar className={iconClass} style={{ color: accent }} />;
    case 'flag':
      return <Flag className={iconClass} style={{ color: accent }} />;
    case 'away':
      return <Plane className={iconClass} style={{ color: accent }} />;
    case 'sunrise':
      return <Sun className={iconClass} style={{ color: accent }} />;
    case 'cloud':
      return <Cloud className={iconClass} style={{ color: accent }} />;
    case 'check':
      return <CheckCircle2 className={iconClass} style={{ color: accent }} />;
    case 'door':
      return <DoorOpen className={iconClass} style={{ color: accent }} />;
    case 'ripple':
    case 'wave':
      return <Waves className={iconClass} style={{ color: accent }} />;
    case 'mic':
      return <Mic className={iconClass} style={{ color: accent }} />;
    case 'ballot':
      return <Vote className={iconClass} style={{ color: accent }} />;
    case 'hourglass':
      return <Hourglass className={iconClass} style={{ color: accent }} />;
    case 'shield':
      return <Shield className={iconClass} style={{ color: accent }} />;
    case 'shield_badge':
      return <ShieldCheck className={iconClass} style={{ color: accent }} />;
    case 'factory':
      return <Factory className={iconClass} style={{ color: accent }} />;
    case 'compass':
      return <Compass className={iconClass} style={{ color: accent }} />;
    case 'building':
    case 'tower':
      return <Building2 className={iconClass} style={{ color: accent }} />;
    case 'person':
      return <User className={iconClass} style={{ color: accent }} />;
    case 'group':
      return <Users className={iconClass} style={{ color: accent }} />;
    case 'lightbulb':
    case 'bulb_ex':
      return <Lightbulb className={iconClass} style={{ color: accent }} />;
    case 'network':
    case 'sitemap':
      return <Network className={iconClass} style={{ color: accent }} />;
    case 'gear':
    case 'layers':
    case 'grid':
      return <Layers className={iconClass} style={{ color: accent }} />;
    case 'anchor':
      return <Anchor className={iconClass} style={{ color: accent }} />;
    case 'target':
    case 'bullseye':
    case 'focus':
      return <Target className={iconClass} style={{ color: accent }} />;
    case 'brain':
      return <Brain className={iconClass} style={{ color: accent }} />;
    case 'book':
      return <BookOpen className={iconClass} style={{ color: accent }} />;
    case 'truth':
    case 'badge':
      return <Award className={iconClass} style={{ color: accent }} />;
    case 'tag':
      return <Tag className={iconClass} style={{ color: accent }} />;
    case 'teacher':
    case 'campus':
      return <GraduationCap className={iconClass} style={{ color: accent }} />;
    case 'inbox':
      return <Inbox className={iconClass} style={{ color: accent }} />;
    case 'fork':
      return <GitFork className={iconClass} style={{ color: accent }} />;
    case 'heart':
    case 'hands':
      return <HeartHandshake className={iconClass} style={{ color: accent }} />;
    case 'brush':
    case 'palette':
      return <Palette className={iconClass} style={{ color: accent }} />;
    case 'run':
    case 'arrow_move':
      return <MoveRight className={iconClass} style={{ color: accent }} />;
    case 'dice':
      return <Dices className={iconClass} style={{ color: accent }} />;
    case 'return':
      return <RotateCcw className={iconClass} style={{ color: accent }} />;
    case 'magnifier':
      return <Search className={iconClass} style={{ color: accent }} />;
    case 'globe':
      return <Globe className={iconClass} style={{ color: accent }} />;
    case 'history':
      return <History className={iconClass} style={{ color: accent }} />;
    case 'briefcase':
      return <Briefcase className={iconClass} style={{ color: accent }} />;
    case 'road':
      return <Route className={iconClass} style={{ color: accent }} />;
    case 'box':
      return <Box className={iconClass} style={{ color: accent }} />;
    case 'mountain':
      return <Mountain className={iconClass} style={{ color: accent }} />;
    case 'mail':
      return <Mail className={iconClass} style={{ color: accent }} />;
    case 'handshake':
    case 'bridge':
      return <Handshake className={iconClass} style={{ color: accent }} />;
    case 'trophy':
    case 'gamepad':
      return <Trophy className={iconClass} style={{ color: accent }} />;
    case 'link':
      return <Link2 className={iconClass} style={{ color: accent }} />;
    case 'chat':
      return <MessageSquare className={iconClass} style={{ color: accent }} />;
    case 'pillar':
      return <Landmark className={iconClass} style={{ color: accent }} />;
    case 'diff':
      return <ArrowLeftRight className={iconClass} style={{ color: accent }} />;
    case 'wallet':
    case 'coins':
      return <Coins className={iconClass} style={{ color: accent }} />;
    case 'map':
      return <MapPin className={iconClass} style={{ color: accent }} />;
    case 'disc':
      return <Award className={iconClass} style={{ color: accent }} />;
    case 'user_tie':
      return <UserCheck className={iconClass} style={{ color: accent }} />;
    case 'blueprint':
      return <Compass className={iconClass} style={{ color: accent }} />;
    case 'megaphone':
      return <Megaphone className={iconClass} style={{ color: accent }} />;
    case 'dumbbell':
      return <Dumbbell className={iconClass} style={{ color: accent }} />;
    case 'stamp':
      return <Stamp className={iconClass} style={{ color: accent }} />;
    case 'helmet':
      return <HardHat className={iconClass} style={{ color: accent }} />;
    case 'photo':
      return <Camera className={iconClass} style={{ color: accent }} />;
    case 'trend_down':
      return <ArrowDownRight className={iconClass} style={{ color: accent }} />;
    case 'stethoscope':
      return <Stethoscope className={iconClass} style={{ color: accent }} />;
    case 'lock':
      return <Lock className={iconClass} style={{ color: accent }} />;
    case 'laptop':
      return <Laptop className={iconClass} style={{ color: accent }} />;
    case 'eye':
      return <Eye className={iconClass} style={{ color: accent }} />;
    default:
      return <BookOpen className={iconClass} style={{ color: accent }} />;
  }
}

export const WordIllustration: React.FC<WordIllustrationProps> = ({
  wordId,
  lemma,
  gifFile,
}) => {
  if (gifFile) {
    return (
      <div
        className="absolute inset-0 w-full h-full overflow-hidden bg-[#120826] flex items-center justify-center"
        aria-label={lemma}
      >
        <img
          src={gifFile}
          alt={lemma}
          loading="eager"
          className="w-full h-full max-w-full max-h-full object-contain block"
        />
      </div>
    );
  }

  const extra = WORD_EXTRAS[wordId];
  const rawAccent = extra?.palette?.[2] ?? '#0284C7';
  const mapped = TWILIGHT_SCENE_ACCENTS[rawAccent] ?? {
    bg: 'from-[#2A1F4D] to-[#141129]',
    accent: '#F5B747',
  };
  const scene = extra?.scene ?? 'book';

  return (
    <div
      className={`absolute inset-0 w-full h-full flex items-center justify-center overflow-hidden bg-gradient-to-br ${mapped.bg}`}
      aria-label={lemma}
    >
      <svg
        viewBox="0 0 240 150"
        className="absolute inset-0 w-full h-full pointer-events-none"
        preserveAspectRatio="xMidYMid slice"
        aria-hidden="true"
      >
        <circle cx="204" cy="24" r="46" fill={mapped.accent} fillOpacity="0.12" />
        <circle cx="34" cy="112" r="56" fill="#F4F3FA" fillOpacity="0.05" />
        <path
          d="M0 118 Q 65 92 130 112 T 240 102 L 240 150 L 0 150 Z"
          fill="#0D0B1A"
          fillOpacity="0.35"
        />
      </svg>

      <div
        className="relative z-10 -translate-y-2.5 flex items-center justify-center w-14 h-14 rounded-2xl bg-[#160B2E]/65 shadow-[0_10px_24px_rgba(8,4,24,0.45)]"
      >
        {renderSceneArtwork(scene, mapped.accent)}
      </div>
    </div>
  );
};
