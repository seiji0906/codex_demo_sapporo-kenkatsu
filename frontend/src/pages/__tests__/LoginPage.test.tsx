import { AxiosError, type AxiosResponse } from 'axios';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { act } from 'react-dom/test-utils';
import LoginPage from '../LoginPage';
import { renderWithProviders } from '../../test/testUtils';
import type { AuthenticatedUser } from '../../types/api';

const useAuthMock = vi.hoisted(() => vi.fn());
const navigateMock = vi.hoisted(() => vi.fn());

vi.mock('../../providers/AuthProvider', () => ({
  useAuth: useAuthMock,
}));

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom');
  return {
    ...actual,
    useNavigate: () => navigateMock,
  };
});

const createBaseAuthValue = () => ({
  status: 'unauthenticated' as const,
  user: null as AuthenticatedUser | null,
  token: null,
  expiresAt: null,
  logout: vi.fn().mockResolvedValue(undefined),
});

describe('LoginPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('ログインフォーム送信で useAuth.login が呼ばれる', async () => {
    const loginMock = vi.fn().mockResolvedValue(undefined);
    useAuthMock.mockReturnValue({
      ...createBaseAuthValue(),
      login: loginMock,
    });
    const user = userEvent.setup();
    renderWithProviders(<LoginPage />);

    await user.type(screen.getByLabelText('KKP-ID'), ' KKP-0001 ');
    await user.type(screen.getByLabelText('パスコード'), 'yamada123');
    await act(async () => {
      await user.click(screen.getByRole('button', { name: 'ログイン' }));
    });

    await waitFor(() => {
      expect(loginMock).toHaveBeenCalledWith('KKP-0001', 'yamada123');
    });
  });

  it('ログイン失敗時にエラーメッセージを表示する', async () => {
    const loginMock = vi.fn().mockRejectedValue(
      new AxiosError(
        'Unauthorized',
        'ERR_BAD_REQUEST',
        {},
        {},
        {
          data: { detail: '資格情報が正しくありません。' },
          status: 401,
          statusText: 'Unauthorized',
          headers: {},
          config: {},
        } as AxiosResponse,
      ),
    );

    useAuthMock.mockReturnValue({
      ...createBaseAuthValue(),
      login: loginMock,
    });

    const user = userEvent.setup();
    renderWithProviders(<LoginPage />);

    await user.type(screen.getByLabelText('KKP-ID'), 'KKP-9999');
    await user.type(screen.getByLabelText('パスコード'), 'badpass');
    await act(async () => {
      await user.click(screen.getByRole('button', { name: 'ログイン' }));
    });

    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain('資格情報が正しくありません。');
  });
});
