import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import LoadingScreen from '../components/LoadingScreen';
import { fetchNotifications, type NotificationItem } from '../features/notifications/api';

const NotificationsPage = () => {
  const { data, isLoading, isError } = useQuery({
    queryKey: ['notifications'],
    queryFn: fetchNotifications,
  });
  const [readIds, setReadIds] = useState<number[]>([]);

  const notifications = useMemo(() => {
    const source = Array.isArray(data)
      ? data
      : Array.isArray((data as unknown as { items?: unknown })?.items)
      ? ((data as unknown as { items: NotificationItem[] }).items)
      : [];

    return source.map((item) => ({
      ...item,
      openedAt: item.openedAt ?? (readIds.includes(item.id) ? new Date().toISOString() : null),
    }));
  }, [data, readIds]);

  if (isLoading) {
    return <LoadingScreen />;
  }

  if (isError || !data) {
    return (
      <div className="card" role="alert">
        <h1>お知らせの取得に失敗しました</h1>
        <p>時間をおいて再度アクセスしてください。</p>
      </div>
    );
  }

  return (
    <div className="stack">
      <header>
        <h1 style={{ marginBottom: '0.25rem' }}>お知らせ</h1>
        <p className="helper-text">システムからのお知らせ、イベント情報、アンケート依頼が表示されます。</p>
      </header>

      <div className="stack">
        {notifications.map((notification) => {
          const read = notification.openedAt !== null;
          return (
            <article className="card" key={notification.id}>
              <header className="flex-between" style={{ alignItems: 'flex-start' }}>
                <div>
                  <h2 style={{ marginBottom: '0.25rem' }}>{notification.title}</h2>
                  <div className="helper-text">
                    配信日時: {new Date(notification.deliveredAt).toLocaleString('ja-JP')}
                  </div>
                </div>
                <span
                  className={`status-badge ${
                    read ? 'status-badge--success' : 'status-badge--warning'
                  }`}
                >
                  {read ? '既読' : '未読'}
                </span>
              </header>
              <p style={{ lineHeight: 1.6 }}>{notification.body}</p>
              {!read && (
                <button
                  type="button"
                  className="btn"
                  style={{ padding: '0.4rem 0.75rem', width: 'fit-content' }}
                  onClick={() => setReadIds((prev) => [...prev, notification.id])}
                >
                  既読にする
                </button>
              )}
            </article>
          );
        })}
      </div>
    </div>
  );
};

export default NotificationsPage;
