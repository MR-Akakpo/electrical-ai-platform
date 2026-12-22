import type { Metadata } from "next";
import type { ReactNode } from "react";
import { APP_NAME } from "@/i18n/brand";
import "@fontsource-variable/archivo/wdth.css";
import "./globals.css";
import "./guided.css";
import "./theme.css";
import "./assistant.css";

export const metadata: Metadata = {
  title: `${APP_NAME} : calcul et conception électriques`,
  description: "Câbles, protections, solaire et projets complets : chaque résultat affiche sa formule et sa source.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
