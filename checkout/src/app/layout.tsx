import type { Metadata, Viewport } from "next";
import { DM_Sans } from "next/font/google";
import "./globals.css";

const dmSans = DM_Sans({
  subsets: ["latin"],
  display: "swap",
  weight: ["400", "500", "600", "700"],
});

export const metadata: Metadata = {
  title: "TheOpenCapital — Checkout",
  description: "Adquira seu acesso a plataforma TheOpenCapital. Planos com Pix e cartao de credito.",
  icons: { icon: "data:," },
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
    <html lang="pt-BR" className={dmSans.className}>
      <body className="min-h-screen antialiased">
        {children}
      </body>
    </html>
  );
}
