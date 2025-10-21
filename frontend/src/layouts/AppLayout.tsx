import { NavLink, Outlet } from 'react-router-dom';
import { useAuth } from '../providers/AuthProvider';

const AppLayout = () => {
  const { user, logout, expiresAt } = useAuth();

  const expiryLabel = expiresAt
    ? new Date(expiresAt).toLocaleString('ja-JP', {
        month: 'numeric',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      })
    : '未取得';

  return (
    <div className="app-shell">
      <header className="app-shell__header">
        <div>
          <div style={{ fontWeight: 700, fontSize: '1.1rem' }}>健康ポイント管理システム</div>
          <div style={{ fontSize: '0.9rem' }}>
            ようこそ、{user?.full_name ?? user?.kkp_id ?? '利用者'} さん
          </div>
        </div>
        <div style={{ textAlign: 'right' }}>
          <div className="helper-text">セッション有効期限: {expiryLabel}</div>
          <button
            type="button"
            className="btn"
            onClick={() => {
              void logout();
            }}
            style={{ marginTop: '0.4rem' }}
          >
            ログアウト
          </button>
        </div>
      </header>
      <nav className="app-shell__nav" aria-label="主要メニュー">
        <NavLink to="/" end className="app-shell__nav-link">
          ダッシュボード
        </NavLink>
        <NavLink to="/events" className="app-shell__nav-link">
          イベント
        </NavLink>
        <NavLink to="/points" className="app-shell__nav-link">
          ポイント
        </NavLink>
        <NavLink to="/qr-scan" className="app-shell__nav-link">
          QRチェックイン
        </NavLink>
        <NavLink to="/notifications" className="app-shell__nav-link">
          お知らせ
        </NavLink>
        {user?.role === 'admin' || user?.role === 'office' ? (
          <NavLink to="/admin" className="app-shell__nav-link">
            管理メニュー
          </NavLink>
        ) : null}
      </nav>
      <div className="app-shell__content">
        <Outlet />
      </div>
    </div>
  );
};

export default AppLayout;

