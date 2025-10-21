import { useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate, useParams } from 'react-router-dom';
import LoadingScreen from '../components/LoadingScreen';
import { fetchEventDetail } from '../features/events/api';

const statusLabel: Record<string, string> = {
  draft: '下書き',
  published: '公開中',
  archived: '終了',
};

const EventDetailPage = () => {
  const navigate = useNavigate();
  const { eventId } = useParams<{ eventId: string }>();
  const numericId = useMemo(() => Number.parseInt(eventId ?? '', 10), [eventId]);

  const { data, isLoading, isError } = useQuery({
    queryKey: ['events', numericId],
    queryFn: () => fetchEventDetail(numericId),
    enabled: Number.isFinite(numericId),
  });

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
          <button type="button" className="btn">
            参加登録する
          </button>
        </div>
      </section>
    </div>
  );
};

export default EventDetailPage;
