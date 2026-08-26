import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { currentMember } from "@/server/auth";
import { all, Guardian, one, Report } from "@/server/db";
import { fullAddress } from "@/server/dispatch";
import { ReportActions } from "@/components/care/ReportActions";
import { fmtDate } from "@/lib/care";

export default async function ReportPage({ params }: { params: Promise<{ id: string }> }) {
  const m = await currentMember();
  if (!m) redirect("/login");
  const { id } = await params;
  const r = one<Report>("SELECT * FROM reports WHERE id=? AND member=?", id, m.id);
  if (!r) notFound();

  return (
    <div className="space-y-4 py-4">
      <div className="px-1">
        <p className="text-[15px] font-semibold text-red-700">{r.mode === "auto" ? "자동으로 만들어진 신고서" : "직접 만든 신고서"}</p>
        <h1 className="mt-1 text-[28px] font-black">신고 내용</h1>
        <p className="mt-1 text-[15px] text-slate-600">{fmtDate(r.t)}</p>
      </div>

      <ReportActions
        text={r.body}
        address={fullAddress(m)}
        health={m.health}
        guardians={all<Guardian>("SELECT * FROM guardians WHERE member=?", m.id).filter((g) => g.phone).map((g) => ({ name: g.name || "보호자", phone: g.phone }))}
      />

      <section className="rounded-2xl border-2 border-slate-300 bg-white p-5">
        <pre className="whitespace-pre-wrap break-words font-sans text-[18px] leading-[1.9] text-slate-900">{r.body}</pre>
      </section>

      <section className="rounded-2xl bg-slate-100 p-5 text-[14.5px] leading-relaxed text-slate-700">
        <h2 className="text-[16px] font-bold text-slate-900">119 신고는 사람이 눌러야 합니다</h2>
        <p className="mt-1.5">
          소방청 접수 시스템은 승인된 기관만 연결할 수 있어서, 이 서비스가 대신 전화를 걸 수는 없습니다.
          대신 필요한 내용을 위처럼 미리 다 채워 두었습니다. 전화가 연결되면 그대로 읽어 주시면 됩니다.
        </p>
        <p className="mt-2">
          보호자에게는 같은 내용이 이미 알림으로 갔습니다. 지자체 응급안전안심서비스처럼 접수 창구가 연결되면
          그쪽으로도 자동 전달됩니다.
        </p>
      </section>

      <Link href="/" className="block rounded-2xl bg-slate-200 py-3.5 text-center text-[17px] font-bold text-slate-700">
        홈으로
      </Link>
    </div>
  );
}
