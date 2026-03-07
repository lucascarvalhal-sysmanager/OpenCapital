import type { Metadata } from "next";
import { AuthBootstrap } from "../components/auth-bootstrap";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Finance App",
  description: "Base frontend setup"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>
        <AuthBootstrap />
        {children}
      </body>
    </html>
  );
}
