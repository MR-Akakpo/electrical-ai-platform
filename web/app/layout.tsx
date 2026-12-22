import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import "./guided.css";

export const metadata: Metadata = {
  title: "Open electrical design platform",
  description: "IEC core with pluggable national standards. Every result cites its source.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
