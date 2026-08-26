"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useCare } from "@/lib/careContext";
import { STATUS_KO } from "@/lib/care";

const TABS = [
  { href: "/", label: "홈", icon: HomeIcon },
  { href: "/history", label: "기록", icon: ListIcon },
  { href: "/account", label: "내 정보", icon: UserIcon },
];

export function CareNav({ signedIn, name }: { signedIn: boolean; name: string }) {
  const path = usePathname();
  const router = useRouter();
  const { status, live } = useCare();

  const logout = async () => {
    await fetch("/api/auth/logout", { method: "POST" });
    router.replace("/login");
    router.refresh();
  };

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex w-full max-w-3xl items-center gap-3 px-4 py-3">
          <Link href="/" className="flex items-center gap-2 font-bold tracking-tight">
            <span className="grid h-8 w-8 place-items-center rounded-lg bg-emerald-700 text-sm text-white">GS</span>
            <span className="text-[17px]">GroundingSense</span>
          </Link>
          {signedIn && (
            <span className={`ml-auto inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[13px] font-semibold ${
              status === "fall_risk" ? "bg-red-100 text-red-700"
              : status === "active" ? "bg-emerald-100 text-emerald-800"
              : status === "away" ? "bg-slate-200 text-slate-700"
              : "bg-amber-100 text-amber-800"}`}>
              <span className={`h-2 w-2 rounded-full ${live?.online ? "bg-current" : "bg-current opacity-40"}`} />
              {STATUS_KO[status]}
            </span>
          )}
          {signedIn ? (
            <button onClick={logout} className="hidden text-[14px] text-slate-500 hover:text-slate-800 md:block">
              {name} 님 · 로그아웃
            </button>
          ) : (
            <Link href="/login" className="ml-auto text-[15px] font-semibold text-emerald-700">로그인</Link>
          )}
        </div>
      </header>

      {signedIn && (
        <nav className="fixed inset-x-0 bottom-0 z-20 border-t border-slate-200 bg-white/95 pb-[env(safe-area-inset-bottom)] backdrop-blur md:hidden">
          <div className="mx-auto flex max-w-3xl">
            {TABS.map((t) => {
              const on = path === t.href;
              return (
                <Link key={t.href} href={t.href}
                  className={`flex flex-1 flex-col items-center gap-0.5 py-2.5 text-[12px] font-semibold ${on ? "text-emerald-700" : "text-slate-500"}`}>
                  <t.icon on={on} />
                  {t.label}
                </Link>
              );
            })}
          </div>
        </nav>
      )}

      {signedIn && (
        <div className="mx-auto hidden w-full max-w-3xl gap-1 px-4 pt-3 md:flex">
          {TABS.map((t) => (
            <Link key={t.href} href={t.href}
              className={`rounded-lg px-3 py-1.5 text-[15px] font-semibold ${path === t.href ? "bg-emerald-700 text-white" : "text-slate-600 hover:bg-slate-200"}`}>
              {t.label}
            </Link>
          ))}
        </div>
      )}
    </>
  );
}

function HomeIcon({ on }: { on: boolean }) {
  return <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={on ? 2.4 : 2} strokeLinecap="round" strokeLinejoin="round"><path d="M3 10.5 12 3l9 7.5" /><path d="M5 9.5V21h14V9.5" /></svg>;
}
function ListIcon({ on }: { on: boolean }) {
  return <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={on ? 2.4 : 2} strokeLinecap="round"><path d="M4 7h16M4 12h16M4 17h10" /></svg>;
}
function UserIcon({ on }: { on: boolean }) {
  return <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={on ? 2.4 : 2} strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="8" r="3.6" /><path d="M4.5 20c1.4-3.6 4.2-5.4 7.5-5.4s6.1 1.8 7.5 5.4" /></svg>;
}
