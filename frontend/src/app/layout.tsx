import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "RAKSHAK — Mission Control",
  description: "Multi-Robot Trust Validation & Autonomy Scoring Platform",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased font-display overflow-x-hidden">
        {children}
      </body>
    </html>
  );
}
