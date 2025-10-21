# 開発TODOリスト（高齢者向け健康ポイントアプリ等）

設計書.md を基にした実装タスク。状況に応じて更新し、完了時は `- [x]` へ変更すること。

## 0. プロジェクト初期設定
- [x] API: `pyproject.toml`（Poetry 1.8）作成、主要ライブラリ（FastAPI 0.110 等）を追加、`.venv` 初期化。
- [x] API: `alembic` 初期設定と `env.py` 調整、マイグレーションリポジトリ作成。
- [x] UI: `package.json`（npm 10、Vite 5 + React 18 テンプレ）生成、ESLint/Prettier 設定。
- [x] 共通: `Taskfile.yml` もしくは `Makefile` で `make start`, `make test` など定義。
- [x] 共通: `.env.example` 作成（JWT_SECRET、CORS_ORIGIN、SMTP_HOST 等）と `.gitignore` 整備。
- [x] ディレクトリ雛形: `backend/app/`（api, services, repositories...）、`frontend/`（src/components 等）追加。

## 1. データベース・モデル
- [x] SQLite `PRAGMA foreign_keys=ON` 初期化処理。
- [x] 主要テーブル作成 (`users`, `user_profiles`, `organizers`, `events`, `event_attendance`, `point_ledger`, `point_exchange_requests`, `step_summaries`, `notifications`, `notification_receipts`, `inquiries`, `survey_definitions`, `survey_responses`, `token_blacklist`, `audit_logs`, `reports`)。
- [x] ビュー／インデックス定義（`point_balances`, `notification_stats`, インデックス最適化）。
- [x] `scripts/bootstrap.py` 実装（ダミーデータ投入、帳票テンプレ構築）。

## 2. APIサーバー実装
- [x] FastAPI エントリポイント (`main.py`)、設定ローディング、CORS。
- [x] 認証: JWT 発行／検証、1ユーザ1トークン制（`token_blacklist` 管理）、`/auth/token` `/auth/logout` `/auth/me`。
- [x] CSV 取込エンドポイント（`/admin/users/import`）、レイアウト検証、結果CSV生成。
- [x] 対象者検索・更新 API、退会処理（`/admin/users`）。
- [x] 開催者管理 API（登録・権限編集）。
- [x] イベント CRUD・公開承認・参加登録・1日1回チェック。
- [x] ポイント管理（任意付与、残高取得、交換申請／承認、失効ジョブ）。
- [x] 歩数スタブ連携（`/steps/sync` + バックグラウンド処理）。
- [x] 通知・アンケート・問い合わせ API。
- [x] 帳票生成 API（対象者通知 PDF、WeasyPrint）。
- [x] ロギング／監査ログ／エラーハンドラ共通化。
- [x] バックグラウンドジョブ (`apscheduler`) 設定（歩数、通知予約、トークン清掃）。

## 3. UIサーバー（React）実装
- [x] アプリ骨格（ルーティング、ProtectedRoute、TanStack Query クライアント）。
- [x] 認証フロー（ログイン画面、トークン保持、24hタイマー、自動ログアウト）。
- [x] ダッシュボード画面（歩数・ポイント・通知サマリ）。
- [x] イベント一覧／詳細／検索／参加UI（参加API接続は今後対応）。
- [x] QRスキャン画面（`@zxing/browser`）＆手入力フォールバック。
- [x] ポイント履歴／交換申請画面（申請API接続は今後対応）。
- [x] 管理画面：対象者CSV取込UI（開催者管理は別タスクで実装）。
- [ ] 管理画面：開催者管理UI。
- [ ] 通知・アンケート作成UI、問い合わせ対応UI（通知一覧表示は実装済）。
- [ ] 共通コンポーネント：アクセシビリティ対応（フォントサイズ変更、色コントラスト）。
- [ ] 国際化基盤（i18next日本語キー登録）、トースト・ダイアログ実装。

## 4. テスト・品質保証
- [ ] API 単体テスト（pytest + sqlite-memory）。
- [ ] API 統合テスト（httpx、JWT認証、権限別ルート）。
- [x] UI ユニット／コンポーネントテスト（Vitest + Testing Library）。
- [ ] E2E テスト（Playwright：ログイン→イベント参加→ポイント確認→交換申請）。
- [ ] バッチテスト（スケジューラのモック、歩数ポイント上限）。
- [ ] アクセシビリティ検証（axe-core、Lighthouseレポート）。
- [ ] CI スクリプト（GitHub Actions など）雛形作成【任意】。

## 5. 運用・保守ドキュメント
- [ ] `docs/operations.md` 作成（起動・停止・バックアップ・ログ確認手順）。
- [ ] バックアップスクリプト（`scripts/backup_db.sh`）作成。
- [ ] 監視用エンドポイント／メトリクス（`/healthz`、ジョブログ出力）確認手順整理。
- [ ] 変更履歴テンプレート整備（設計書・要件定義との連携）。

## 6. レビュー・未確定事項フォロー
- [ ] CSV レイアウト（セグメントタグ、ステータス返却）を関係部門へレビュー依頼。
- [ ] セキュリティポリシー詳細受領後、ログ保存期間や暗号鍵管理を再調整。
- [ ] JWT 秘密鍵の管理手順（検証 → 将来本番）のドラフト作成。
- [ ] 歩数連携・決済スタブが本番仕様確定後に交換可能なアダプタ構造であることをレビュー。

---

更新ルール:
- タスク追加・変更時は本ファイルを更新し、コミット履歴で進捗を追跡。
- セクション単位で完了／保留をまとめ、週次レビューで設計との差異を確認する。
