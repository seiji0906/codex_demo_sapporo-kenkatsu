import { useQuery } from '@tanstack/react-query';
import LoadingScreen from '../components/LoadingScreen';
import { fetchPointSummary } from '../features/points/api';

const PointsPage = () => {
  const { data, isLoading, isError } = useQuery({
    queryKey: ['points', 'summary'],
    queryFn: fetchPointSummary,
  });

  if (isLoading) {
    return <LoadingScreen />;
  }

  if (isError || !data) {
    return (
      <div className="card" role="alert">
        <h1>ポイント情報の取得に失敗しました</h1>
        <p>時間をおいてから再度アクセスしてください。</p>
      </div>
    );
  }

  return (
    <div className="stack">
      <header>
        <h1 style={{ marginBottom: '0.25rem' }}>ポイント管理</h1>
        <p className="helper-text">ポイント残高と利用履歴を確認できます。</p>
      </header>

      <section className="card-grid">
        <div className="card">
          <div className="card__title">現在の残高</div>
          <div className="card__value">{data.balance.toLocaleString('ja-JP')} pt</div>
        </div>
        <div className="card">
          <div className="card__title">交換申請に利用可能</div>
          <div className="card__value">{data.exchangeable.toLocaleString('ja-JP')} pt</div>
        </div>
        <div className="card">
          <div className="card__title">失効予定（60日以内）</div>
          <div className="card__value">{data.expiring_soon.toLocaleString('ja-JP')} pt</div>
        </div>
      </section>

      <section className="card">
        <header className="flex-between">
          <h2>最近のポイント履歴</h2>
          <button type="button" className="btn" style={{ padding: '0.4rem 0.75rem' }}>
            交換申請を行う
          </button>
        </header>

        <table className="table" style={{ marginTop: '1rem' }}>
          <thead>
            <tr>
              <th scope="col">日時</th>
              <th scope="col">内容</th>
              <th scope="col" style={{ width: '120px' }}>
                増減
              </th>
              <th scope="col" style={{ width: '140px' }}>
                取引後残高
              </th>
            </tr>
          </thead>
          <tbody>
            {data.history.length === 0 ? (
              <tr>
                <td colSpan={4}>
                  <p className="helper-text" style={{ margin: 0 }}>
                    まだポイントの履歴がありません。
                  </p>
                </td>
              </tr>
            ) : (
              data.history.map((entry) => (
                <tr key={entry.id}>
                  <td>{new Date(entry.occurred_at).toLocaleString('ja-JP')}</td>
                  <td>{entry.description}</td>
                  <td>
                    <span
                      className={`status-badge ${
                        entry.delta >= 0 ? 'status-badge--success' : 'status-badge--danger'
                      }`}
                    >
                      {entry.delta >= 0 ? '+' : ''}
                      {entry.delta.toLocaleString('ja-JP')} pt
                    </span>
                  </td>
                  <td>{entry.balance_after.toLocaleString('ja-JP')} pt</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </section>
    </div>
  );
};

export default PointsPage;

