import { useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import LoadingScreen from '../components/LoadingScreen';
import { fetchDashboardSummary } from '../features/dashboard/api';

const formatDateLabel = (isoDate: string) =>
  new Date(isoDate).toLocaleDateString('ja-JP', {
    month: 'numeric',
    day: 'numeric',
    weekday: 'short',
  });

const DashboardPage = () => {
  const { data, isLoading, isError } = useQuery({
    queryKey: ['dashboard', 'summary'],
    queryFn: fetchDashboardSummary,
  });

  const weeklyAverage = useMemo(() => {
    if (!data) return 0;
    const total = data.weeklySteps.reduce((sum, item) => sum + item.steps, 0);
    return Math.round(total / data.weeklySteps.length);
  }, [data]);

  if (isLoading) {
    return <LoadingScreen />;
  }

  if (isError || !data) {
    return (
      <main className="app-shell__content">
        <div className="card" role="alert">
          <h1>ダッシュボードの読み込みに失敗しました</h1>
          <p>時間をおいて再度アクセスしてください。</p>
        </div>
      </main>
    );
  }

  return (
    <main className="app-shell__content">
      <header className="flex-between" style={{ marginBottom: '1.5rem' }}>
        <div>
          <h1 style={{ marginBottom: '0.25rem' }}>ダッシュボード</h1>
          <p className="helper-text">歩数・ポイント・イベントのサマリを確認できます。</p>
        </div>
      </header>

      <section className="card-grid" aria-label="主要指標">
        <div className="card">
          <div className="card__title">現在のポイント残高</div>
          <div className="card__value">{data.pointsBalance.toLocaleString('ja-JP')} pt</div>
        </div>
        <div className="card">
          <div className="card__title">本日の歩数</div>
          <div className="card__value">{data.stepsToday.toLocaleString('ja-JP')} 歩</div>
          <p className="helper-text">直近7日平均: {weeklyAverage.toLocaleString('ja-JP')} 歩</p>
        </div>
        <div className="card">
          <div className="card__title">未読のお知らせ</div>
          <div className="card__value">{data.unreadNotifications} 件</div>
        </div>
        <div className="card">
          <div className="card__title">交換申請（承認待ち）</div>
          <div className="card__value">{data.pendingExchangeRequests} 件</div>
        </div>
      </section>

      <section className="card" style={{ marginBottom: '1.5rem' }}>
        <h2>歩数推移（直近7日）</h2>
        <div className="stack" style={{ marginTop: '1rem' }}>
          {data.weeklySteps.map((item) => (
            <div className="flex-between" key={item.date}>
              <span>{formatDateLabel(item.date)}</span>
              <span>{item.steps.toLocaleString('ja-JP')} 歩</span>
            </div>
          ))}
        </div>
      </section>

      <section className="card">
        <h2>今後のイベント予定</h2>
        {data.upcomingEvents.length === 0 ? (
          <p className="helper-text">予定されているイベントはありません。</p>
        ) : (
          <table className="table" style={{ marginTop: '1rem' }}>
            <thead>
              <tr>
                <th scope="col">開催日時</th>
                <th scope="col">イベント名</th>
                <th scope="col">会場</th>
              </tr>
            </thead>
            <tbody>
              {data.upcomingEvents.map((event) => (
                <tr key={event.id}>
                  <td>{new Date(event.scheduled_at).toLocaleString('ja-JP')}</td>
                  <td>{event.name}</td>
                  <td>{event.location}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </main>
  );
};

export default DashboardPage;
