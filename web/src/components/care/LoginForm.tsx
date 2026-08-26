"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { apiJson } from "@/lib/care";

export function LoginForm() {
  const router = useRouter();
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true); setErr("");
    try {
      await apiJson("/api/auth/login", { method: "POST", body: JSON.stringify({ phone, password }) });
      router.replace("/");
      router.refresh();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "로그인하지 못했습니다.");
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} className="mx-auto max-w-sm space-y-4 py-8">
      <h1 className="text-[30px] font-black">로그인</h1>
      <p className="text-[16px] text-slate-600">가입할 때 넣은 휴대폰 번호로 들어옵니다.</p>

      <label className="block text-[15px] font-semibold">
        휴대폰 번호
        <input value={phone} onChange={(e) => setPhone(e.target.value)} inputMode="numeric" autoComplete="username"
               placeholder="01012345678"
               className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-3.5 text-[17px] font-normal outline-none focus:border-emerald-600" />
      </label>

      <label className="block text-[15px] font-semibold">
        비밀번호
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password"
               className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-3.5 text-[17px] font-normal outline-none focus:border-emerald-600" />
      </label>

      {err && <p className="rounded-xl bg-red-50 px-3.5 py-2.5 text-[15px] text-red-700">{err}</p>}

      <button disabled={busy} className="w-full rounded-2xl bg-emerald-700 py-4 text-[19px] font-bold text-white disabled:opacity-60">
        {busy ? "들어가는 중…" : "로그인"}
      </button>

      <p className="pt-2 text-center text-[15px] text-slate-600">
        아직 회원이 아니신가요 <Link href="/signup" className="font-bold text-emerald-700">가입하기</Link>
      </p>
    </form>
  );
}
