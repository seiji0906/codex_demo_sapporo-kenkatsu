import { Link } from 'react-router-dom';
import { useAuth } from '../providers/AuthProvider';

const AdminDashboardPage = () => {
  const { user } = useAuth();

  return (
    <div className="stack">
      <header>
        <h1 style={{ marginBottom: '0.25rem' }}>管理メニュー</h1>
        <p className="helper-text">
          {user?.full_name ?? user?.kkp_id} さんは {user?.role.toUpperCase()} 権限で管理メニューを利用できます。
        </p>
      </header>

      <div className="card-grid">
        <article className="card">
          <h2>対象者一覧</h2>
          <p className="helper-text">
            現在登録されている対象者の氏名・ステータスなどを確認します。必要に応じてステータスの絞り込みが可能です。
          </p>
          <Link to="/admin/users" className="btn" style={{ width: 'fit-content' }}>
            一覧へ
          </Link>
        </article>
        <article className="card">
          <h2>対象者CSV取込</h2>
          <p className="helper-text">
            事務局が提供するCSVを取り込み、対象者情報を一括更新します。結果はCSVでダウンロードできます。
          </p>
          <Link to="/admin/users/import" className="btn" style={{ width: 'fit-content' }}>
            取込画面へ
          </Link>
        </article>
        <article className="card">
          <h2>開催者管理</h2>
          <p className="helper-text">イベント開催者の登録・権限変更ができます。（API 実装待ち）</p>
          <button type="button" className="btn" disabled>
            準備中
          </button>
        </article>
      </div>
    </div>
  );
};

export default AdminDashboardPage;
