import {
  PropsWithChildren,
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react';
import axios from 'axios';
import { apiClient, setAccessToken } from '../lib/apiClient';
import type { AuthenticatedUser, TokenResponse } from '../types/api';

type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated';

interface AuthContextValue {
  status: AuthStatus;
  user: AuthenticatedUser | null;
  token: string | null;
  expiresAt: string | null;
  login: (kkpId: string, password: string) => Promise<void>;
  logout: (options?: { suppressServerCall?: boolean }) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const AUTH_STORAGE_KEY = 'kintai.authState';

interface PersistedAuthState {
  token: string;
  expiresAt: string;
}

const readPersistedState = (): PersistedAuthState | null => {
  if (typeof window === 'undefined') {
    return null;
  }
  try {
    const raw = window.localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) {
      return null;
    }
    const parsed: PersistedAuthState = JSON.parse(raw);
    if (!parsed.token || !parsed.expiresAt) {
      return null;
    }
    return parsed;
  } catch (error) {
    console.warn('Failed to parse auth state from storage.', error);
    return null;
  }
};

const persistState = (state: PersistedAuthState | null) => {
  if (state) {
    if (typeof window === 'undefined') return;
    window.localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(state));
  } else {
    if (typeof window === 'undefined') return;
    window.localStorage.removeItem(AUTH_STORAGE_KEY);
  }
};

export const AuthProvider = ({ children }: PropsWithChildren) => {
  const [status, setStatus] = useState<AuthStatus>('loading');
  const [token, setTokenState] = useState<string | null>(null);
  const [expiresAt, setExpiresAt] = useState<string | null>(null);
  const [user, setUser] = useState<AuthenticatedUser | null>(null);
  const logoutTimerRef = useRef<number | null>(null);

  const clearTimer = () => {
    if (logoutTimerRef.current !== null) {
      window.clearTimeout(logoutTimerRef.current);
      logoutTimerRef.current = null;
    }
  };

  const clearState = useCallback(() => {
    clearTimer();
    setTokenState(null);
    setAccessToken(null);
    setExpiresAt(null);
    setUser(null);
    persistState(null);
  }, []);

  const fetchCurrentUser = useCallback(async () => {
    const { data } = await apiClient.get<AuthenticatedUser>('/auth/me');
    setUser(data);
    return data;
  }, []);

  const logout = useCallback(
    async (options?: { suppressServerCall?: boolean }) => {
      const suppressCall = options?.suppressServerCall ?? false;
      if (token && !suppressCall) {
        try {
          await apiClient.post('/auth/logout');
        } catch (error) {
          console.warn('Failed to revoke token during logout.', error);
        }
      }
      clearState();
      setStatus('unauthenticated');
    },
    [token, clearState],
  );

  const scheduleAutoLogout = useCallback(
    (expiresAtIso: string) => {
      const expiryTimestamp = Date.parse(expiresAtIso);
      if (Number.isNaN(expiryTimestamp)) {
        return;
      }
      const timeoutMs = Math.max(expiryTimestamp - Date.now(), 0);
      clearTimer();
      logoutTimerRef.current = window.setTimeout(() => {
        void logout({ suppressServerCall: true });
      }, timeoutMs);
    },
    [logout],
  );

  const login = useCallback(
    async (kkpId: string, password: string) => {
      setStatus('loading');
      try {
        const { data } = await apiClient.post<TokenResponse>('/auth/token', {
          kkp_id: kkpId,
          password,
        });

        setTokenState(data.access_token);
        setAccessToken(data.access_token);
        setExpiresAt(data.expires_at);
        persistState({ token: data.access_token, expiresAt: data.expires_at });
        scheduleAutoLogout(data.expires_at);

        await fetchCurrentUser();
        setStatus('authenticated');
      } catch (error) {
        clearState();
        setStatus('unauthenticated');
        throw error;
      }
    },
    [fetchCurrentUser, scheduleAutoLogout, clearState],
  );

  useEffect(() => {
    const initialize = async () => {
      const persisted = readPersistedState();
      if (!persisted) {
        clearState();
        setStatus('unauthenticated');
        return;
      }
      const expiryTimestamp = Date.parse(persisted.expiresAt);
      if (Number.isNaN(expiryTimestamp) || expiryTimestamp <= Date.now()) {
        clearState();
        setStatus('unauthenticated');
        return;
      }
      try {
        setTokenState(persisted.token);
        setAccessToken(persisted.token);
        setExpiresAt(persisted.expiresAt);
        scheduleAutoLogout(persisted.expiresAt);
        await fetchCurrentUser();
        setStatus('authenticated');
      } catch (error) {
        console.warn('Failed to restore authenticated session.', error);
        await logout({ suppressServerCall: true });
      }
    };

    void initialize();
  }, [clearState, fetchCurrentUser, scheduleAutoLogout, logout]);

  useEffect(() => {
    const interceptorId = apiClient.interceptors.response.use(
      (response) => response,
      async (error) => {
        if (axios.isAxiosError(error) && error.response?.status === 401) {
          await logout({ suppressServerCall: true });
        }
        return Promise.reject(error);
      },
    );

    return () => {
      apiClient.interceptors.response.eject(interceptorId);
    };
  }, [logout]);

  useEffect(() => {
    const handleStorage = (event: StorageEvent) => {
      if (event.key === AUTH_STORAGE_KEY && event.newValue === null) {
        void logout({ suppressServerCall: true });
      }
    };

    window.addEventListener('storage', handleStorage);
    return () => {
      window.removeEventListener('storage', handleStorage);
    };
  }, [logout]);

  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      user,
      token,
      expiresAt,
      login,
      logout,
    }),
    [status, user, token, expiresAt, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
