import { Route, Routes } from 'react-router-dom';
import { screen } from '@testing-library/react';
import ProtectedRoute from '../ProtectedRoute';
import UnauthorizedPage from '../../pages/UnauthorizedPage';
import { renderWithProviders } from '../../test/testUtils';
import type { AuthenticatedUser } from '../../types/api';

const useAuthMock = vi.hoisted(() => vi.fn());

vi.mock('../../providers/AuthProvider', () => ({
  useAuth: useAuthMock,
}));

type MockAuthValue = {
  status: 'loading' | 'authenticated' | 'unauthenticated';
  user: AuthenticatedUser | null;
  token: string | null;
  expiresAt: string | null;
  login: ReturnType<typeof vi.fn>;
  logout: ReturnType<typeof vi.fn>;
};

const createAuthValue = (overrides: Partial<MockAuthValue> = {}): MockAuthValue => ({
  status: 'authenticated',
  user: {
    id: 1,
    kkp_id: 'KKP-0001',
    full_name: '山田 太郎',
    role: 'user',
    is_active: true,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  } satisfies AuthenticatedUser,
  token: 'dummy',
  expiresAt: new Date(Date.now() + 1000 * 60 * 60).toISOString(),
  login: vi.fn().mockResolvedValue(undefined),
  logout: vi.fn().mockResolvedValue(undefined),
  ...overrides,
});

describe('ProtectedRoute', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('認証状態が loading の間はローディング表示となる', () => {
    useAuthMock.mockReturnValue(
      createAuthValue({
        status: 'loading',
        user: null,
      }),
    );

    renderWithProviders(
      <Routes>
        <Route element={<ProtectedRoute />}>
          <Route path="/protected" element={<div>保護対象</div>} />
        </Route>
      </Routes>,
      { route: '/protected' },
    );

    expect(screen.getByText('読み込み中です…')).toBeDefined();
  });

  it('未認証の場合は /login へリダイレクトする', () => {
    useAuthMock.mockReturnValue(
      createAuthValue({
        status: 'unauthenticated',
        user: null,
      }),
    );

    renderWithProviders(
      <Routes>
        <Route path="/login" element={<div>ログインページ</div>} />
        <Route element={<ProtectedRoute />}>
          <Route path="/protected" element={<div>保護対象</div>} />
        </Route>
      </Routes>,
      { route: '/protected' },
    );

    expect(screen.getByText('ログインページ')).toBeDefined();
  });

  it('許可されていないロールの場合は /unauthorized へ遷移する', () => {
    useAuthMock.mockReturnValue(
      createAuthValue({
        user: {
          id: 1,
          kkp_id: 'KKP-0001',
          full_name: '山田 太郎',
          role: 'user',
          is_active: true,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        },
      }),
    );

    renderWithProviders(
      <Routes>
        <Route path="/unauthorized" element={<UnauthorizedPage />} />
        <Route element={<ProtectedRoute allowedRoles={['admin']} />}>
          <Route path="/admin" element={<div>管理画面</div>} />
        </Route>
      </Routes>,
      { route: '/admin' },
    );

    expect(screen.getByText('権限が必要です')).toBeDefined();
  });

  it('認証済みかつ許可されたロールなら子要素を表示する', () => {
    useAuthMock.mockReturnValue(
      createAuthValue({
        user: {
          id: 1,
          kkp_id: 'KKP-0003',
          full_name: '田中 一郎',
          role: 'admin',
          is_active: true,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        },
      }),
    );

    renderWithProviders(
      <Routes>
        <Route element={<ProtectedRoute allowedRoles={['admin']} />}>
          <Route path="/admin" element={<div>管理画面</div>} />
        </Route>
      </Routes>,
      { route: '/admin' },
    );

    expect(screen.getByText('管理画面')).toBeDefined();
  });
});
