import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Tariff Calculator | US Import Duty & Tax',
  description: 'Calculate US import duties, additional tariffs, and total customs fees by HTS code.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
