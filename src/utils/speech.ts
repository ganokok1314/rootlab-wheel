class WebSpeechService {
  private supported: boolean;
  private activeAudio: HTMLAudioElement | null = null;

  constructor() {
    this.supported =
      typeof window !== 'undefined' && 'speechSynthesis' in window;
  }

  playAudioFile(url?: string, fallbackText?: string): void {
    this.stop();
    if (url && typeof Audio !== 'undefined') {
      try {
        const audio = new Audio(url);
        this.activeAudio = audio;
        const playPromise = audio.play();
        if (playPromise && typeof playPromise.catch === 'function') {
          playPromise.catch(() => {
            if (fallbackText) {
              this.speak(fallbackText, 'en-US');
            }
          });
        }
        return;
      } catch {
        // Fallback below if browser fails to initialize Audio
      }
    }
    if (fallbackText) {
      this.speak(fallbackText, 'en-US');
    }
  }

  speak(text: string, lang: 'en-US' | 'zh-CN' = 'en-US'): void {
    if (!this.supported || !text.trim()) {
      return;
    }
    const cleanText = text.replace(/<\/?c>/g, '');
    try {
      this.stopAudioOnly();
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(cleanText);
      utterance.lang = lang;
      utterance.rate = lang === 'en-US' ? 0.92 : 0.95;
      utterance.pitch = 1.0;

      const voices = window.speechSynthesis.getVoices();
      const prefix = lang.slice(0, 2).toLowerCase();
      const matched = voices.find((v) =>
        v.lang.toLowerCase().startsWith(prefix)
      );
      if (matched) {
        utterance.voice = matched;
      }
      window.speechSynthesis.speak(utterance);
    } catch {
      // Ignore browser autoplay restrictions or speech API errors silently
    }
  }

  private stopAudioOnly(): void {
    if (this.activeAudio) {
      try {
        this.activeAudio.pause();
        this.activeAudio.currentTime = 0;
      } catch {
        // Ignore
      }
      this.activeAudio = null;
    }
  }

  stop(): void {
    this.stopAudioOnly();
    if (!this.supported) {
      return;
    }
    try {
      window.speechSynthesis.cancel();
    } catch {
      // Ignore
    }
  }
}

export const speechService = new WebSpeechService();
