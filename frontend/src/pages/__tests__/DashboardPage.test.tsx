import { screen, waitFor } from '@testing-library/react';
import DashboardPage from '../DashboardPage';
import { renderWithProviders } from '../../test/testUtils';
import type { DashboardSummary } from '../../features/dashboard/api';

const fetchDashboardSummaryMock = vi.hoisted(() => vi.fn());

vi.mock('../../providers/AuthProvider', () => ({
  useAuth: () => ({
    status: 'authenticated' as const,
    user: {
      id: 1,
      kkp_id: 'KKP-0001',
      full_name: '山田 太郎',
      role: 'user',
      is_active: true,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    },
    token: 'dummy-token',
    expiresAt: new Date(Date.now() + 60 * 60 * 1000).toISOString(),
    login: vi.fn(),
    logout: vi.fn(),
  }),
}));

vi.mock('../../features/dashboard/api', () => ({
  fetchDashboardSummary: fetchDashboardSummaryMock,
}));

describe('DashboardPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('ダッシュボードのサマリ情報を表示する', async () => {
    const summary: DashboardSummary = {
      stepsToday: 8200,
      weeklySteps: [
        { date: '2024-05-01', steps: 6000 },
        { date: '2024-05-02', steps: 7200 },
        { date: '2024-05-03', steps: 8100 },
        { date: '2024-05-04', steps: 9800 },
        { date: '2024-05-05', steps: 5000 },
        { date: '2024-05-06', steps: 7500 },
        { date: '2024-05-07', steps: 8200 },
      ],
      pointsBalance: 1540,
      pendingExchangeRequests: 2,
      unreadNotifications: 3,
      upcomingEvents: [
        {
          id: 11,
          name: 'バランス体操教室',
          scheduled_at: '2024-05-08T10:00:00+09:00',
          location: '中央区民センター',
        },
      ],
    };

    fetchDashboardSummaryMock.mockResolvedValue(summary);

    renderWithProviders(<DashboardPage />);

    await waitFor(() => expect(fetchDashboardSummaryMock).toHaveBeenCalled());
    expect(await screen.findByText('ダッシュボード')).toBeDefined();

    const pointsTitle = await screen.findByText('現在のポイント残高');
    const pointsValue = pointsTitle.parentElement?.querySelector('.card__value');
    expect(pointsValue?.textContent).toContain('1,540');

    const stepsTitle = await screen.findByText('本日の歩数');
    const stepsValue = stepsTitle.parentElement?.querySelector('.card__value');
    expect(stepsValue?.textContent).toContain('8,200');

    const unreadTitle = await screen.findByText('未読のお知らせ');
    const unreadValue = unreadTitle.parentElement?.querySelector('.card__value');
    expect(unreadValue?.textContent).toContain('3');

    const exchangeTitle = await screen.findByText('交換申請（承認待ち）');
    const exchangeValue = exchangeTitle.parentElement?.querySelector('.card__value');
    expect(exchangeValue?.textContent).toContain('2');

    expect(await screen.findByText('直近7日平均: 7,400 歩')).toBeDefined();
    expect(await screen.findByText('バランス体操教室')).toBeDefined();
  });

  it('API 失敗時にはエラーメッセージを表示する', async () => {
    fetchDashboardSummaryMock.mockRejectedValue(new Error('network error'));

    renderWithProviders(<DashboardPage />);

    const message = await screen.findByText('ダッシュボードの読み込みに失敗しました');
    expect(message).toBeDefined();
  });
});
