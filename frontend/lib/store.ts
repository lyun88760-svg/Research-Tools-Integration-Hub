import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { User, Tool, Comment, ThinkingStep } from '@/types';

// Auth Store
interface AuthState {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  setAuth: (user: User, token: string) => void;
  logout: () => void;
  isAdmin: () => boolean;
  isModerator: () => boolean;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      isLoading: false,
      setAuth: (user, token) => {
        localStorage.setItem('token', token);
        set({ user, token });
      },
      logout: () => {
        localStorage.removeItem('token');
        set({ user: null, token: null });
      },
      isAdmin: () => get().user?.role === 'admin',
      isModerator: () => get().user?.role === 'admin' || get().user?.role === 'moderator',
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({ user: state.user, token: state.token }),
    }
  )
);

// Favorites Store
interface FavoritesState {
  ids: number[];
  add: (id: number) => void;
  remove: (id: number) => void;
  has: (id: number) => boolean;
  toggle: (id: number) => void;
}

export const useFavoritesStore = create<FavoritesState>()(
  persist(
    (set, get) => ({
      ids: [],
      add: (id) => set((state) => ({ ids: [...state.ids, id] })),
      remove: (id) => set((state) => ({ ids: state.ids.filter((i) => i !== id) })),
      has: (id) => get().ids.includes(id),
      toggle: (id) => {
        if (get().ids.includes(id)) {
          get().remove(id);
        } else {
          get().add(id);
        }
      },
    }),
    {
      name: 'favorites-storage',
    }
  )
);

// Chat Store
interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: Tool[];
  timestamp: number;
  isStreaming?: boolean;
  thinking?: ThinkingStep[];
}

interface ChatState {
  messages: Message[];
  isLoading: boolean;
  thinkingSteps: ThinkingStep[];
  addMessage: (message: Omit<Message, 'id' | 'timestamp'>) => string;
  updateMessage: (id: string, updater: (prev: Message) => Message) => void;
  clear: () => void;
  setLoading: (loading: boolean) => void;
  addThinkingStep: (step: ThinkingStep) => void;
  clearThinkingSteps: () => void;
}

export const useChatStore = create<ChatState>()(
  persist(
    (set, get) => ({
      messages: [],
      isLoading: false,
      thinkingSteps: [],
      addMessage: (message) => {
        const id = `msg-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
        set((state) => ({
          messages: [
            ...state.messages,
            {
              ...message,
              id,
              timestamp: Date.now(),
            },
          ],
        }));
        return id;
      },
      updateMessage: (id, updater) =>
        set((state) => ({
          messages: state.messages.map((msg) =>
            msg.id === id ? updater(msg) : msg
          ),
        })),
      clear: () => set({ messages: [], thinkingSteps: [] }),
      setLoading: (isLoading) => set({ isLoading }),
      addThinkingStep: (step) =>
        set((state) => ({
          thinkingSteps: [...state.thinkingSteps, step],
        })),
      clearThinkingSteps: () => set({ thinkingSteps: [] }),
    }),
    {
      name: 'chat-storage',
      partialize: (state) => ({ messages: state.messages.slice(-50) }), // Keep last 50 messages
    }
  )
);

// UI Store
interface UIState {
  locale: 'en' | 'zh';
  theme: 'light' | 'dark' | 'system';
  translations: Record<string, Record<string, string>>;
  setLocale: (locale: 'en' | 'zh') => void;
  setTheme: (theme: 'light' | 'dark' | 'system') => void;
  setTranslations: (translations: Record<string, Record<string, string>>) => void;
  t: (key: string, section?: string) => string;
}

export const useUIStore = create<UIState>()(
  persist(
    (set, get) => ({
      locale: 'zh',
      theme: 'light',
      translations: {},
      setLocale: (locale) => set({ locale }),
      setTheme: (theme) => set({ theme }),
      setTranslations: (translations) => set({ translations }),
      t: (key, section = 'common') => {
        const { translations, locale } = get();
        return translations[section]?.[key] || translations['common']?.[key] || key;
      },
    }),
    {
      name: 'ui-storage',
      partialize: (state) => ({ locale: state.locale, theme: state.theme }),
    }
  )
);
