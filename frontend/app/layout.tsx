import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: "IsoMTO — Isometric Drawing to MTO Generator",
  description:
    "Upload a piping isometric drawing and automatically generate a structured Material Take-Off (MTO) using Google Gemini Vision AI.",
  keywords: ["MTO", "piping", "isometric", "material take-off", "engineering", "AI"],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="bg-slate-950 text-slate-100 antialiased min-h-screen">
        {/* Ambient background glows */}
        <div className="fixed inset-0 overflow-hidden pointer-events-none">
          <div className="absolute -top-40 -left-40 w-96 h-96 bg-blue-600/10 rounded-full blur-3xl" />
          <div className="absolute top-1/2 -right-40 w-80 h-80 bg-violet-600/8 rounded-full blur-3xl" />
          <div className="absolute bottom-0 left-1/3 w-64 h-64 bg-cyan-600/6 rounded-full blur-3xl" />
        </div>

        <div className="relative z-10">
          {/* Navigation */}
          <nav className="border-b border-slate-800/60 backdrop-blur-sm bg-slate-950/80 sticky top-0 z-50">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-14 flex items-center justify-between">
              <a href="/" className="flex items-center gap-2 group">
                <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-blue-500 to-cyan-400 flex items-center justify-center text-white text-xs font-bold shadow-lg shadow-blue-500/25 group-hover:shadow-blue-500/40 transition-shadow">
                  Σ
                </div>
                <span className="font-semibold text-sm tracking-tight">
                  Iso<span className="text-blue-400">MTO</span>
                </span>
              </a>
              <div className="flex items-center gap-4 text-xs text-slate-500">
                <a
                  href="http://localhost:8000/docs"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="hover:text-slate-300 transition-colors"
                >
                  API Docs ↗
                </a>
              </div>
            </div>
          </nav>

          {/* Main content */}
          <main>{children}</main>
        </div>
      </body>
    </html>
  );
}
