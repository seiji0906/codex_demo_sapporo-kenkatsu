import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import LoadingScreen from '../components/LoadingScreen';
import { fetchEvents } from '../features/events/api';

const statusLabel: Record<string, string> = {
  draft: '下書き',
  published: '公開中',
  archived: '終了',
};

const EventsPage = () => {
  const [keyword, setKeyword] = useState('');
  const { data, isLoading, isError } = useQuery({
    queryKey: ['events'],
    queryFn: fetchEvents,
  });

  const filteredEvents = useMemo(() => {
    if (!data) return [];
    if (!keyword) return data;
    const lower = keyword.toLowerCase();
    return data.filter((event) =>
      `${event.title}${event.location ?? ''}${event.category ?? ''}`.toLowerCase().includes(lower),
    );
  }, [data, keyword]);

  if (isLoading) {
    return <LoadingScreen />;
  }

  if (isError || !data) {
    return (
      <div className="card" role="alert">
        <h1>イベント一覧の取得に失敗しました</h1>
        <p>時間をおいて再読み込みしてください。</p>
      </div>
    );
  }

  return (
    <div className="stack">
      <header className="flex-between">
        <div>
          <h1 style={{ marginBottom: '0.25rem' }}>イベント一覧</h1>
          <p className="helper-text">開催予定のイベントを検索・参加できます。</p>
        </div>
        <div className="form-field" style={{ marginBottom: 0 }}>
          <label htmlFor="keyword">キーワード検索</label>
          <input
            id="keyword"
            type="search"
            placeholder="イベント名・カテゴリ・会場"
            value={keyword}
            onChange={(event) => setKeyword(event.target.value)}
          />
        </div>
      </header>

      <table className="table">
        <thead>
          <tr>
            <th scope="col">開催日時</th>
            <th scope="col">イベント名</th>
            <th scope="col">カテゴリ</th>
            <th scope="col">会場</th>
            <th scope="col">公開状態</th>
            <th scope="col" style={{ width: '120px' }}>
              操作
            </th>
          </tr>
        </thead>
        <tbody>
          {filteredEvents.length === 0 ? (
            <tr>
              <td colSpan={6}>
                <p className="helper-text" style={{ margin: 0 }}>
                  条件に合致するイベントはありません。
                </p>
              </td>
            </tr>
          ) : (
            filteredEvents.map((event) => (
              <tr key={event.id}>
                <td>{new Date(event.startAt).toLocaleString('ja-JP')}</td>
                <td>{event.title}</td>
                <td>{event.category ?? '未分類'}</td>
                <td>{event.location ?? '未設定'}</td>
                <td>
                  <span
                    className={`status-badge ${
                      event.status === 'draft'
                        ? 'status-badge--warning'
                        : event.status === 'archived' || !event.isPublished
                        ? 'status-badge--danger'
                        : 'status-badge--success'
                    }`}
                  >
                    {statusLabel[event.status] ?? (event.isPublished ? '公開中' : '非公開')}
                  </span>
                </td>
                <td>
                  <Link to={`/events/${event.id}`} className="btn" style={{ padding: '0.4rem 0.75rem' }}>
                    詳細
                  </Link>
                </td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
};

export default EventsPage;
