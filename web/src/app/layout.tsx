import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "GroundingSense",
  description: "Wi-Fi CSI + mmWave 비접촉 생활·건강 모니터링 대시보드",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko" className="h-full antialiased">
      <body className="min-h-full bg-slate-950 text-slate-100">
        <nav className="sticky top-0 z-10 border-b border-slate-800 bg-slate-950/90 backdrop-blur">
          <div className="mx-auto flex max-w-7xl items-center gap-6 px-4 py-3 text-sm">
            <Link href="/" className="font-bold tracking-tight">Grounding<span className="text-sky-400">Sense</span></Link>
            <Link href="/" className="text-slate-300 hover:text-white">대시보드</Link>
            <Link href="/collect" className="text-slate-300 hover:text-white">데이터 수집</Link>
            <Link href="/present" className="text-slate-300 hover:text-white">발표 모드</Link>
            <span className="ml-auto text-xs text-slate-500">PKNU Physical AI · Team Grounding</span>
          </div>
        </nav>
        <main className="mx-auto max-w-7xl px-4 py-6">{children}</main>
      </body>
    </html>
  );
}
