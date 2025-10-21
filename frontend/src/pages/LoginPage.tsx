import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { useLocation, useNavigate } from 'react-router-dom';
import { AxiosError } from 'axios';
import { useAuth } from '../providers/AuthProvider';

type LoginFormData = {
  kkpId: string;
  password: string;
};

const LoginPage = () => {
  const { login, status } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormData>({
    defaultValues: {
      kkpId: '',
      password: '',
    },
  });

  const onSubmit = async (data: LoginFormData) => {
    try {
      setErrorMessage(null);
      await login(data.kkpId.trim(), data.password);
      const redirectTo =
        (location.state as { from?: { pathname?: string } } | null)?.from?.pathname ?? '/';
      navigate(redirectTo, { replace: true });
    } catch (error) {
      if (error instanceof AxiosError) {
        setErrorMessage(error.response?.data?.detail ?? 'ログインに失敗しました。');
      } else {
        setErrorMessage('ログイン処理で予期しないエラーが発生しました。');
      }
    }
  };

  const isBusy = isSubmitting || status === 'loading';

  return (
    <main>
      <form className="form-card" onSubmit={handleSubmit(onSubmit)} aria-label="ログインフォーム">
        <h1 className="form-card__title">健康ポイント管理システム</h1>
        <p className="helper-text" style={{ textAlign: 'center', marginBottom: '1.5rem' }}>
          コミュニティポイント（KKP-ID）とパスコードを入力してください。
        </p>

        <div className="form-field">
          <label htmlFor="kkpId">KKP-ID</label>
          <input
            id="kkpId"
            type="text"
            autoComplete="username"
            placeholder="例) KKP-0001"
            {...register('kkpId', { required: 'KKP-ID を入力してください' })}
          />
          {errors.kkpId && <span className="error-text">{errors.kkpId.message}</span>}
        </div>

        <div className="form-field">
          <label htmlFor="password">パスコード</label>
          <input
            id="password"
            type="password"
            autoComplete="current-password"
            {...register('password', { required: 'パスコードを入力してください' })}
          />
          {errors.password && <span className="error-text">{errors.password.message}</span>}
        </div>

        {errorMessage && (
          <div className="error-text" role="alert" style={{ marginBottom: '1rem' }}>
            {errorMessage}
          </div>
        )}

        <button type="submit" className="btn" disabled={isBusy}>
          {isBusy ? '認証中…' : 'ログイン'}
        </button>
      </form>
    </main>
  );
};

export default LoginPage;

