import { useEffect, useMemo, useState } from 'react';
import axios from 'axios';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate, useParams } from 'react-router-dom';
import LoadingScreen from '../components/LoadingScreen';
import {
  fetchEventDetail,
  fetchEventRegistration,
  registerForEvent,
} from '../features/events/api';

const statusLabel: Record<string, string> = {
  draft: '下書き',
  published: '公開中',
  archived: '終了',
};

const EventDetailPage = () => {
  const navigate = useNavigate();
  const { eventId } = useParams<{ eventId: string }>();
  const numericId = useMemo(() => Number.parseInt(eventId ?? '', 10), [eventId]);
  const queryClient = useQueryClient();

  const { data, isLoading, isError } = useQuery({
    queryKey: ['events', numericId],
    queryFn: () => fetchEventDetail(numericId),
    enabled: Number.isFinite(numericId),
  });

  const registrationQuery = useQuery({
    queryKey: ['events', numericId, 'registration'],
    queryFn: () => fetchEventRegistration(numericId),
    enabled: Number.isFinite(numericId),
  });

  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const registration = registrationQuery.data;
  const isRegistered = Boolean(registration);

  const registerMutation = useMutation({
    mutationFn: () => registerForEvent(numericId),
    onSuccess: (result) => {
      queryClient.setQueryData(['events', numericId, 'registration'], result);
      setFeedback({
        type: 'success',
        message: `参加登録が完了しました。${result.pointsGranted}ポイントが付与されます。`,
      });
    },
    onError: (error: unknown) => {
      if (axios.isAxiosError(error)) {
        if (error.response?.status === 409) {
          void queryClient.invalidateQueries({ queryKey: ['events', numericId, 'registration'] });
          setFeedback({
            type: 'success',
            message: 'このイベントには既に参加登録済みです。',
          });
          return;
        }
        const detail =
          typeof error.response?.data?.detail === 'string'
            ? error.response?.data?.detail
            : '参加登録に失敗しました。時間をおいて再度お試しください。';
        setFeedback({
          type: 'error',
          message: detail,
        });
      } else {
        setFeedback({
          type: 'error',
          message: '予期しないエラーが発生しました。時間をおいて再度お試しください。',
        });
      }
    },
  });

  useEffect(() => {
    if (registration && (!feedback || feedback.type === 'error')) {
      setFeedback({
        type: 'success',
        message: 'このイベントには既に参加登録済みです。',
      });
    }
  }, [registration, feedback]);

  if (!eventId || !Number.isFinite(numericId)) {
    return (
      <div className="card" role="alert">
        <h1>イベントIDが不正です</h1>
        <button type="button" className="btn" onClick={() => navigate(-1)}>
          戻る
        </button>
      </div>
    );
  }

  if (isLoading) {
    return <LoadingScreen />;
  }

  if (isError || !data) {
    return (
      <div className="card" role="alert">
        <h1>イベント詳細の取得に失敗しました</h1>
        <button type="button" className="btn" onClick={() => navigate(-1)}>
          戻る
        </button>
      </div>
    );
  }

  return (
    <div className="stack">
      <button type="button" className="btn" onClick={() => navigate(-1)} style={{ width: 'fit-content' }}>
        ← イベント一覧へ
      </button>

      <section className="card">
        <header className="flex-between">
          <div>
            <h1 style={{ marginBottom: '0.35rem' }}>{data.title}</h1>
            <p className="helper-text">
              {new Date(data.startAt).toLocaleString('ja-JP')}
              {data.location ? `・${data.location}` : ''}
            </p>
          </div>
          <div>
            <span
              className={`status-badge ${
                data.status === 'draft'
                  ? 'status-badge--warning'
                  : data.status === 'archived' || !data.isPublished
                  ? 'status-badge--danger'
                  : 'status-badge--success'
              }`}
            >
              {statusLabel[data.status] ?? (data.isPublished ? '公開中' : '非公開')}
            </span>
            {data.capacity !== null && (
              <p className="helper-text">定員: {data.capacity} 名</p>
            )}
          </div>
        </header>

        <p style={{ lineHeight: 1.7 }}>{data.description ?? '詳細説明は準備中です。'}</p>

        {feedback ? (
          feedback.type === 'success' ? (
            <div className="status-badge status-badge--success" role="status">
              {feedback.message}
            </div>
          ) : (
            <div className="error-text" role="alert">
              {feedback.message}
            </div>
          )
        ) : null}

        <dl className="stack" style={{ marginTop: '1.5rem' }}>
          <div>
            <dt style={{ fontWeight: 700 }}>主催</dt>
            <dd>主催者ID: {data.organizerId}</dd>
          </div>
          <div>
            <dt style={{ fontWeight: 700 }}>開始日時</dt>
            <dd>{new Date(data.startAt).toLocaleString('ja-JP')}</dd>
          </div>
          <div>
            <dt style={{ fontWeight: 700 }}>終了予定</dt>
            <dd>{data.endAt ? new Date(data.endAt).toLocaleString('ja-JP') : '未設定'}</dd>
          </div>
        </dl>

        <div style={{ marginTop: '2rem' }}>
          <button
            type="button"
            className="btn"
            onClick={() => {
              setFeedback(null);
              registerMutation.mutate();
            }}
            disabled={
              registerMutation.isPending ||
              isRegistered ||
              !data.isPublished ||
              data.status !== 'published'
            }
          >
            {registerMutation.isPending ? '登録処理中…' : isRegistered ? '登録済み' : '参加登録する'}
          </button>
        </div>
      </section>
    </div>
  );
};

export default EventDetailPage;
