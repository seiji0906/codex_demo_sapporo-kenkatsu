import axios from 'axios';
import { apiClient } from '../../lib/apiClient';

export interface DashboardSummary {
  stepsToday: number;
  weeklySteps: Array<{ date: string; steps: number }>;
  pointsBalance: number;
  pendingExchangeRequests: number;
  unreadNotifications: number;
  upcomingEvents: Array<{
    id: number;
    name: string;
    scheduled_at: string;
    location: string;
  }>;
}

const fallbackSummary: DashboardSummary = {
  stepsToday: 7356,
  weeklySteps: [
    { date: '2024-05-01', steps: 8123 },
    { date: '2024-05-02', steps: 9544 },
    { date: '2024-05-03', steps: 10234 },
    { date: '2024-05-04', steps: 6788 },
    { date: '2024-05-05', steps: 7345 },
    { date: '2024-05-06', steps: 8901 },
    { date: '2024-05-07', steps: 7356 },
  ],
  pointsBalance: 1240,
  pendingExchangeRequests: 1,
  unreadNotifications: 3,
  upcomingEvents: [
    {
      id: 1,
      name: '朝の健康ウォーキング（中央公園）',
      scheduled_at: '2024-05-08T09:00:00+09:00',
      location: '中央公園 集合場所A',
    },
    {
      id: 2,
      name: '栄養講座：たんぱく質の取り方',
      scheduled_at: '2024-05-10T14:00:00+09:00',
      location: '保健センター 第2会議室',
    },
  ],
};

export const fetchDashboardSummary = async (): Promise<DashboardSummary> => {
  try {
    const { data } = await apiClient.get<DashboardSummary>('/dashboard/summary');
    return data;
  } catch (error) {
    if (axios.isAxiosError(error) && (!error.response || error.response.status === 404)) {
      console.info('Dashboard summary API未実装のためスタブデータを使用します。');
      return fallbackSummary;
    }
    throw error;
  }
};

