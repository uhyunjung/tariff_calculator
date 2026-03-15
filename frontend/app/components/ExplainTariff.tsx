'use client';

import { useState, useMemo } from 'react';
import {
  getTariffExplanation,
  type AIProvider,
  OPENAI_MODELS,
  GEMINI_MODELS,
} from '../lib/api';

export default function ExplainTariff() {
  const [htsCode, setHtsCode] = useState('');
  const [provider, setProvider] = useState<AIProvider>('openai');
  const [model, setModel] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [explanation, setExplanation] = useState<string | null>(null);

  const modelOptions = useMemo(
    () => (provider === 'gemini' ? GEMINI_MODELS : OPENAI_MODELS),
    [provider]
  );
  const currentModel = model || modelOptions[0];

  const handleExplain = async () => {
    setError(null);
    setExplanation(null);
    if (!htsCode.trim()) {
      setError('Enter an HTS code');
      return;
    }
    setLoading(true);
    try {
      const data = await getTariffExplanation(htsCode.trim(), provider, currentModel);
      setExplanation(data.explanation);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to get explanation');
    } finally {
      setLoading(false);
    }
  };

  const handleProviderChange = (p: AIProvider) => {
    setProvider(p);
    setModel('');
  };

  return (
    <section className="calculator-card">
      <h2 className="section-title">Tariff Explanation</h2>
      <p className="section-desc">Get a plain-language explanation for an HTS code and its duties.</p>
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
      <div className="ai-options">
        <label className="ai-option">
          <span className="ai-option-label">AI provider</span>
          <select
            value={provider}
            onChange={(e) => handleProviderChange(e.target.value as AIProvider)}
            className="input input-sm"
          >
            <option value="openai">OpenAI</option>
            <option value="gemini">Gemini</option>
          </select>
        </label>
        <label className="ai-option">
          <span className="ai-option-label">Model</span>
          <select
            value={currentModel}
            onChange={(e) => setModel(e.target.value)}
            className="input input-sm"
          >
            {modelOptions.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
        </label>
      </div>
      <button
        type="button"
        onClick={handleExplain}
        disabled={loading}
        className="btn-primary"
      >
        {loading ? 'Loading...' : 'Explain'}
      </button>
      {error && <div className="error-msg">{error}</div>}
      {explanation && (
        <div className="result-card">
          <p className="result-explanation">{explanation}</p>
        </div>
      )}
    </section>
  );
}
