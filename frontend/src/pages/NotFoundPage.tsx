import { Link } from 'react-router-dom';

const NotFoundPage = () => (
  <main className="app-shell__content">
    <div className="card" role="alert">
      <h1>ページが見つかりません</h1>
      <p>指定されたURLのページは存在しないか、移動した可能性があります。</p>
      <p>
        <Link to="/">ダッシュボードに戻る</Link>
      </p>
    </div>
  </main>
);

export default NotFoundPage;

