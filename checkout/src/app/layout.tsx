import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "TheOpenCapital — Checkout",
  description: "Adquira seu acesso a plataforma TheOpenCapital. Planos com Pix e cartao de credito.",
  openGraph: {
    title: "TheOpenCapital — Checkout",
    description: "Adquira seu acesso a plataforma TheOpenCapital.",
    type: "website",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR" className={inter.className}>
      <body className="min-h-screen bg-background text-foreground antialiased">
        {children}
      </body>
    </html>
  );
}
