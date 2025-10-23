import axios from 'axios';
import { apiClient } from '../../lib/apiClient';

export type EventStatus = string;

interface EventReadApi {
  id: number;
  organizer_id: number;
  title: string;
  description: string | null;
  category: string | null;
  location: string | null;
  start_at: string;
  end_at: string | null;
  capacity: number | null;
  status: string;
  is_published: boolean;
  created_at: string;
  updated_at: string;
}

interface EventListResponse {
  items: EventReadApi[];
}

export interface EventSummary {
  id: number;
  title: string;
  category: string | null;
  startAt: string;
  endAt: string | null;
  location: string | null;
  capacity: number | null;
  status: EventStatus;
  isPublished: boolean;
}

export interface EventDetail extends EventSummary {
  description: string | null;
  organizerId: number;
  createdAt: string;
  updatedAt: string;
}

export interface EventAttendanceResult {
  eventId: number;
  userId: number;
  pointsGranted: number;
  attendedAt: string;
}

const mapApiEvent = (event: EventReadApi): EventDetail => ({
  id: event.id,
  title: event.title,
  category: event.category,
  startAt: event.start_at,
  endAt: event.end_at,
  location: event.location,
  capacity: event.capacity,
  status: event.status,
  isPublished: event.is_published,
  description: event.description,
  organizerId: event.organizer_id,
  createdAt: event.created_at,
  updatedAt: event.updated_at,
});

const fallbackEvents: EventDetail[] = [
  {
    id: 1,
    title: '朝の健康ウォーキング',
    category: 'ウォーキング',
    startAt: '2024-05-08T09:00:00+09:00',
    endAt: '2024-05-08T11:00:00+09:00',
    location: '中央公園 集合場所A',
    capacity: 40,
    status: 'published',
    isPublished: true,
    description: '中央公園を3km歩く早朝ウォーキングです。参加者には500ポイント付与されます。',
    organizerId: 1,
    createdAt: '2024-05-01T09:00:00+09:00',
    updatedAt: '2024-05-01T09:00:00+09:00',
  },
  {
    id: 2,
    title: 'オンライン体操（いきいき体操）',
    category: 'オンライン',
    startAt: '2024-05-09T10:30:00+09:00',
    endAt: '2024-05-09T11:30:00+09:00',
    location: 'Zoom（URLは前日配信）',
    capacity: 100,
    status: 'published',
    isPublished: true,
    description: 'Zoom を使ったオンライン体操です。事務局のインストラクターが一緒に体を動かします。',
    organizerId: 1,
    createdAt: '2024-05-01T09:00:00+09:00',
    updatedAt: '2024-05-01T09:00:00+09:00',
  },
];

export const fetchEvents = async (): Promise<EventSummary[]> => {
  try {
    const { data } = await apiClient.get<EventListResponse>('/events');
    return data.items.map(mapApiEvent);
  } catch (error) {
    if (axios.isAxiosError(error) && (!error.response || error.response.status === 404)) {
      console.info('イベントAPI未実装のためスタブデータを使用します。');
      return fallbackEvents;
    }
    throw error;
  }
};

export const fetchEventDetail = async (eventId: number): Promise<EventDetail> => {
  try {
    const { data } = await apiClient.get<EventReadApi>(`/events/${eventId}`);
    return mapApiEvent(data);
  } catch (error) {
    if (axios.isAxiosError(error) && (!error.response || error.response.status === 404)) {
      const stub = fallbackEvents.find((event) => event.id === eventId);
      if (stub) {
        console.info('イベント詳細API未実装のためスタブデータを使用します。');
        return stub;
      }
    }
    throw error;
  }
};

type EventAttendanceResponse = {
  event_id: number;
  user_id: number;
  points_granted: number;
  attended_at: string;
};

const mapAttendanceResponse = (data: EventAttendanceResponse): EventAttendanceResult => ({
  eventId: data.event_id,
  userId: data.user_id,
  pointsGranted: data.points_granted,
  attendedAt: data.attended_at,
});

export const registerForEvent = async (eventId: number): Promise<EventAttendanceResult> => {
  const { data } = await apiClient.post<EventAttendanceResponse>(`/events/${eventId}/register`, {});
  return mapAttendanceResponse(data);
};

export const fetchEventRegistration = async (
  eventId: number,
): Promise<EventAttendanceResult | null> => {
  try {
    const { data } = await apiClient.get<EventAttendanceResponse>(
      `/events/${eventId}/registration`,
    );
    return mapAttendanceResponse(data);
  } catch (error) {
    if (axios.isAxiosError(error) && error.response?.status === 404) {
      return null;
    }
    throw error;
  }
};
