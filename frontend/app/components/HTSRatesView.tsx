'use client';

import { useState } from 'react';
import { getHtsRates } from '../lib/api';

export default function HTSRatesView() {
  const [code, setCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [json, setJson] = useState<string | null>(null);

  const handleFetch = async () => {
    setError(null);
    setJson(null);
    if (!code.trim()) {
      setError('Enter a code (digits only, e.g. 8708295160)');
      return;
    }
    setLoading(true);
    try {
      const data = await getHtsRates(code.trim());
      setJson(JSON.stringify(data, null, 2));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to fetch USITC getRates');
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="calculator-card">
      <h2 className="section-title">USITC getRates (raw JSON)</h2>
      <p className="section-desc">
        Enter a code (digits only). Backend calls hts.usitc.gov getRates with htsno (e.g. 8708.29.51.60) and keyword, and returns the JSON as-is.
      </p>
      <label className="label">
        Code
        <input
          type="text"
          placeholder="e.g. 8708295160"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          className="input"
          onKeyDown={(e) => e.key === 'Enter' && handleFetch()}
        />
      </label>
      <button
        type="button"
        onClick={handleFetch}
        disabled={loading}
        className="btn-primary"
      >
        {loading ? 'Loading…' : 'Fetch getRates JSON'}
      </button>
      {error && <div className="error-msg">{error}</div>}
      {json != null && (
        <pre className="json-block" style={{ marginTop: '1rem', textAlign: 'left', overflow: 'auto', maxHeight: '60vh', padding: '1rem', background: '#1e1e1e', color: '#d4d4d4', borderRadius: '6px', fontSize: '13px' }}>
          <code>{json}</code>
        </pre>
      )}
    </section>
  );
}
