import Link from "next/link";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "GroundingSense 발표 자료",
  description: "카메라 없이 집 안의 상태를 보는 비접촉 돌봄 센서. 발표 화면과 PDF 백업본",
};

const PDF = "/present/GroundingSense-deck.pdf";

/** 발표 자료를 두 가지로 내보낸다. 화면으로 넘겨 보는 쪽과, 내려받아 두는 쪽. */
export default function PresentHome() {
  return (
    <div className="mx-auto max-w-3xl px-5 py-14">
      <p className="text-sm font-semibold tracking-widest text-sky-700">TEAM GROUNDING</p>
      <h1 className="mt-3 text-4xl font-extrabold leading-tight text-slate-900 sm:text-5xl">
        카메라 없는<br />비접촉 돌봄 센서
      </h1>
      <p className="mt-4 text-lg leading-relaxed text-slate-600">
        Wi-Fi 신호의 흔들림과 24 GHz 레이더로 사람이 걷는지, 앉았는지, 쓰러졌는지 가려냅니다.
        발표에 쓴 자료를 아래 두 가지로 볼 수 있습니다.
      </p>

      <div className="mt-10 grid gap-4 sm:grid-cols-2">
        <Link href="/deck"
              className="group rounded-3xl border border-sky-200 bg-white p-7 transition hover:border-sky-400 hover:shadow-lg">
          <span className="inline-flex rounded-full bg-sky-100 px-3 py-1 text-[13px] font-semibold text-sky-800">웹에서 보기</span>
          <h2 className="mt-4 text-2xl font-bold text-slate-900">발표 화면 그대로</h2>
          <p className="mt-2 text-[15px] leading-relaxed text-slate-600">
            14장을 화살표로 넘깁니다. 노드를 조립하는 영상, 앱이 도는 영상, 실제 시험 영상이 그대로 재생됩니다.
            빈 곳을 눌러도 넘어가고, F 를 누르면 전체 화면이 됩니다.
          </p>
          <p className="mt-4 text-[15px] font-semibold text-sky-700 group-hover:underline">열기</p>
        </Link>

        <a href={PDF}
           className="group rounded-3xl border border-slate-200 bg-white p-7 transition hover:border-slate-400 hover:shadow-lg">
          <span className="inline-flex rounded-full bg-slate-100 px-3 py-1 text-[13px] font-semibold text-slate-700">PDF 로 보기</span>
          <h2 className="mt-4 text-2xl font-bold text-slate-900">27쪽 백업본</h2>
          <p className="mt-2 text-[15px] leading-relaxed text-slate-600">
            발표 화면을 한 단계씩 그대로 찍어 둔 파일입니다. 영상 자리는 그 장면이 한 컷으로 들어가 있습니다.
            인터넷이 끊긴 자리에서도 이 파일 하나면 됩니다.
          </p>
          <p className="mt-4 text-[15px] font-semibold text-slate-700 group-hover:underline">열기 (2.3 MB)</p>
        </a>
      </div>

      <p className="mt-8 rounded-2xl border-l-[6px] border-amber-400 bg-amber-50 px-5 py-4 text-[15px] leading-relaxed text-slate-700">
        <b className="font-bold text-slate-900">자료에 나오는 카메라 화면은 제품이 아닙니다.</b> 학습 자료를 모을 때
        어떤 동작인지 정답을 자동으로 달려고 폰 카메라의 자세 인식(MediaPipe)을 썼고, 검증 영상에서는 판단이 맞았는지
        보여 드리려고 그 화면을 나란히 붙였습니다. 제품이 보는 값은 Wi-Fi 신호와 레이더뿐이고, 실제 집에는 카메라를 달지 않습니다.
      </p>

      <div className="mt-8 overflow-hidden rounded-3xl border border-slate-200 bg-white">
        <object data={`${PDF}#view=FitH`} type="application/pdf" className="h-[420px] w-full">
          <p className="p-6 text-[15px] text-slate-600">
            이 브라우저는 PDF 를 바로 못 엽니다. <a href={PDF} className="font-semibold text-sky-700 underline">파일을 내려받아</a> 보세요.
          </p>
        </object>
      </div>

      <p className="mt-8 text-[15px] text-slate-500">
        발표 대본은 <Link href="/script" className="font-semibold text-sky-700 underline">여기</Link>에 있습니다.
        서비스 화면은 <Link href="/" className="font-semibold text-sky-700 underline">첫 화면</Link>에서 보실 수 있습니다.
      </p>
      <p className="mt-10 text-[14px] text-slate-400">국립부경대학교 정보융합대학 전자공학전공 · Team Grounding</p>
    </div>
  );
}
