"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { apiJson } from "@/lib/care";
import { AddressField, AddressValue } from "./AddressField";

/**
 * 회원 가입. 여기서 받은 값이 그대로 데이터베이스에 들어가고,
 * 낙상 신고서에 이름 · 나이 · 연락처 · 주소 · 보호자로 실린다.
 * 한 화면에 다 넣으면 어르신이 중간에 포기하므로 세 걸음으로 나눴다.
 */
export function SignupWizard() {
  const router = useRouter();
  const [step, setStep] = useState(1);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const [name, setName] = useState("");
  const [birth, setBirth] = useState("");
  const [gender, setGender] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [invite, setInvite] = useState("");
  const [address, setAddress] = useState<AddressValue>({ zip: "", addr: "", addr_detail: "" });
  const [homeName, setHomeName] = useState("우리 집");
  const [health, setHealth] = useState("");
  const [gName, setGName] = useState("");
  const [gRelation, setGRelation] = useState("");
  const [gPhone, setGPhone] = useState("");

  const step1ok = name.trim() && phone.replace(/\D/g, "").length >= 10 && password.length >= 6 && password === password2;
  const step2ok = address.addr.trim().length > 0;

  const submit = async () => {
    setBusy(true); setErr("");
    try {
      await apiJson("/api/auth/signup", {
        method: "POST",
        body: JSON.stringify({ name, birth, gender, phone, password, health, home_name: homeName, ...address, invite }),
      });
      if (gPhone.replace(/\D/g, "").length >= 9) {
        await apiJson("/api/guardians", {
          method: "POST",
          body: JSON.stringify({ name: gName || "보호자", relation: gRelation, phone: gPhone }),
        }).catch(() => {});
      }
      router.replace("/");
      router.refresh();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "가입하지 못했습니다.");
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-sm space-y-5 py-6">
      <div>
        <div className="flex gap-1.5">
          {[1, 2, 3].map((n) => (
            <span key={n} className={`h-1.5 flex-1 rounded-full ${n <= step ? "bg-emerald-600" : "bg-slate-200"}`} />
          ))}
        </div>
        <p className="mt-2 text-[14px] text-slate-500">{step} / 3 단계</p>
      </div>

      {step === 1 && (
        <section className="space-y-4">
          <h1 className="text-[28px] font-black">누구를 지켜 드릴까요</h1>
          <p className="text-[15.5px] leading-relaxed text-slate-600">
            센서를 놓아 둘 집에 사는 분의 정보를 넣어 주세요. 신고할 때 그대로 쓰입니다.
          </p>

          <Field label="이름">
            <input value={name} onChange={(e) => setName(e.target.value)} placeholder="예: 김순자" autoComplete="name" className={INPUT} />
          </Field>

          <div className="flex gap-2">
            <Field label="생년월일" className="min-w-0 flex-1">
              <input type="date" value={birth} onChange={(e) => setBirth(e.target.value)} className={INPUT} />
            </Field>
            <Field label="성별" className="w-28 shrink-0">
              <select value={gender} onChange={(e) => setGender(e.target.value)} className={INPUT}>
                <option value="">선택</option><option value="여">여</option><option value="남">남</option>
              </select>
            </Field>
          </div>

          <Field label="휴대폰 번호" hint="이 번호가 로그인 아이디가 됩니다">
            <input value={phone} onChange={(e) => setPhone(e.target.value)} inputMode="numeric" autoComplete="tel"
                   placeholder="01012345678" className={INPUT} />
          </Field>

          <Field label="비밀번호" hint="6자 이상">
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" className={INPUT} />
          </Field>
          <Field label="비밀번호 다시 넣기">
            <input type="password" value={password2} onChange={(e) => setPassword2(e.target.value)} autoComplete="new-password" className={INPUT} />
          </Field>
          {password2 && password !== password2 && <p className="text-[14px] text-red-600">비밀번호가 서로 다릅니다.</p>}

          <div className="rounded-xl bg-slate-100 p-4">
            <p className="text-[15px] font-semibold">보호자로 오셨나요</p>
            <p className="mt-0.5 text-[13.5px] leading-relaxed text-slate-600">
              어르신에게 받은 여섯 자리 초대 코드를 넣으면 주소를 넣지 않아도 됩니다.
            </p>
            <input value={invite} onChange={(e) => setInvite(e.target.value)} inputMode="numeric" placeholder="초대 코드 (선택)" className={INPUT} />
          </div>

          <button disabled={!step1ok || busy} onClick={() => (invite.trim() ? void submit() : setStep(2))} className={NEXT}>
            {invite.trim() ? "보호자로 시작하기" : "다음"}
          </button>
          <p className="text-center text-[15px] text-slate-600">
            이미 가입하셨다면 <Link href="/login" className="font-bold text-emerald-700">로그인</Link>
          </p>
        </section>
      )}

      {step === 2 && (
        <section className="space-y-4">
          <h1 className="text-[28px] font-black">집이 어디인가요</h1>
          <p className="text-[15.5px] leading-relaxed text-slate-600">
            낙상이 감지되면 이 주소가 담긴 신고서가 만들어집니다. 정확할수록 구조가 빨라집니다.
          </p>

          <AddressField value={address} onChange={setAddress} />

          <Field label="이 집을 뭐라고 부를까요" hint="화면 맨 위에 표시됩니다">
            <input value={homeName} onChange={(e) => setHomeName(e.target.value)} placeholder="우리 집" className={INPUT} />
          </Field>

          <div className="flex gap-2">
            <button onClick={() => setStep(1)} className={BACK}>이전</button>
            <button disabled={!step2ok} onClick={() => setStep(3)} className={`${NEXT} flex-1`}>다음</button>
          </div>
        </section>
      )}

      {step === 3 && (
        <section className="space-y-4">
          <h1 className="text-[28px] font-black">누구에게 알릴까요</h1>
          <p className="text-[15.5px] leading-relaxed text-slate-600">
            보호자는 나중에 바꿀 수 있습니다. 지금 비워 두어도 가입은 됩니다.
          </p>

          <div className="flex gap-2">
            <Field label="보호자 이름" className="min-w-0 flex-1">
              <input value={gName} onChange={(e) => setGName(e.target.value)} placeholder="예: 김철수" className={INPUT} />
            </Field>
            <Field label="관계" className="w-28 shrink-0">
              <input value={gRelation} onChange={(e) => setGRelation(e.target.value)} placeholder="자녀" className={INPUT} />
            </Field>
          </div>
          <Field label="보호자 연락처">
            <input value={gPhone} onChange={(e) => setGPhone(e.target.value)} inputMode="numeric" placeholder="01098765432" className={INPUT} />
          </Field>

          <Field label="구조대가 알아야 할 것" hint="지병, 드시는 약, 거동 상태 (선택)">
            <textarea value={health} onChange={(e) => setHealth(e.target.value)} rows={3}
                      placeholder="예: 고혈압, 와파린 복용, 왼쪽 다리 불편"
                      className={`${INPUT} resize-none leading-relaxed`} />
          </Field>

          {err && <p className="rounded-xl bg-red-50 px-3.5 py-2.5 text-[15px] text-red-700">{err}</p>}

          <div className="flex gap-2">
            <button onClick={() => setStep(2)} className={BACK}>이전</button>
            <button disabled={busy} onClick={submit} className={`${NEXT} flex-1`}>{busy ? "만드는 중…" : "가입 마치기"}</button>
          </div>

          <p className="text-[13.5px] leading-relaxed text-slate-500">
            넣으신 정보는 이 서비스의 데이터베이스에만 저장되고, 신고할 때 말고는 어디에도 보내지 않습니다.
          </p>
        </section>
      )}
    </div>
  );
}

const INPUT = "mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-3.5 text-[17px] font-normal outline-none focus:border-emerald-600";
const NEXT = "w-full rounded-2xl bg-emerald-700 py-4 text-[19px] font-bold text-white disabled:opacity-40";
const BACK = "rounded-2xl bg-slate-200 px-6 py-4 text-[17px] font-bold text-slate-700";

function Field({ label, hint, className = "", children }: { label: string; hint?: string; className?: string; children: React.ReactNode }) {
  return (
    <label className={`block text-[15px] font-semibold ${className}`}>
      {label}
      {hint && <span className="ml-2 text-[13.5px] font-normal text-slate-500">{hint}</span>}
      {children}
    </label>
  );
}
