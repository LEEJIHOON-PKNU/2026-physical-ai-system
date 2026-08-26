import Link from "next/link";

/**
 * 엔지니어용 화면(시스템 점검 · 데이터 수집)의 껍데기.
 * 케어 화면은 밝은 바탕이라, 예전 어두운 대시보드는 이 안에서만 어둡게 둔다.
 */
export function ToolsShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <nav className="sticky top-0 z-10 border-b border-slate-800 bg-slate-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center gap-6 px-4 py-3 text-sm">
          <Link href="/" className="font-bold tracking-tight">Grounding<span className="text-sky-400">Sense</span></Link>
          <Link href="/" className="text-slate-300 hover:text-white">케어 화면</Link>
          <Link href="/system" className="text-slate-300 hover:text-white">시스템</Link>
          <Link href="/collect" className="text-slate-300 hover:text-white">데이터 수집</Link>
          <span className="ml-auto text-xs text-slate-500">PKNU Physical AI · Team Grounding</span>
        </div>
      </nav>
      <main className="mx-auto max-w-7xl px-4 py-6">{children}</main>
    </div>
  );
}
