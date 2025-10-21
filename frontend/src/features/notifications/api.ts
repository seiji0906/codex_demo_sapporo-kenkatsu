import axios from 'axios';
import { apiClient } from '../../lib/apiClient';

interface NotificationFeedItemApi {
  id: number;
  title: string;
  body: string;
  delivered_at: string;
  opened_at: string | null;
}

interface NotificationFeedResponse {
  items: NotificationFeedItemApi[];
}

export interface NotificationItem {
  id: number;
  title: string;
  body: string;
  deliveredAt: string;
  openedAt: string | null;
}

const fallbackNotifications: NotificationItem[] = [
  {
    id: 201,
    title: '【重要】5/10 栄養講座 満席のお知らせ',
    body: 'キャンセル待ちをご希望の方は問い合わせフォームからご連絡ください。',
    deliveredAt: '2024-05-06T09:00:00+09:00',
    openedAt: null,
  },
  {
    id: 200,
    title: '歩数ボーナスが付与されました',
    body: '5/5 の歩数が8000歩を超えたため、200ポイントを付与しました。',
    deliveredAt: '2024-05-05T21:10:00+09:00',
    openedAt: '2024-05-06T08:15:00+09:00',
  },
  {
    id: 199,
    title: 'アンケートのお願い：健康ポイント制度の満足度',
    body: '回答所要時間は5分程度です。5/15 までにご回答ください。',
    deliveredAt: '2024-05-04T10:05:00+09:00',
    openedAt: null,
  },
];

export const fetchNotifications = async (): Promise<NotificationItem[]> => {
  try {
    const { data } = await apiClient.get<NotificationFeedResponse>('/notifications');
    return data.items.map((item) => ({
      id: item.id,
      title: item.title,
      body: item.body,
      deliveredAt: item.delivered_at,
      openedAt: item.opened_at,
    }));
  } catch (error) {
    if (axios.isAxiosError(error) && (!error.response || error.response.status === 404)) {
      console.info('通知API未実装のためスタブデータを使用します。');
      return fallbackNotifications;
    }
    throw error;
  }
};
