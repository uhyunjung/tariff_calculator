'use client';

import { useState, useMemo } from 'react';
import {
  recommendHTS,
  type AIProvider,
  OPENAI_MODELS,
  GEMINI_MODELS,
} from '../lib/api';

export default function HTSRecommender() {
  const [description, setDescription] = useState('');
  const [provider, setProvider] = useState<AIProvider>('openai');
  const [model, setModel] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Awaited<ReturnType<typeof recommendHTS>> | null>(null);

  const modelOptions = useMemo(
    () => (provider === 'gemini' ? GEMINI_MODELS : OPENAI_MODELS),
    [provider]
  );
  const currentModel = model || modelOptions[0];

  const handleRecommend = async () => {
    setError(null);
    setResult(null);
    if (!description.trim()) {
      setError('Describe your product');
      return;
    }
    setLoading(true);
    try {
      const data = await recommendHTS(description.trim(), provider, currentModel);
      setResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Recommendation failed');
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
      <h2 className="section-title">HTS Recommendation</h2>
      <p className="section-desc">Describe your product and get suggested HTS codes.</p>
      <label className="label full">
        Product description
        <textarea
          placeholder="e.g. Electric bicycle, lithium battery, max speed 25 mph"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          className="input textarea"
          rows={3}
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
        onClick={handleRecommend}
        disabled={loading}
        className="btn-primary"
      >
        {loading ? 'Searching...' : 'Get HTS suggestions'}
      </button>
      {error && <div className="error-msg">{error}</div>}
      {result && (
        <div className="result-card">
          <p className="result-explanation">{result.explanation}</p>
          <ul className="hts-list">
            {result.hts_codes.map((item, i) => (
              <li key={i}>
                <strong>{item.code}</strong> — {item.description}
                {item.confidence != null && (
                  <span className="confidence"> {(item.confidence * 100).toFixed(0)}% match</span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
