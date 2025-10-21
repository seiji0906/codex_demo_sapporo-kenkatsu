import { useQuery } from '@tanstack/react-query';
import { FormEvent, useMemo, useState } from 'react';
import LoadingScreen from '../components/LoadingScreen';
import {
  fetchAdminUsers,
  type AdminUserListResponse,
  type FetchAdminUsersParams,
} from '../features/admin/api';

const statusFilterOptions = [
  { value: '', label: 'すべて' },
  { value: 'ACTIVE', label: '有効' },
  { value: 'PENDING', label: '保留' },
  { value: 'WITHDRAWN', label: '退会' },
];

const statusLabel = (status: string) => {
  switch (status) {
    case 'ACTIVE':
      return '有効';
    case 'PENDING':
      return '保留';
    case 'WITHDRAWN':
      return '退会';
    default:
      return status;
  }
};

const AdminUserListPage = () => {
  const [kkpId, setKkpId] = useState('');
  const [name, setName] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [appliedFilters, setAppliedFilters] = useState<FetchAdminUsersParams>({});

  const { data, isLoading, isFetching, error, refetch } = useQuery<AdminUserListResponse, Error>({
    queryKey: ['adminUsers', appliedFilters],
    queryFn: () => fetchAdminUsers(appliedFilters),
    keepPreviousData: true,
  });

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const nextFilters: FetchAdminUsersParams = {};
    if (kkpId.trim()) {
      nextFilters.kkp_id = kkpId.trim();
    }
    if (name.trim()) {
      nextFilters.name = name.trim();
    }
    if (statusFilter) {
      nextFilters.status_filter = statusFilter;
    }
    setAppliedFilters(nextFilters);
  };

  const handleReset = () => {
    setKkpId('');
    setName('');
    setStatusFilter('');
    setAppliedFilters({});
  };

  const rows = data?.items ?? [];

  const totalLabel = useMemo(() => {
    if (!data) return '';
    return `該当件数: ${data.total} 件`;
  }, [data]);

  return (
    <div className="stack">
      <header>
        <h1 style={{ marginBottom: '0.25rem' }}>対象者一覧</h1>
        <p className="helper-text">
          管理対象となる利用者の基本情報を確認できます。KKP-ID・氏名・ステータスで絞り込みが可能です。
        </p>
      </header>

      <section className="card" style={{ position: 'relative' }}>
        <form
          onSubmit={handleSubmit}
          onReset={handleReset}
          style={{
            display: 'grid',
            gap: '1rem',
            gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
            alignItems: 'end',
          }}
        >
          <div className="form-field">
            <label htmlFor="filterKkpId">KKP-ID</label>
            <input
              id="filterKkpId"
              type="text"
              value={kkpId}
              onChange={(event) => setKkpId(event.target.value)}
              placeholder="例: KKP0001"
            />
          </div>
          <div className="form-field">
            <label htmlFor="filterName">氏名（部分一致）</label>
            <input
              id="filterName"
              type="text"
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="例: 山田"
            />
          </div>
          <div className="form-field">
            <label htmlFor="filterStatus">ステータス</label>
            <select
              id="filterStatus"
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value)}
            >
              {statusFilterOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
          <div className="form-field" style={{ alignSelf: 'flex-end', display: 'flex', gap: '0.5rem' }}>
            <button type="submit" className="btn">
              検索
            </button>
            <button type="reset" className="btn" style={{ backgroundColor: '#f2f2f2', color: '#333' }}>
              クリア
            </button>
          </div>
        </form>

        {isLoading ? (
          <LoadingScreen />
        ) : (
          <div className="stack" style={{ gap: '0.75rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span className="helper-text">{totalLabel}</span>
              <button
                type="button"
                className="btn"
                onClick={() => refetch()}
                disabled={isFetching}
                style={{ backgroundColor: '#f2f2f2', color: '#333' }}
              >
                再読込
              </button>
            </div>

            {error ? (
              <div className="error-text" role="alert">
                対象者一覧の取得に失敗しました: {error.message}
              </div>
            ) : (
              <div style={{ overflowX: 'auto' }}>
                <table className="table" style={{ minWidth: '900px' }}>
                  <thead>
                    <tr>
                      <th scope="col">KKP-ID</th>
                      <th scope="col">氏名</th>
                      <th scope="col">カナ</th>
                      <th scope="col">ステータス</th>
                      <th scope="col">状態</th>
                      <th scope="col">保有ポイント</th>
                      <th scope="col">最新歩数</th>
                      <th scope="col">登録日時</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.length === 0 ? (
                      <tr>
                        <td colSpan={8}>
                          <p className="helper-text" style={{ margin: 0 }}>
                            該当する対象者が見つかりませんでした。
                          </p>
                        </td>
                      </tr>
                    ) : (
                      rows.map((user) => (
                        <tr key={user.id}>
                          <td>{user.kkp_id}</td>
                          <td>{user.full_name ?? '未登録'}</td>
                          <td>{user.name_kana ?? '未登録'}</td>
                          <td>{statusLabel(user.status)}</td>
                          <td>{user.is_active ? 'アクティブ' : '停止中'}</td>
                          <td>{user.points_balance.toLocaleString('ja-JP')} pt</td>
                          <td>{user.recent_steps.toLocaleString('ja-JP')} 歩</td>
                          <td>
                            {new Date(user.created_at).toLocaleString('ja-JP', {
                              year: 'numeric',
                              month: '2-digit',
                              day: '2-digit',
                              hour: '2-digit',
                              minute: '2-digit',
                            })}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {isFetching && !isLoading ? (
          <div
            aria-hidden="true"
            style={{
              position: 'absolute',
              inset: 0,
              backgroundColor: 'rgba(255, 255, 255, 0.5)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <LoadingScreen />
          </div>
        ) : null}
      </section>
    </div>
  );
};

export default AdminUserListPage;
