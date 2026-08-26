"use client";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useCare } from "@/lib/careContext";
import { apiJson, prettyPhone } from "@/lib/care";
import { AddressField, AddressValue } from "./AddressField";

export function AccountPanel({ ingestBase }: { ingestBase: string }) {
  const { me, refreshMe } = useCare();
  const router = useRouter();
  const [saved, setSaved] = useState("");
  const [err, setErr] = useState("");

  const m = me?.profile.member;
  const [form, setForm] = useState({ name: "", birth: "", gender: "", health: "", home_name: "" });
  const [address, setAddress] = useState<AddressValue>({ zip: "", addr: "", addr_detail: "" });

  useEffect(() => {
    if (!m) return;
    setForm({ name: m.name, birth: m.birth, gender: m.gender, health: m.health, home_name: m.home_name });
    setAddress({ zip: m.zip, addr: m.addr, addr_detail: m.addr_detail });
  }, [m?.id, m?.name, m?.birth, m?.gender, m?.health, m?.home_name, m?.zip, m?.addr, m?.addr_detail]);

  if (!me || !m) return <p className="py-10 text-center text-slate-500">불러오는 중…</p>;

  const flash = (msg: string) => { setSaved(msg); setErr(""); setTimeout(() => setSaved(""), 2500); };

  const save = async (patch: Record<string, unknown>, msg: string) => {
    try { await apiJson("/api/account", { method: "PUT", body: JSON.stringify(patch) }); await refreshMe(); flash(msg); }
    catch (e) { setErr(e instanceof Error ? e.message : "저장하지 못했습니다."); }
  };

  const logout = async () => {
    await fetch("/api/auth/logout", { method: "POST" });
    router.replace("/login"); router.refresh();
  };

  return (
    <div className="space-y-4 py-4">
      <h1 className="px-1 text-[28px] font-black">내 정보</h1>

      {saved && <p className="rounded-xl bg-emerald-50 px-4 py-3 text-[15px] font-semibold text-emerald-800">{saved}</p>}
      {err && <p className="rounded-xl bg-red-50 px-4 py-3 text-[15px] text-red-700">{err}</p>}

      <Card title="기본 정보" desc="신고서의 첫 줄에 들어가는 값입니다.">
        <Field label="이름"><input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className={INPUT} /></Field>
        <div className="flex gap-2">
          <Field label="생년월일" className="flex-1"><input type="date" value={form.birth} onChange={(e) => setForm({ ...form, birth: e.target.value })} className={INPUT} /></Field>
          <Field label="성별" className="w-28">
            <select value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })} className={INPUT}>
              <option value="">선택</option><option value="여">여</option><option value="남">남</option>
            </select>
          </Field>
        </div>
        <Field label="집 이름"><input value={form.home_name} onChange={(e) => setForm({ ...form, home_name: e.target.value })} className={INPUT} /></Field>
        <Field label="구조대가 알아야 할 것" hint="지병 · 복용약 · 거동">
          <textarea rows={3} value={form.health} onChange={(e) => setForm({ ...form, health: e.target.value })} className={`${INPUT} resize-none leading-relaxed`} />
        </Field>
        <p className="text-[14px] text-slate-500">로그인 번호 {prettyPhone(m.phone)}</p>
        <button onClick={() => save(form, "기본 정보를 저장했습니다.")} className={SAVE}>저장</button>
      </Card>

      <Card title="집 주소" desc="119에 전달되는 주소입니다. 이사하면 반드시 바꿔 주세요.">
        <AddressField value={address} onChange={setAddress} />
        <button onClick={() => save(address, "주소를 저장했습니다.")} className={SAVE}>주소 저장</button>
      </Card>

      <GuardianCard />

      <SettingsCard />

      <HubCard ingestBase={ingestBase} />

      <button onClick={logout} className="w-full rounded-2xl border border-slate-300 bg-white py-3.5 text-[17px] font-bold text-slate-600">
        로그아웃
      </button>
    </div>
  );
}

