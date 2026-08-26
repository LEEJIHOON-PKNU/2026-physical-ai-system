import Link from "next/link";

/** 로그인하지 않은 사람이 보는 첫 화면. 무엇을 하는 서비스인지만 짧게 말한다. */
export function Landing() {
  return (
    <div className="space-y-8 py-6">
      <section className="rounded-3xl bg-gradient-to-b from-emerald-600 to-emerald-800 p-7 text-white shadow-lg">
        <p className="text-[15px] font-semibold opacity-90">비접촉 돌봄</p>
        <h1 className="mt-2 text-[38px] font-black leading-tight tracking-tight">
          카메라 없이<br />혼자 계신 집을 지킵니다
        </h1>
        <p className="mt-3 text-[17px] leading-relaxed opacity-95">
          Wi-Fi 신호의 흔들림과 레이더로 집 안의 움직임을 읽습니다.
          쓰러진 것으로 보이면 잠금화면까지 경보가 가고, 확인이 없으면 주소가 담긴 신고서를 자동으로 만듭니다.
        </p>
        <div className="mt-6 grid gap-2.5">
          <Link href="/signup" className="grid place-items-center rounded-2xl bg-white py-4 text-[19px] font-bold text-emerald-800">
            시작하기
          </Link>
          <Link href="/login" className="grid place-items-center rounded-2xl border-2 border-white/60 py-3.5 text-[17px] font-bold">
            이미 가입했습니다
          </Link>
        </div>
      </section>

      <section className="grid gap-3">
        <Feature title="세 가지만 보입니다"
                 body="활동 중, 부재 중, 낙상 위험. 무엇을 하고 있었는지는 남기지 않습니다. 지켜보는 사람도 그 이상은 볼 수 없습니다." />
        <Feature title="앱을 닫아도 옵니다"
                 body="낙상이 감지되면 사이트 화면과 잠금화면에 동시에 경보가 뜹니다. 소리와 진동으로 깨웁니다." />
        <Feature title="주소까지 같이 신고합니다"
                 body="가입할 때 넣은 주소와 연락처, 보호자 번호가 신고서에 자동으로 들어갑니다. 그대로 읽어 주기만 하면 됩니다." />
        <Feature title="입지 않아도 됩니다"
                 body="목걸이도 팔찌도 충전도 없습니다. 방에 놓아 둔 센서가 알아서 봅니다." />
      </section>

      <p className="text-center text-[14px] text-slate-500">
        부경대학교 Physical AI · Team Grounding
        <br />
        <Link href="/present" className="font-semibold text-emerald-700">발표 자료 보기</Link>
      </p>
    </div>
  );
}

function Feature({ title, body }: { title: string; body: string }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5">
      <h2 className="text-[19px] font-bold">{title}</h2>
      <p className="mt-1.5 text-[16px] leading-relaxed text-slate-600">{body}</p>
    </div>
  );
}
