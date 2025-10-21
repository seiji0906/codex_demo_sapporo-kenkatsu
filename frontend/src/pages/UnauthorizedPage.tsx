import { Link } from 'react-router-dom';

const UnauthorizedPage = () => (
  <main className="app-shell__content">
    <div className="card" role="alert">
      <h1>権限が必要です</h1>
      <p>この機能を利用する権限がありません。必要な場合は、事務局にお問い合わせください。</p>
      <p>
        <Link to="/">ダッシュボードへ戻る</Link>
      </p>
    </div>
  </main>
);

export default UnauthorizedPage;

