import React, { useState } from 'react';
import { Download, Share, Smartphone, WifiOff, X } from 'lucide-react';
import { useOnlineStatus, usePWAInstall } from '../hooks/usePWAInstall';

interface PWAInstallPanelProps {
  variant?: 'banner' | 'settings';
}

export const PWAInstallButton: React.FC<PWAInstallPanelProps> = ({
  variant = 'banner',
}) => {
  const { isInstallable, isInstalled, isIOS, install } = usePWAInstall();
  const [dismissed, setDismissed] = useState(false);
  const [showGuide, setShowGuide] = useState(false);

  if (isInstalled) {
    if (variant === 'settings') {
      return (
        <div className="rounded-[16px] block-elevated px-4 py-3 text-[12px] text-[#A7F3D0]">
          已以独立 App 模式安装到当前设备桌面。
        </div>
      );
    }
    return null;
  }

  // In compact banner mode, only surface when one-tap install is ready or on iOS Safari
  if (variant === 'banner') {
    if (dismissed || (!isInstallable && !isIOS)) {
      return null;
    }

    return (
      <>
        <div className="shrink-0 mx-2.5 mt-1.5 px-3 py-2 rounded-[14px] block-cobalt flex items-center justify-between gap-2 shadow-[0_8px_20px_rgba(7,13,46,0.45)]">
          <div className="flex items-center gap-2 min-w-0">
            <Smartphone className="w-4 h-4 text-[#FFD438] shrink-0" />
            <span className="text-[11.5px] font-semibold text-[#FBF5EE] truncate">
              免打包直接安装到手机桌面
            </span>
          </div>
          <div className="flex items-center gap-1.5 shrink-0">
            <button
              type="button"
              onClick={() => {
                if (isInstallable) {
                  void install();
                } else {
                  setShowGuide(true);
                }
              }}
              className="px-2.5 py-1 rounded-[9px] btn-solar-gold text-[11px] font-extrabold cursor-pointer border-0 whitespace-nowrap"
            >
              {isInstallable ? '立即安装' : '安装方法'}
            </button>
            <button
              type="button"
              onClick={() => setDismissed(true)}
              aria-label="关闭安装提示"
              className="p-1 rounded-md text-[#CFC3DF] hover:text-[#FBF5EE] bg-transparent border-0 cursor-pointer"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
        {showGuide && <InstallGuideModal isIOS={isIOS} onClose={() => setShowGuide(false)} />}
      </>
    );
  }

  // Settings modal card: always available so Android/iOS/Desktop users can trigger or read install steps
  return (
    <>
      <div className="rounded-[18px] block-cobalt p-4 space-y-2.5">
        <div className="flex items-start justify-between gap-2">
          <div>
            <div className="text-[14px] font-bold text-[#FBF5EE] flex items-center gap-1.5">
              <Smartphone className="w-4 h-4 text-[#FFD438]" />
              <span>安装为手机 App（免打包 PWA）</span>
            </div>
            <div className="mt-1 text-[11.5px] text-[#C8DAFF] leading-relaxed">
              无需编译 APK，直接添加至手机主屏幕，全屏启动并支持离线缓存学习。
            </div>
          </div>
        </div>

        <button
          type="button"
          onClick={() => {
            if (isInstallable) {
              void install();
            } else {
              setShowGuide(true);
            }
          }}
          className="w-full py-2.5 rounded-[12px] btn-solar-gold text-[13px] font-extrabold flex items-center justify-center gap-1.5 cursor-pointer border-0"
        >
          <Download className="w-4 h-4" />
          <span>{isInstallable ? '一键安装到手机桌面' : '查看手机安装步骤'}</span>
        </button>
      </div>

      {showGuide && <InstallGuideModal isIOS={isIOS} onClose={() => setShowGuide(false)} />}
    </>
  );
};

const InstallGuideModal: React.FC<{ isIOS: boolean; onClose: () => void }> = ({
  isIOS,
  onClose,
}) => (
  <div
    className="absolute inset-0 z-50 flex items-center justify-center bg-[#0D051F]/80 backdrop-blur-md p-4"
    onClick={onClose}
  >
    <div
      className="w-full max-w-[340px] rounded-[24px] block-stage p-5 space-y-3.5 text-[#FBF5EE]"
      onClick={(e) => e.stopPropagation()}
    >
      <div className="flex items-center justify-between">
        <h3 className="text-[16px] font-extrabold text-[#FFD438]">
          {isIOS ? 'iPhone / iPad 安装步骤' : '手机免打包安装步骤'}
        </h3>
        <button
          type="button"
          onClick={onClose}
          aria-label="关闭"
          className="p-1.5 rounded-full text-[#CFC3DF] hover:text-[#FBF5EE] bg-white/5 hover:bg-white/10 cursor-pointer border-0"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {isIOS ? (
        <ol className="space-y-2 text-[12.5px] text-[#E6DCF2] leading-relaxed pl-4 list-decimal">
          <li>
            使用 Safari 打开本页面，点击底部或顶部的{' '}
            <span className="inline-flex items-center gap-0.5 font-bold text-[#FFD438]">
              <Share className="w-3.5 h-3.5" /> 分享
            </span>{' '}
            按钮。
          </li>
          <li>
            向下滑动菜单，点击 <strong className="text-[#FBF5EE]">「添加到主屏幕」</strong>。
          </li>
          <li>点击右上角「添加」，桌面即生成独立「词根」App 图标。</li>
        </ol>
      ) : (
        <ol className="space-y-2 text-[12.5px] text-[#E6DCF2] leading-relaxed pl-4 list-decimal">
          <li>用手机 Chrome / Edge 浏览器打开本应用链接（新标签页独立打开）。</li>
          <li>
            点击浏览器右上角菜单 <strong className="text-[#FFD438]">⋮</strong>，选择{' '}
            <strong className="text-[#FBF5EE]">「安装应用」</strong> 或{' '}
            <strong className="text-[#FBF5EE]">「添加到主屏幕」</strong>。
          </li>
          <li>确认后即可像原生 App 一样全屏运行并离线缓存词库。</li>
        </ol>
      )}

      <button
        type="button"
        onClick={onClose}
        className="w-full py-2.5 rounded-[12px] btn-solar-gold text-[13px] font-extrabold cursor-pointer border-0"
      >
        我知道了
      </button>
    </div>
  </div>
);

export const OfflineIndicator: React.FC = () => {
  const isOnline = useOnlineStatus();
  if (isOnline) return null;

  return (
    <div className="shrink-0 mx-2.5 mt-1.5 px-3 py-1.5 rounded-[12px] block-terracotta flex items-center justify-center gap-1.5 text-[11px] font-semibold text-[#FDE2D2]">
      <WifiOff className="w-3.5 h-3.5 text-[#FFD438] shrink-0" />
      <span>离线模式 · 正在使用本地缓存词库</span>
    </div>
  );
};