function GuardianCard() {
  const { me, refreshMe } = useCare();
  const [name, setName] = useState(""); const [relation, setRelation] = useState(""); const [phone, setPhone] = useState("");
  const [err, setErr] = useState("");

  const add = async () => {
    setErr("");
    try {
      await apiJson("/api/guardians", { method: "POST", body: JSON.stringify({ name, relation, phone }) });
      setName(""); setRelation(""); setPhone(""); await refreshMe();
    } catch (e) { setErr(e instanceof Error ? e.message : "추가하지 못했습니다."); }
  };
  const remove = async (id: string) => {
    await apiJson(`/api/guardians?id=${encodeURIComponent(id)}`, { method: "DELETE" });
    await refreshMe();
  };

  return (
    <Card title="보호자" desc="낙상이 감지되면 이 분들에게도 같은 경보가 갑니다.">
      {me?.profile.guardians.length ? (
        <ul className="divide-y divide-slate-100">
          {me.profile.guardians.map((g) => (
            <li key={g.id} className="flex items-center gap-3 py-3">
              <div className="flex-1">
                <p className="text-[16.5px] font-bold">{g.name}{g.relation ? <span className="ml-1.5 text-[14px] font-normal text-slate-500">{g.relation}</span> : null}</p>
                <a href={`tel:${g.phone}`} className="text-[15px] text-emerald-700">{prettyPhone(g.phone)}</a>
              </div>
              <button onClick={() => remove(g.id)} className="rounded-lg px-3 py-2 text-[14px] font-semibold text-slate-500 hover:bg-slate-100">삭제</button>
            </li>
          ))}
        </ul>
      ) : <p className="text-[15px] text-slate-500">등록된 보호자가 없습니다.</p>}

      <div className="mt-2 flex gap-2">
        <div className="min-w-0 flex-1">
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="이름" className={INPUT} />
        </div>
        <div className="w-28 shrink-0">
          <input value={relation} onChange={(e) => setRelation(e.target.value)} placeholder="관계" className={INPUT} />
        </div>
      </div>
      <input value={phone} onChange={(e) => setPhone(e.target.value)} inputMode="numeric" placeholder="연락처" className={INPUT} />
      {err && <p className="text-[14px] text-red-600">{err}</p>}
      <button onClick={add} className={SAVE}>보호자 추가</button>
    </Card>
  );
}

function SettingsCard() {
  const { me, refreshMe } = useCare();
  const s = me?.profile.settings;
  const [delay, setDelay] = useState(60);
  const [siren, setSiren] = useState(true);
  const [ntfy, setNtfy] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (!s) return;
    setDelay(s.auto_report_s); setSiren(!!s.siren); setNtfy(s.ntfy);
  }, [s?.member, s?.auto_report_s, s?.siren, s?.ntfy]);

  const save = async () => {
    await apiJson("/api/settings", { method: "PUT", body: JSON.stringify({ auto_report_s: delay, siren: siren ? 1 : 0, ntfy }) });
    await refreshMe(); setSaved(true); setTimeout(() => setSaved(false), 2000);
  };

  return (
    <Card title="경보 설정" desc="낙상이 감지된 뒤 어떻게 움직일지 정합니다.">
      <Field label="자동 신고까지 기다리는 시간" hint="이 시간 안에 괜찮다고 누르면 신고하지 않습니다">
        <div className="mt-2 flex gap-2">
          {[30, 60, 90, 120].map((v) => (
            <button key={v} onClick={() => setDelay(v)}
                    className={`flex-1 rounded-xl py-3 text-[16px] font-bold ${delay === v ? "bg-emerald-700 text-white" : "bg-slate-100 text-slate-700"}`}>
              {v}초
            </button>
          ))}
        </div>
      </Field>

      <label className="flex items-center gap-3 rounded-xl bg-slate-100 px-4 py-3.5">
        <input type="checkbox" checked={siren} onChange={(e) => setSiren(e.target.checked)} className="h-5 w-5 accent-emerald-700" />
        <span className="flex-1 text-[16px] font-semibold">화면을 보고 있을 때 경보음도 울리기</span>
      </label>

      <Field label="ntfy 주제 이름" hint="선택. 알림이 막힌 기기까지 소리를 보내는 보조 통로입니다">
        <input value={ntfy} onChange={(e) => setNtfy(e.target.value)} placeholder="예: groundingsense-7f3a" className={INPUT} />
      </Field>

      <button onClick={save} className={SAVE}>{saved ? "저장했습니다" : "설정 저장"}</button>
    </Card>
  );
}

