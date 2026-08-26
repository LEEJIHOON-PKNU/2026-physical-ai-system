"use client";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useCare } from "@/lib/careContext";
import { apiJson, fmtDate, Invite, MedSlot, prettyPhone } from "@/lib/care";
import { AddressField, AddressValue } from "./AddressField";

export function AccountPanel({ ingestBase }: { ingestBase: string }) {
  const { me, refreshMe, owner } = useCare();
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

      {!owner && (
        <p className="rounded-xl bg-slate-800 px-4 py-3 text-[15px] font-semibold text-white">
          {m.name} 님의 화면입니다. 설정은 본인만 바꿀 수 있고, 가족과 약은 함께 관리할 수 있습니다.
        </p>
      )}

      {owner && (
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
      )}

      {owner && (
      <Card title="집 주소" desc="119에 전달되는 주소입니다. 이사하면 반드시 바꿔 주세요.">
        <AddressField value={address} onChange={setAddress} />
        <button onClick={() => save(address, "주소를 저장했습니다.")} className={SAVE}>주소 저장</button>
      </Card>
      )}

      <FamilyCard />

      <GuardianCard />

      <RoutineCard />

      {owner && <SettingsCard />}

      {owner && <HubCard ingestBase={ingestBase} />}

      <DataCard />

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
  const [ladder, setLadder] = useState(30);
  const [inactive, setInactive] = useState(3);
  const [cross, setCross] = useState(true);
  const [quietFrom, setQuietFrom] = useState("");
  const [quietTo, setQuietTo] = useState("");

  useEffect(() => {
    if (!s) return;
    setDelay(s.auto_report_s); setSiren(!!s.siren); setNtfy(s.ntfy);
    setLadder(s.ladder_s); setInactive(s.inactive_h); setCross(!!s.cross_check);
    setQuietFrom(s.quiet_from); setQuietTo(s.quiet_to);
  }, [s?.member, s?.auto_report_s, s?.siren, s?.ntfy, s?.ladder_s, s?.inactive_h, s?.cross_check, s?.quiet_from, s?.quiet_to]);

  const save = async () => {
    await apiJson("/api/settings", { method: "PUT", body: JSON.stringify({
      auto_report_s: delay, siren: siren ? 1 : 0, ntfy,
      ladder_s: ladder, inactive_h: inactive, cross_check: cross ? 1 : 0,
      quiet_from: quietFrom, quiet_to: quietTo,
    }) });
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

      <Field label="조용히 먼저 묻는 시간" hint="이 시간이 지나면 보호자에게 넓힙니다">
        <div className="mt-2 flex gap-2">
          {[15, 30, 60].map((v) => (
            <button key={v} onClick={() => setLadder(v)}
                    className={`flex-1 rounded-xl py-3 text-[16px] font-bold ${ladder === v ? "bg-emerald-700 text-white" : "bg-slate-100 text-slate-700"}`}>
              {v}초
            </button>
          ))}
        </div>
      </Field>

      <Field label="이만큼 조용하면 알리기" hint="움직임이 없는 시간">
        <div className="mt-2 flex gap-2">
          {[2, 3, 5, 8].map((v) => (
            <button key={v} onClick={() => setInactive(v)}
                    className={`flex-1 rounded-xl py-3 text-[16px] font-bold ${inactive === v ? "bg-emerald-700 text-white" : "bg-slate-100 text-slate-700"}`}>
              {v}시간
            </button>
          ))}
        </div>
      </Field>

      <label className="flex items-center gap-3 rounded-xl bg-slate-100 px-4 py-3.5">
        <input type="checkbox" checked={cross} onChange={(e) => setCross(e.target.checked)} className="h-5 w-5 accent-emerald-700" />
        <span className="flex-1 text-[16px] font-semibold">폰 위치와 센서가 어긋나면 알리기</span>
      </label>

      <div className="flex gap-2">
        <Field label="조용한 시간 시작" hint="경보는 통과" className="flex-1">
          <input type="time" value={quietFrom} onChange={(e) => setQuietFrom(e.target.value)} className={INPUT} />
        </Field>
        <Field label="끝" className="flex-1">
          <input type="time" value={quietTo} onChange={(e) => setQuietTo(e.target.value)} className={INPUT} />
        </Field>
      </div>

      <SuppressRow />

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

// 손님이 오거나 병원에 가는 날처럼, 사람이 미리 알려 주는 시간.
function SuppressRow() {
  const { me, setSuppress } = useCare();
  const until = me?.profile.settings.suppress_until ?? 0;
  const on = until > Date.now() / 1000;
  return (
    <div className="rounded-xl bg-slate-100 p-4">
      <p className="text-[15px] font-semibold">잠시 경보 줄이기</p>
      <p className="mt-0.5 text-[13.5px] text-slate-600">
        {on ? `${fmtDate(until)}까지 꺼져 있습니다. 낙상 경보는 그대로 울립니다.`
            : "손님이 오시는 날처럼 미리 알려 주면 헛경보를 줄입니다. 낙상은 그대로 울립니다."}
      </p>
      <div className="mt-2 flex gap-2">
        {[60, 180, 360].map((v) => (
          <button key={v} onClick={() => setSuppress(v, "잠시 꺼 둠")}
                  className="flex-1 rounded-xl bg-white py-2.5 text-[14.5px] font-bold text-slate-700 ring-1 ring-slate-300">
            {v / 60}시간
          </button>
        ))}
        {on && (
          <button onClick={() => setSuppress(0, "")} className="flex-1 rounded-xl bg-slate-800 py-2.5 text-[14.5px] font-bold text-white">
            지금 켜기
          </button>
        )}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ 가족
function FamilyCard() {
  const { me, refreshMe, owner } = useCare();
  const [code, setCode] = useState("");
  const [made, setMade] = useState<Invite | null>(null);
  const [err, setErr] = useState("");
  const [copied, setCopied] = useState(false);

  const make = async () => {
    setErr("");
    try {
      const r = await apiJson<{ invite: Invite }>("/api/invite", { method: "POST", body: JSON.stringify({}) });
      setMade(r.invite); await refreshMe();
    } catch (e) { setErr(e instanceof Error ? e.message : "코드를 만들지 못했습니다."); }
  };
  const join = async () => {
    setErr("");
    try {
      await apiJson("/api/invite", { method: "POST", body: JSON.stringify({ code }) });
      setCode(""); await refreshMe(); window.location.reload();
    } catch (e) { setErr(e instanceof Error ? e.message : "연결하지 못했습니다."); }
  };

  const viewers = me?.viewers ?? [];
  const live = (me?.invites ?? []).filter((i) => !i.used_by && i.expires > Date.now() / 1000);
  const show = made ?? live[0] ?? null;

  return (
    <Card title="가족" desc="초대 코드를 받은 사람은 자기 폰에서 같은 화면을 보고 같은 경보를 받습니다." id="family">
      {viewers.length > 0 && (
        <ul className="divide-y divide-slate-100">
          {viewers.map((v) => (
            <li key={v.id} className="py-2.5 text-[16px] font-semibold">{v.name} 님이 함께 보고 있습니다</li>
          ))}
        </ul>
      )}

      {owner ? (
        <>
          {show && (
            <div className="rounded-xl bg-emerald-50 p-4 text-center">
              <p className="text-[14px] text-emerald-800">보호자에게 이 여섯 자리를 알려 주세요</p>
              <p className="mt-1 font-mono text-[38px] font-black tracking-[0.2em] text-emerald-900">{show.code}</p>
              <p className="mt-1 text-[13px] text-emerald-700">{fmtDate(show.expires)}까지</p>
              <button
                onClick={async () => { try { await navigator.clipboard.writeText(show.code); setCopied(true); setTimeout(() => setCopied(false), 1800); } catch { /* 막힌 브라우저 */ } }}
                className="mt-2 text-[14px] font-semibold text-emerald-700">
                {copied ? "복사했습니다" : "코드 복사"}
              </button>
            </div>
          )}
          <button onClick={make} className={SAVE}>초대 코드 만들기</button>
        </>
      ) : (
        <p className="text-[15px] text-slate-500">보호자 계정입니다. 설정은 대상자 본인만 바꿀 수 있습니다.</p>
      )}

      <div className="rounded-xl bg-slate-100 p-4">
        <p className="text-[15px] font-semibold">받은 코드가 있나요</p>
        <div className="mt-2 flex gap-2">
          <input value={code} onChange={(e) => setCode(e.target.value)} inputMode="numeric" placeholder="여섯 자리"
                 className="min-w-0 flex-1 rounded-xl border border-slate-300 px-3.5 py-3 text-[16px] outline-none focus:border-emerald-600" />
          <button onClick={join} className="shrink-0 rounded-xl bg-slate-800 px-5 text-[15px] font-bold text-white">연결</button>
        </div>
      </div>
      {err && <p className="text-[14px] text-red-600">{err}</p>}
    </Card>
  );
}

// ------------------------------------------------------------------ 안부와 약
function RoutineCard() {
  const { me, refreshMe } = useCare();
  const s = me?.profile.settings;
  const [checkin, setCheckin] = useState("");
  const [morning, setMorning] = useState("");
  const [name, setName] = useState(""); const [dose, setDose] = useState(""); const [times, setTimes] = useState("");
  const [err, setErr] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (!s) return;
    setCheckin(s.checkin_at); setMorning(s.morning_at);
  }, [s?.member, s?.checkin_at, s?.morning_at]);

  const saveTimes = async () => {
    await apiJson("/api/settings", { method: "PUT", body: JSON.stringify({ checkin_at: checkin, morning_at: morning }) });
    await refreshMe(); setSaved(true); setTimeout(() => setSaved(false), 2000);
  };
  const addMed = async () => {
    setErr("");
    try {
      await apiJson("/api/meds", { method: "POST", body: JSON.stringify({ name, dose, times }) });
      setName(""); setDose(""); setTimes(""); await refreshMe();
    } catch (e) { setErr(e instanceof Error ? e.message : "추가하지 못했습니다."); }
  };
  const removeMed = async (id: string) => {
    await apiJson(`/api/meds?id=${encodeURIComponent(id)}`, { method: "DELETE" });
    await refreshMe();
  };

  const meds: MedSlot[] = me?.meds ?? [];
  const uniq = Array.from(new Map(meds.map((m) => [m.med.id, m.med])).values());

  return (
    <Card title="안부와 약" desc="센서와 상관없이 도는 것들입니다. 무응답이면 보호자에게 알립니다.">
      <div className="flex gap-2">
        <Field label="안부 묻는 시각" hint="비우면 안 묻습니다" className="flex-1">
          <input type="time" value={checkin} onChange={(e) => setCheckin(e.target.value)} className={INPUT} />
        </Field>
        <Field label="아침 안심 알림" hint="선택" className="flex-1">
          <input type="time" value={morning} onChange={(e) => setMorning(e.target.value)} className={INPUT} />
        </Field>
      </div>
      <button onClick={saveTimes} className={SAVE}>{saved ? "저장했습니다" : "시각 저장"}</button>

      {uniq.length > 0 && (
        <ul className="divide-y divide-slate-100">
          {uniq.map((m) => (
            <li key={m.id} className="flex items-center gap-3 py-2.5">
              <div className="flex-1">
                <p className="text-[16px] font-bold">{m.name}{m.dose ? <span className="ml-1.5 text-[14px] font-normal text-slate-500">{m.dose}</span> : null}</p>
                <p className="text-[14px] text-slate-500">{m.times}</p>
              </div>
              <button onClick={() => removeMed(m.id)} className="rounded-lg px-3 py-2 text-[14px] font-semibold text-slate-500 hover:bg-slate-100">삭제</button>
            </li>
          ))}
        </ul>
      )}
      <div className="flex gap-2">
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="약 이름" className={`${INPUT} min-w-0 flex-1`} />
        <input value={dose} onChange={(e) => setDose(e.target.value)} placeholder="용량" className={`${INPUT} w-24 shrink-0`} />
      </div>
      <input value={times} onChange={(e) => setTimes(e.target.value)} placeholder="시각 (예: 08:00, 20:00)" className={INPUT} />
      {err && <p className="text-[14px] text-red-600">{err}</p>}
      <button onClick={addMed} className={SAVE}>약 추가</button>
    </Card>
  );
}

// ------------------------------------------------------------------ 내 데이터
function DataCard() {
  const { me, owner } = useCare();
  const [data, setData] = useState<{ counts: Record<string, number>; notes: string[] } | null>(null);
  const [confirm, setConfirm] = useState("");
  const [err, setErr] = useState("");

  const load = async () => setData(await apiJson("/api/data"));

  const remove = async () => {
    setErr("");
    try {
      await apiJson("/api/account", { method: "DELETE", body: JSON.stringify({ confirm }) });
      window.location.href = "/login";
    } catch (e) { setErr(e instanceof Error ? e.message : "지우지 못했습니다."); }
  };

  return (
    <Card title="내 데이터" desc="무엇을 가지고 있는지 숨기지 않습니다." id="data">
      {data ? (
        <>
          <ul className="divide-y divide-slate-100">
            {Object.entries(data.counts).map(([k, v]) => (
              <li key={k} className="flex justify-between py-2 text-[15.5px]">
                <span>{k}</span><span className="font-bold tabular-nums">{v}건</span>
              </li>
            ))}
          </ul>
          <ul className="mt-2 space-y-1 text-[14px] leading-relaxed text-slate-600">
            {data.notes.map((n) => <li key={n}>· {n}</li>)}
          </ul>
        </>
      ) : (
        <button onClick={load} className="w-full rounded-xl bg-slate-100 py-3 text-[15px] font-bold text-slate-700">저장된 내 데이터 보기</button>
      )}

      <a href="/api/export" className="block w-full rounded-xl bg-slate-100 py-3 text-center text-[15px] font-bold text-slate-700">
        기록 내려받기 (CSV)
      </a>

      {owner && (
        <details className="rounded-xl border border-red-200 p-4">
          <summary className="cursor-pointer text-[15px] font-bold text-red-700">계정과 기록 모두 지우기</summary>
          <p className="mt-2 text-[14.5px] leading-relaxed text-slate-600">
            되돌릴 수 없습니다. 확인을 위해 이름 &quot;{me?.profile.member.name}&quot; 을 그대로 입력해 주세요.
          </p>
          <input value={confirm} onChange={(e) => setConfirm(e.target.value)} placeholder="이름" className={INPUT} />
          {err && <p className="mt-1 text-[14px] text-red-600">{err}</p>}
          <button onClick={remove} className="mt-2 w-full rounded-xl bg-red-600 py-3 text-[16px] font-bold text-white">
            영구히 지우기
          </button>
        </details>
      )}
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
