import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "VidAI",
  description: "Upload a video, approve a summary, then ask questions with timestamps.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="app-shell">
          <header className="topbar">
            <Link href="/" className="brand">
              VidAI
            </Link>
            <p className="topbar-copy">Search a video by what was said and what was shown.</p>
          </header>
          {children}
          <footer className="site-footer">
            <p>VidAI. Upload a video, review the summary, then ask with timestamps.</p>
          </footer>
        </div>
      </body>
    </html>
  );
}
