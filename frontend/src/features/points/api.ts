import axios from 'axios';
import { apiClient } from '../../lib/apiClient';

export interface PointHistoryEntry {
  id: number;
  occurred_at: string;
  description: string;
  delta: number;
  balance_after: number;
}

export interface PointSummary {
  balance: number;
  expiring_soon: number;
  exchangeable: number;
  history: PointHistoryEntry[];
}

const fallbackSummary: PointSummary = {
  balance: 1240,
  expiring_soon: 200,
  exchangeable: 1000,
  history: [
    {
      id: 101,
      occurred_at: '2024-05-06T09:15:00+09:00',
      description: 'イベント参加「朝の健康ウォーキング」',
      delta: 300,
      balance_after: 1240,
    },
    {
      id: 100,
      occurred_at: '2024-05-04T18:05:00+09:00',
      description: '交換申請（市内商品券）',
      delta: -500,
      balance_after: 940,
    },
    {
      id: 99,
      occurred_at: '2024-05-03T12:20:00+09:00',
      description: '歩数達成ボーナス（8000歩）',
      delta: 200,
      balance_after: 1440,
    },
  ],
};

export const fetchPointSummary = async (): Promise<PointSummary> => {
  try {
    const { data } = await apiClient.get<PointSummary>('/points/summary');
    return data;
  } catch (error) {
    if (axios.isAxiosError(error) && (!error.response || error.response.status === 404)) {
      console.info('ポイントAPI未実装のためスタブデータを使用します。');
      return fallbackSummary;
    }
    throw error;
  }
};

