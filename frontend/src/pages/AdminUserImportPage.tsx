import { useMutation } from '@tanstack/react-query';
import { ChangeEvent, useMemo, useState } from 'react';
import LoadingScreen from '../components/LoadingScreen';
import { importUsersCsv, type UserImportSummary } from '../features/admin/api';

type CsvPreview = {
  headers: string[];
  rows: string[][];
  totalRows: number;
  hasMore: boolean;
};

const parseCsvLine = (line: string): string[] => {
  const cells: string[] = [];
  let current = '';
  let inQuotes = false;

  for (let i = 0; i < line.length; i += 1) {
    const char = line[i];
    if (inQuotes) {
      if (char === '"') {
        if (line[i + 1] === '"') {
          current += '"';
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        current += char;
      }
    } else if (char === '"') {
      inQuotes = true;
    } else if (char === ',') {
      cells.push(current);
      current = '';
    } else {
      current += char;
    }
  }
  cells.push(current);
  return cells;
};

const buildCsvPreview = (csv: string, maxRows = 20): CsvPreview | null => {
  const lines = csv
    .split(/\r?\n/)
    .map((line) => line.trimEnd())
    .filter((line) => line.length > 0);

  if (lines.length === 0) {
    return null;
  }

  const headers = parseCsvLine(lines[0]);
  const rows: string[][] = [];
  for (const line of lines.slice(1)) {
    rows.push(parseCsvLine(line));
    if (rows.length >= maxRows) {
      break;
    }
  }

  return {
    headers,
    rows,
    totalRows: Math.max(lines.length - 1, 0),
    hasMore: lines.length - 1 > rows.length,
  };
};

const AdminUserImportPage = () => {
  const [lastSummary, setLastSummary] = useState<UserImportSummary | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: importUsersCsv,
    onSuccess: (summary) => {
      setLastSummary(summary);
      setErrorMessage(null);
    },
    onError: (error: unknown) => {
      if (error instanceof Error) {
        setErrorMessage(error.message);
      } else {
        setErrorMessage('CSV の取込に失敗しました。');
      }
    },
  });

  const handleFileChange = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    await mutation.mutateAsync(file);
  };

  const handleDownload = () => {
    if (!lastSummary) return;
    const blob = new Blob([lastSummary.results_csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'import_results.csv';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const preview = useMemo(() => {
    if (!lastSummary?.results_csv) {
      return null;
    }
    return buildCsvPreview(lastSummary.results_csv);
  }, [lastSummary]);

  return (
    <div className="stack">
      <header>
        <h1 style={{ marginBottom: '0.25rem' }}>対象者CSV取込</h1>
        <p className="helper-text">
          CSV をアップロードすると、対象者情報を一括更新します。結果はCSVダウンロードで確認できます。
        </p>
      </header>

      <section className="card">
        <div className="form-field" style={{ marginBottom: '1.5rem' }}>
          <label htmlFor="csvUpload">CSVファイルを選択</label>
          <input
            id="csvUpload"
            type="file"
            accept=".csv,text/csv"
            onChange={handleFileChange}
            disabled={mutation.isPending}
          />
          <p className="helper-text">サンプル形式は `scripts/data/sample_users.csv` を参照してください。</p>
        </div>

        {mutation.isPending && <LoadingScreen />}

        {errorMessage && (
          <div className="error-text" role="alert">
            {errorMessage}
          </div>
        )}

        {lastSummary && !mutation.isPending && (
          <div className="stack">
            <h2>取込結果</h2>
            <ul>
              <li>総件数: {lastSummary.total}</li>
              <li>新規登録: {lastSummary.created}</li>
              <li>更新: {lastSummary.updated}</li>
              <li>エラー: {lastSummary.failed}</li>
            </ul>
            <button type="button" className="btn" onClick={handleDownload}>
              詳細CSVをダウンロード
            </button>
            {preview && (
              <section className="stack" style={{ marginTop: '1.5rem' }}>
                <h3>取込データ プレビュー</h3>
                <p className="helper-text">
                  先頭 {preview.rows.length} 件を表示しています（全 {preview.totalRows} 件）。
                  {preview.hasMore ? ' 詳細はダウンロードしたCSVを参照してください。' : ''}
                </p>
                <div style={{ overflowX: 'auto' }}>
                  <table className="table">
                    <thead>
                      <tr>
                        {preview.headers.map((header, index) => (
                          <th key={index} scope="col">
                            {header || `列${index + 1}`}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {preview.rows.length === 0 ? (
                        <tr>
                          <td colSpan={preview.headers.length}>
                            <p className="helper-text" style={{ margin: 0 }}>
                              プレビュー可能な行がありません。
                            </p>
                          </td>
                        </tr>
                      ) : (
                        preview.rows.map((row, rowIndex) => (
                          <tr key={rowIndex}>
                            {preview.headers.map((_, colIndex) => (
                              <td key={colIndex}>{row[colIndex] ?? ''}</td>
                            ))}
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </section>
            )}
          </div>
        )}
      </section>
    </div>
  );
};

export default AdminUserImportPage;