function HubCard({ ingestBase }: { ingestBase: string }) {
  const { me, refreshMe } = useCare();
  const [keys, setKeys] = useState<Record<string, string>>({});
  const [copied, setCopied] = useState("");
  const base = ingestBase || (typeof window !== "undefined" ? window.location.origin : "");

  const load = async () => {
    const r = await apiJson<{ hubs: { key: string; name: string }[] }>("/api/hub");
    setKeys(Object.fromEntries(r.hubs.map((h) => [h.name + h.key.slice(0, 6), h.key])));
  };
  useEffect(() => { void load(); }, [me?.profile.hubs.length]);

  const rotate = async (key: string) => {
    await apiJson("/api/hub", { method: "POST", body: JSON.stringify({ action: "rotate", key }) });
    await load(); await refreshMe();
  };

  const copy = async (text: string, what: string) => {
    try { await navigator.clipboard.writeText(text); setCopied(what); setTimeout(() => setCopied(""), 1800); } catch { /* 클립보드가 막힌 브라우저 */ }
  };

  const list = Object.entries(keys);

  return (
    <Card title="허브 연결" desc="이 값을 허브에 넣으면 허브가 공유기를 통해 상태를 올립니다. 폰이 집 Wi-Fi 밖에 있어도 됩니다." id="hub">
      <div className="rounded-xl bg-slate-900 p-4 font-mono text-[13.5px] leading-relaxed text-slate-100">
        <p className="text-slate-400">보내는 주소</p>
        <p className="break-all">{base}/api/ingest</p>
      </div>
      <button onClick={() => copy(`${base}/api/ingest`, "주소")} className="text-[14px] font-semibold text-emerald-700">
        {copied === "주소" ? "복사했습니다" : "주소 복사"}
      </button>

      {list.map(([label, key]) => (
        <div key={key} className="rounded-xl border border-slate-200 p-4">
          <p className="text-[15px] font-bold">{label.replace(/[A-Za-z0-9_-]{6}$/, "")}</p>
          <p className="mt-1 break-all rounded-lg bg-slate-100 px-3 py-2 font-mono text-[13.5px]">{key}</p>
          <div className="mt-2 flex gap-3">
            <button onClick={() => copy(key, "키")} className="text-[14px] font-semibold text-emerald-700">
              {copied === "키" ? "복사했습니다" : "연결 키 복사"}
            </button>
            <button onClick={() => rotate(key)} className="text-[14px] font-semibold text-slate-500">키 새로 만들기</button>
          </div>
        </div>
      ))}

      <details className="rounded-xl bg-slate-100 p-4 text-[14.5px] leading-relaxed text-slate-700">
        <summary className="cursor-pointer font-bold">허브에 넣는 방법</summary>
        <p className="mt-2">
          허브와 같은 Wi-Fi 에 있는 컴퓨터에서 <span className="font-mono">http://groundingsense.local</span> 을 열고
          클라우드 연결 칸에 위 주소와 키를 붙여 넣습니다. 저장하면 허브가 5초마다 상태를 올리기 시작합니다.
        </p>
        <p className="mt-2">
          펌웨어를 새로 구우실 거라면 <span className="font-mono">firmware/csi-node/secrets.h</span> 의
          <span className="font-mono"> GS_CLOUD_URL</span> 과 <span className="font-mono">GS_CLOUD_KEY</span> 에 같은 값을 넣어도 됩니다.
        </p>
      </details>
    </Card>
  );
}

const INPUT = "mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-3 text-[16px] font-normal outline-none focus:border-emerald-600";
const SAVE = "w-full rounded-xl bg-emerald-700 py-3.5 text-[17px] font-bold text-white";

function Card({ title, desc, id, children }: { title: string; desc?: string; id?: string; children: React.ReactNode }) {
  return (
    <section id={id} className="scroll-mt-20 space-y-3 rounded-2xl border border-slate-200 bg-white p-5">
      <div>
        <h2 className="text-[20px] font-bold">{title}</h2>
        {desc && <p className="mt-1 text-[14.5px] leading-relaxed text-slate-600">{desc}</p>}
      </div>
      {children}
    </section>
  );
}

function Field({ label, hint, className = "", children }: { label: string; hint?: string; className?: string; children: React.ReactNode }) {
  return (
    <label className={`block text-[15px] font-semibold ${className}`}>
      {label}
      {hint && <span className="ml-2 text-[13.5px] font-normal text-slate-500">{hint}</span>}
      {children}
    </label>
  );
}
