'use client';

import { useState } from 'react';
import TariffCalculator from './TariffCalculator';
import HTSRecommender from './HTSRecommender';
import ExplainTariff from './ExplainTariff';
import HTSRatesView from './HTSRatesView';

type Tab = 'calculator' | 'recommend' | 'explain' | 'usitc-rates';

export default function HomeClient() {
  const [tab, setTab] = useState<Tab>('calculator');

  return (
    <main className="main">
      <header className="header">
        <h1 className="logo">Tariff Calculator</h1>
        <p className="tagline">US import duty, additional tariffs & customs estimate</p>
      </header>

      <nav className="tabs">
        <button
          type="button"
          className={`tab ${tab === 'calculator' ? 'active' : ''}`}
          onClick={() => setTab('calculator')}
        >
          Calculator
        </button>
        <button
          type="button"
          className={`tab ${tab === 'usitc-rates' ? 'active' : ''}`}
          onClick={() => setTab('usitc-rates')}
        >
          USITC Rates
        </button>
        <button
          type="button"
          className={`tab ${tab === 'recommend' ? 'active' : ''}`}
          onClick={() => setTab('recommend')}
        >
          HTS Recommendation
        </button>
        <button
          type="button"
          className={`tab ${tab === 'explain' ? 'active' : ''}`}
          onClick={() => setTab('explain')}
        >
          Explain Tariff
        </button>
      </nav>

      <div className="content">
        {tab === 'calculator' && <TariffCalculator />}
        {tab === 'usitc-rates' && <HTSRatesView />}
        {tab === 'recommend' && <HTSRecommender />}
        {tab === 'explain' && <ExplainTariff />}
      </div>

      <footer className="footer">
        <p>For reference only. Verify with your customs broker or the official HTS site.</p>
        <a href="https://hts.usitc.gov/" target="_blank" rel="noopener noreferrer" className="footer-link">
          HTS Search (USITC)
        </a>
      </footer>
    </main>
  );
}
