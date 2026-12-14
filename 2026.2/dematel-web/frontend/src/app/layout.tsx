import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "DEMATEL Web — Análise Multicritério Clássica e Hierárquica",
  description:
    "Aplicação web para análise de decisão multicritério com DEMATEL clássico (Si et al., 2018) e hierárquico (Du & Li, 2021).",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-BR">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
