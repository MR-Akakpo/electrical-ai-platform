import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@fontsource-variable/archivo/wdth.css";
import "./globals.css";
import "./guided.css";
import "./theme.css";
import "./assistant.css";

export const metadata: Metadata = {
  title: "Plateforme ouverte de calcul électrique",
  description: "Câbles, protections, solaire et projets complets : chaque résultat affiche sa formule et sa source.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
