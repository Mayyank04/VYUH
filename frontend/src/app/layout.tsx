import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import { AuthProvider } from "@/context/AuthContext";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "VYUH — Threat Intelligence & Protection Platform",
  description:
    "Unified Digital Threat Intelligence & Protection Platform. See the threat. Connect the evidence. Protect the next victim.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${jetbrainsMono.variable} dark`}>
      <body className="min-h-screen bg-vyuh-canvas text-vyuh-text-primary font-sans antialiased selection:bg-vyuh-accent/30 selection:text-vyuh-text-primary">
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
