import { BrowserMultiFormatReader, type IScannerControls } from '@zxing/browser';
import { useEffect, useRef, useState } from 'react';

const QrScanPage = () => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const controlsRef = useRef<IScannerControls | null>(null);
  const [scanResult, setScanResult] = useState<string | null>(null);
  const [scanError, setScanError] = useState<string | null>(null);
  const [manualCode, setManualCode] = useState('');

  useEffect(() => {
    if (typeof window === 'undefined') {
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setScanError('カメラデバイスが利用できません。手入力をご利用ください。');
      return;
    }

    let isMounted = true;
    const reader = new BrowserMultiFormatReader();

    const setupCamera = async () => {
      try {
        const devices = await BrowserMultiFormatReader.listVideoInputDevices();
        const deviceId = devices[0]?.deviceId;
        if (!deviceId) {
          if (isMounted) {
            setScanError('利用可能なカメラが見つかりませんでした。手入力をご利用ください。');
          }
          return;
        }
        if (isMounted) {
          setScanError('読み取り中です。QRコードをカメラにかざしてください。');
        }
        await reader.decodeFromVideoDevice(deviceId, videoRef.current ?? undefined, (result, error, controls) => {
          controlsRef.current = controls;
          if (!isMounted) {
            controls.stop();
            return;
          }
          if (result) {
            setScanResult(result.getText());
            setScanError(null);
            controls.stop();
          }
          if (error) {
            const isIgnorable = error instanceof Error && error.name === 'NotFoundException';
            if (!isIgnorable) {
              setScanError('QRコードを読み取れませんでした。カメラ位置を調整してください。');
            }
          }
        });
      } catch (error) {
        console.warn('Failed to initialise camera for QR reader.', error);
        if (isMounted) {
          setScanError('カメラの初期化に失敗しました。手入力に切り替えてください。');
        }
      }
    };

    void setupCamera();

    return () => {
      isMounted = false;
      controlsRef.current?.stop();
      BrowserMultiFormatReader.releaseAllStreams();
    };
  }, []);

  return (
    <div className="stack">
      <header>
        <h1 style={{ marginBottom: '0.25rem' }}>QRチェックイン</h1>
        <p className="helper-text">
          イベント会場のQRコードを読み取るとポイントが付与されます。読み取れない場合は受付番号を手入力してください。
        </p>
      </header>

      <section className="card" style={{ display: 'grid', gap: '1rem' }}>
        <div style={{ display: 'grid', gap: '0.5rem' }}>
          <label htmlFor="qr-video" style={{ fontWeight: 700 }}>
            カメラ読み取り
          </label>
          <video
            id="qr-video"
            ref={videoRef}
            style={{ width: '100%', maxWidth: '420px', borderRadius: '12px', border: '1px solid #d1d5db' }}
            muted
            autoPlay
            playsInline
          />
          {scanResult && (
            <div className="status-badge status-badge--success" role="status">
              読み取り成功: {scanResult}
            </div>
          )}
          {scanError && <div className="error-text">{scanError}</div>}
        </div>

        <div className="form-field" style={{ marginBottom: 0 }}>
          <label htmlFor="manualCode">受付番号（手入力）</label>
          <input
            id="manualCode"
            type="text"
            value={manualCode}
            onChange={(event) => setManualCode(event.target.value)}
            placeholder="例）EVT-20240508-001"
            autoComplete="off"
          />
          <button type="button" className="btn" style={{ width: 'fit-content' }} disabled={!manualCode.trim()}>
            受付番号を送信
          </button>
        </div>
      </section>
    </div>
  );
};

export default QrScanPage;
