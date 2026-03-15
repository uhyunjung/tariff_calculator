'use client';

import { useState } from 'react';
import { calculateTariff, API_BASE } from '../lib/api';

export default function TariffCalculator() {
  const [htsCode, setHtsCode] = useState('');
  const [valueUsd, setValueUsd] = useState('');
  const [additionalPct, setAdditionalPct] = useState('');
  const [country, setCountry] = useState('CN');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Awaited<ReturnType<typeof calculateTariff>> | null>(null);

  const handleCalculate = async () => {
    setError(null);
    setResult(null);
    const val = parseFloat(valueUsd);
    if (!htsCode.trim()) {
      setError('HTS code is required');
      return;
    }
    if (isNaN(val) || val <= 0) {
      setError('Enter a valid value (USD)');
      return;
    }
    setLoading(true);
    try {
      const data = await calculateTariff({
        hts_code: htsCode.trim(),
        value_usd: val,
        country,
        additional_tariff_pct: additionalPct ? parseFloat(additionalPct) : undefined,
      });
      setResult(data);
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Calculation failed';
      setError(msg === 'Failed to fetch'
        ? `Failed to fetch data from: ${API_BASE}`
        : msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="calculator-card">
      <h2 className="section-title">Tariff Simulator</h2>
      <p className="section-desc">Enter HTS code and value to see duty and additional tariff.</p>

      <div className="form-grid">
        <label className="label">
          HTS Code
          <input
            type="text"
            placeholder="e.g. 8708.29.51.60"
            value={htsCode}
            onChange={(e) => setHtsCode(e.target.value)}
            className="input"
          />
        </label>
        <label className="label">
          Value (USD)
          <input
            type="number"
            placeholder="10000"
            min="0"
            step="0.01"
            value={valueUsd}
            onChange={(e) => setValueUsd(e.target.value)}
            className="input"
          />
        </label>
        <label className="label">
          Country of Origin
          <select value={country} onChange={(e) => setCountry(e.target.value)} className="input">
            <option value="CN">China (CN)</option>
            <option value="VN">Vietnam (VN)</option>
            <option value="MX">Mexico (MX)</option>
            <option value="IN">India (IN)</option>
            <option value="DE">Germany (DE)</option>
            <option value="KR">Korea (KR)</option>
            <option value="JP">Japan (JP)</option>
            <option value="OTHER">Other</option>
          </select>
        </label>
        <label className="label">
          Additional tariff (%)
          <input
            type="number"
            placeholder="0"
            min="0"
            max="100"
            step="0.1"
            value={additionalPct}
            onChange={(e) => setAdditionalPct(e.target.value)}
            className="input"
          />
        </label>
      </div>

      <button
        type="button"
        onClick={handleCalculate}
        disabled={loading}
        className="btn-primary"
      >
        {loading ? 'Calculating...' : 'Calculate'}
      </button>

      {error && <div className="error-msg">{error}</div>}

      {result && (
        <div className="result-card">
          <h3>Result</h3>
          {result.description && <p className="result-desc">{result.description}</p>}
          <div className="result-rows">
            <div className="result-row">
              <span>Base duty rate</span>
              <span>{result.base_rate}%</span>
            </div>
            <div className="result-row">
              <span>Base duty amount</span>
              <span>${result.duty_amount.toFixed(2)}</span>
            </div>
            {(result.additional_rate ?? 0) > 0 && (
              <>
                <div className="result-row">
                  <span>Additional tariff rate</span>
                  <span>{result.additional_rate}%</span>
                </div>
                <div className="result-row">
                  <span>Additional duty amount</span>
                  <span>${result.additional_duty_amount.toFixed(2)}</span>
                </div>
              </>
            )}
            <div className="result-row total">
              <span>Total duty</span>
              <span>${result.total_duty.toFixed(2)}</span>
            </div>
          </div>
          {result.explanation && (
            <p className="result-explanation">{result.explanation}</p>
          )}
        </div>
      )}
    </section>
  );
}
