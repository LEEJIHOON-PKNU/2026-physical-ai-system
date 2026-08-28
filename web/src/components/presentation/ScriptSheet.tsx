"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import styles from "./script.module.css";
import { SLIDE_COUNT, STEPS } from "./deckMap";

// 7분 발표 대본. 쪽수는 화면에 찍히는 번호와 같다.
// 시간은 그 쪽을 넘기기 시작하는 시각이다. 다 지키려 하지 말고 뒤로 갈수록 앞당긴다.
type Beat = { cue?: string; lines: string[]; slide: number; step: number };
type Page = { no: string; at: string; sec: number; title: string; beats: Beat[] };

const pages: Page[] = [
  {
    no: "01", at: "0:00", sec: 15, title: "표지",
    beats: [{
      slide: 1, step: 0,
      lines: [
        "안녕하십니까. 카메라 없이 집 안을 지키는 돌봄 센서를 만든 팀 그라운딩입니다.",
        "발표는 전자공학전공 이지훈이 맡겠습니다.",
      ],
    }],
  },
  {
    no: "02", at: "0:15", sec: 35, title: "지금은 무엇으로 지키고 있나",
    beats: [{
      slide: 2, step: 0,
      lines: [
        "혼자 계신 분을 지금 무엇으로 지키고 있는지부터 보겠습니다.",
        "예순다섯이 넘어 혼자 사시는 분이 넷 중 한 분꼴입니다.",
        "나라에서 그중 30만 가구에 장치를 달아 드렸습니다. 손으로 눌러야 하는 응급벨과, 움직임만 보는 적외선 감지기입니다.",
        "쓰러지신 분이 그 벨을 누르기는 어렵습니다.",
        "적외선 쪽은 작년에만 움직임이 없다는 신호를 35만 번 보냈습니다. 주무시는 건지 쓰러지신 건지 몰라서, 그때마다 사람이 확인하러 갔습니다.",
      ],
    }],
  },
  {
    no: "03", at: "0:50", sec: 50, title: "그래서 카메라를 답니다",
    beats: [
      { slide: 2, step: 1, cue: "대표 기사", lines: [
        "그래서 카메라를 답니다. 가장 쉬운 답입니다.",
        "작년 12월 기사입니다. 그렇게 달아 둔 홈캠 12만 대가 뚫렸고, 찍힌 안방 영상이 한 건에 10달러씩 팔렸습니다.",
        "처음 비밀번호를 안 바꾼 카메라가 대부분이었습니다.",
      ] },
      { slide: 2, step: 2, cue: "넘김 · 기사 흐름", lines: [
        "이런 기사가 한두 건이 아닙니다. 월패드로 40만 가구, 로봇청소기까지 해마다 나옵니다.",
        "뚫리지 않아도 그렇습니다. 계정을 아는 가족이 6개월 동안 들여다본 일도 있었습니다.",
      ] },
      { slide: 2, step: 3, cue: "넘김 · 대안 비교", lines: [
        "그럼 카메라를 빼 보겠습니다.",
        "남는 건 움직임이 있었다는 것, 그리고 문이 열렸다는 것입니다. 둘 다 쓰러지신 건 모릅니다.",
        "저희는 그 사이가 비어 있다고 봤습니다.",
      ] },
    ],
  },
  {
    no: "04", at: "1:40", sec: 50, title: "GroundingSense",
    beats: [
      { slide: 3, step: 0, cue: "기능 다섯", lines: [
        "저희가 만든 기기는 카메라 없이 다섯 가지를 압니다.",
        "방에 계신지, 무엇을 하고 계신지, 쓰러지신 건 아닌지, 숨은 잘 쉬시는지, 주무시는지입니다.",
      ] },
      { slide: 3, step: 1, cue: "넘김 · 조립", lines: [
        "한 대는 이렇게 만듭니다. 3D 프린터로 뽑은 케이스에 보드 한 장과 안테나를 끼우면 끝입니다.",
        "나사도 접착제도 안 씁니다.",
      ] },
      { slide: 3, step: 2, cue: "넘김 · 커버리지", lines: [
        "네 대면 25제곱미터가 들어옵니다. 전용 26제곱미터 임대주택 한 채가 통째로 들어오는 크기라, 방마다 달지 않아도 됩니다.",
      ] },
      { slide: 3, step: 3, cue: "넘김 · 가격", lines: [
        "한 대에 2만 4천 원, 네 대 한 세트에 10만 원입니다.",
        "같은 집을 기존 센서로 채우면 20만 8천 원이 듭니다. 절반 값에 아는 건 다섯 가지로 늘었습니다.",
      ] },
    ],
  },
  {
    no: "05", at: "2:30", sec: 35, title: "사서 꽂는 것으로 끝납니다",
    beats: [
      { slide: 4, step: 0, cue: "꽂기", lines: [
        "설치는 콘센트에 꽂는 게 전부입니다. 네 귀퉁이에 한 대씩 두면, 그중 한 대가 대표를 맡습니다.",
      ] },
      { slide: 4, step: 1, cue: "넘김 · 앱", lines: [
        "앱을 열면 블루투스로 그 대표를 찾아서 집 와이파이 목록을 띄웁니다. 비밀번호만 넣으시면 나머지는 앱이 합니다.",
      ] },
      { slide: 4, step: 2, cue: "넘김 · 기준", lines: [
        "그다음에 아무도 없는 방을 몇 분 재 둡니다. 집마다 구조가 다르니까 그 집 기준을 스스로 잡는 겁니다.",
      ] },
      { slide: 4, step: 3, cue: "넘김 · 감시", lines: [
        "그때부터 지켜봅니다. 지금 보시는 게 실제로 도는 앱입니다.",
      ] },
    ],
  },
  {
    no: "06", at: "3:05", sec: 30, title: "보호자가 보는 화면",
    beats: [{
      slide: 5, step: 0,
      lines: [
        "보호자가 보는 건 이 세 화면입니다.",
        "평소에는 잘 계십니다, 이 한 줄만 뜹니다. 숫자나 그래프는 안 보여 드립니다. 받는 분도 연세가 있으실 수 있어서요.",
        "가운데는 하루를 모아 둔 화면입니다. 몇 시에 나가셨고 언제 들어오셨는지가 남습니다.",
        "이상이 있으면 화면이 붉어지고 버튼 두 개만 남습니다. 급할 때 누를 걸 찾게 하면 안 되니까요.",
      ],
    }],
  },
  {
    no: "07", at: "3:35", sec: 10, title: "그럼 무엇으로 압니까",
    beats: [{
      slide: 6, step: 0,
      lines: [
        "카메라도, 마이크도 쓰지 않습니다. 몸에 무엇을 차시게 하지도 않습니다.",
        "그럼 무엇으로 아느냐.",
      ],
    }],
  },
  {
    no: "08", at: "3:45", sec: 45, title: "둘을 재서 하나로 가릅니다",
    beats: [
      { slide: 7, step: 0, cue: "측정 1", lines: [
        "첫째는 와이파이입니다. 기기 네 대가 쉬지 않고 서로 전파를 주고받는데, 그 사이로 사람이 지나가면 전파가 몸에 부딪혀서 흔들립니다.",
        "그 흔들림을 초당 수백 번 읽습니다.",
      ] },
      { slide: 7, step: 1, cue: "넘김 · 측정 2", lines: [
        "둘째는 24기가헤르츠 레이더입니다. 기기마다 하나씩 붙어서 사람까지의 거리와 움직임을 잽니다.",
        "가만히 누워 계셔도 숨 쉬는 정도의 움직임은 잡힙니다.",
      ] },
      { slide: 7, step: 2, cue: "넘김 · 판단", lines: [
        "이 두 값을 그대로 쓰지는 않습니다. 얼마나 세게 흔들렸는지, 얼마나 오래 이어졌는지 같은 특징을 뽑아냅니다.",
        "그걸로 학습시켜서 걷기, 앉기, 눕기, 낙상을 가릅니다.",
      ] },
    ],
  },
  {
    no: "09", at: "4:30", sec: 30, title: "데이터를 직접 모았습니다",
    beats: [
      { slide: 8, step: 0, cue: "세 사람", lines: [
        "학습에 쓸 자료는 저희가 직접 모았습니다.",
        "사람마다 키도 걸음도 다르니까 세 사람이 같은 동작을 번갈아 했습니다. 아무도 없는 빈 방도 따로 찍었습니다.",
        "화면의 뼈대는 제품이 아닙니다. 자료를 모으는 동안에만 폰 카메라를 켠 것입니다. 어떤 동작인지 사람이 일일이 적는 대신, 자세 인식이 정답을 자동으로 달게 했습니다. 영상은 저장하지 않고 라벨만 남겼고, 학습이 끝나면 카메라는 빠집니다.",
      ] },
      { slide: 8, step: 1, cue: "넘김 · 수치", lines: [
        "176번을 나눠 찍어서 학습 창 1,909개를 만들었습니다. 창 하나가 몇 초짜리 신호 한 토막입니다.",
        "일곱 동작이 한쪽으로 쏠리지 않게 250개씩 넘게 맞췄습니다.",
      ] },
    ],
  },
  {
    no: "10", at: "5:00", sec: 30, title: "여러 개의 모델을 시험했습니다",
    beats: [{
      slide: 9, step: 0,
      lines: [
        "같은 자료로 스무 개 넘게 학습해 두고 하나씩 붙여 봤습니다.",
        "오른쪽이 붙여 보던 중 하나입니다. 걷고 계신데 뛰기로 읽었습니다.",
        "여기서도 왼쪽 카메라 화면은 저희가 채점하려고 같이 찍어 둔 기록입니다. 모델이 보는 건 Wi-Fi 와 레이더 값뿐입니다.",
        "이렇게 골라낸 게 지금 쓰는 모델입니다. 낙상이라고 말한 것 백 번 중에 아흔일곱 번이 진짜였고, 실제 낙상은 백 번 중에 여든두 번을 잡았습니다.",
        "자꾸 잘못 울리면 결국 꺼 버리시니까, 놓치더라도 헛경보를 줄이는 쪽으로 갔습니다.",
      ],
    }],
  },
  {
    no: "11", at: "5:30", sec: 25, title: "최종 모델의 검증 결과",
    beats: [{
      slide: 10, step: 0,
      lines: [
        "고른 모델로 다시 찍은 게 이 두 장면입니다.",
        "한 화면에 셋이 같이 나옵니다. 왼쪽이 카메라로 본 실제 모습, 가운데가 자세 인식, 오른쪽이 그때 앱에 뜬 글자입니다.",
        "왼쪽 둘은 맞았는지 채점하려고 둔 것입니다. 오른쪽 앱의 글자는 카메라를 전혀 보지 않고 Wi-Fi 와 레이더만으로 나온 판단입니다.",
        "걷는 동안에는 걷기로 이어지고, 자세가 낮아지면 눕기로 넘어갑니다.",
      ],
    }],
  },
  {
    no: "12", at: "5:55", sec: 20, title: "총정리",
    beats: [{
      slide: 11, step: 0,
      lines: [
        "정리하면 세 칸입니다. 집 안에 기기 넉 대, 그중 한 대가 값을 모아서 공유기로 내보내고, 서버에서 판단해 보호자 폰으로 갑니다.",
        "집 안에서는 아무것도 찍지 않습니다. 밖으로 나가는 건 결론 한 줄입니다.",
      ],
    }],
  },
  {
    no: "13", at: "6:15", sec: 35, title: "직접 해 보겠습니다",
    beats: [
      { slide: 12, step: 0, cue: "제목만", lines: ["이제 직접 해 보겠습니다."] },
      { slide: 12, step: 1, cue: "넘김 · 두 화면", lines: [
        "왼쪽이 지금 이 자리를 비추는 화면이고, 오른쪽이 보호자 폰입니다. 실제 서비스에서 값을 받아 그리고 있습니다.",
        "먼저 걸어 보겠습니다. 잘 계십니다로 바뀝니다.",
        "앉아 보겠습니다. 앉은 건 낙상으로 넘기지 않습니다.",
        "이제 쓰러져 보겠습니다. 바로 울리지 않고, 그대로 계신지 잠깐 본 다음에 알립니다. 오른쪽이 붉어지면서 낙상 감지가 뜹니다.",
        "일어나면 경보는 알아서 내려갑니다.",
      ] },
    ],
  },
  {
    no: "14", at: "6:50", sec: 10, title: "마무리",
    beats: [{
      slide: 13, step: 0,
      lines: [
        "카메라를 달지 않고도 이만큼 알 수 있다는 걸 보여 드리고 싶었습니다.",
        "들어 주셔서 감사합니다.",
      ],
    }],
  },
];

const qna = [
  { q: "딥러닝을 썼습니까?",
    a: "딥러닝까지 포함해서 스무 개 넘게 학습해 두고 하나씩 붙여 봤습니다. 지금 쓰는 건 딥러닝이 아닙니다. 딥러닝 쪽이 낙상을 더 많이 잡기는 했는데, 아무도 없는 빈 방을 낙상이라고 부르는 일이 있었습니다. 그런 모델은 못 쓴다고 봤습니다." },
  { q: "추론은 어디서 합니까?",
    a: "서버에서 합니다. 기기는 값만 올립니다. 대표 기기에 쓴 칩이 ESP32라 무거운 모델을 못 올리고, 서버에서 돌리면 모델을 바꿔도 기기를 다시 굽지 않아도 됩니다." },
  { q: "낙상을 못 잡는 경우는 없습니까?",
    a: "있습니다. 실제 낙상 백 번 중에 여든두 번을 잡습니다. 대신 낙상이라고 말한 것 중에서는 아흔일곱 번이 진짜라 헛경보는 거의 없습니다. 놓치는 쪽을 줄이는 게 다음 과제고, 사람을 더 모아서 다시 학습하려고 합니다." },
  { q: "처음 보는 사람에게도 됩니까?",
    a: "지금은 같은 방식으로 찍은 세 사람 안에서는 잘 넘어갑니다. 사람을 통째로 빼고 채점하면 떨어집니다. 자료가 더 필요한 부분이고, 저희가 확인한 한계입니다." },
  { q: "사생활은 정말 안전합니까?",
    a: "집 안에서는 아무것도 찍지 않습니다. 카메라도 마이크도 없습니다. 밖으로 나가는 건 지금 상태 한 줄하고 사건 몇 줄이고, 이름이나 주소는 나가지 않습니다." },
  { q: "카메라는 왜 학습에 썼습니까?",
    a: "정답을 붙이려고 썼습니다. 어떤 동작인지 사람이 일일이 적는 대신, 폰 카메라의 자세 인식(MediaPipe)이 관절을 읽어서 라벨을 자동으로 만들었습니다. 영상은 저장하지 않고 라벨만 남겼습니다. 학습이 끝나면 카메라는 빠지고, 제품에는 들어가지 않습니다." },
  { q: "발표 영상에 나오는 카메라 화면은 뭡니까?",
    a: "저희가 채점하려고 같이 찍어 둔 기록입니다. 판단이 맞았는지 눈으로 보시라고 왼쪽에 실제 모습, 가운데에 자세 인식을 붙였습니다. 오른쪽 앱에 뜬 글자는 그 화면을 전혀 보지 않고 Wi-Fi 와 레이더 값만으로 나온 결과입니다." },
  { q: "가격 20만 8천 원은 무엇을 기준으로 한 값입니까?",
    a: "방 세 곳에 모션 센서, 문 두 곳에 문열림 센서를 달았을 때입니다. 다나와에 올라온 판매가로 계산했습니다." },
  { q: "119에 자동으로 신고합니까?",
    a: "하지 않습니다. 기계가 알아서 거는 건 위험하다고 봤습니다. 대신 집 주소하고 지병이 적힌 신고서를 만들어 두고, 거는 건 사람이 합니다." },
];

export function ScriptSheet() {
  const total = pages.reduce((n, p) => n + p.sec, 0);
  const beats = pages.flatMap((p) => p.beats.map((b) => ({ ...b, no: p.no })));

  const [at, setAt] = useState({ started: false, slide: 0, step: 0 });
  const seen = useRef(0);
  const mine = useRef(false);
  const here = useRef<HTMLDivElement>(null);

  const tell = useCallback((where: { started: boolean; slide: number; step: number }) => {
    mine.current = true;
    setAt(where);
    void fetch("/api/deck", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(where),
      keepalive: true,
    }).then((r) => r.json()).then((j) => { seen.current = j.seq ?? seen.current; })
      .catch(() => { /* 잠깐 끊긴 것은 넘어간다 */ });
  }, []);

  // 발표 화면에서 넘긴 것도 여기서 따라간다.
  useEffect(() => {
    let alive = true;
    const pull = async () => {
      try {
        const r = await fetch("/api/deck", { cache: "no-store" });
        const j = await r.json();
        if (!alive || typeof j.seq !== "number" || j.seq <= seen.current) return;
        seen.current = j.seq;
        if (mine.current) { mine.current = false; return; }
        setAt({ started: !!j.started, slide: j.slide, step: j.step });
      } catch { /* 잠깐 끊긴 것은 넘어간다 */ }
    };
    void pull();
    const id = window.setInterval(pull, 250);
    return () => { alive = false; window.clearInterval(id); };
  }, []);

  const next = useCallback(() => {
    if (!at.started) { tell({ started: true, slide: 0, step: 0 }); return; }
    if (at.step < STEPS[at.slide] - 1) { tell({ started: true, slide: at.slide, step: at.step + 1 }); return; }
    if (at.slide >= SLIDE_COUNT - 1) return;
    tell({ started: true, slide: at.slide + 1, step: 0 });
  }, [at, tell]);

  const back = useCallback(() => {
    if (!at.started) return;
    if (at.step > 0) { tell({ started: true, slide: at.slide, step: at.step - 1 }); return; }
    if (at.slide === 0) { tell({ started: false, slide: 0, step: 0 }); return; }
    const s = at.slide - 1;
    tell({ started: true, slide: s, step: STEPS[s] - 1 });
  }, [at, tell]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (["ArrowRight", "PageDown", " "].includes(e.key)) { e.preventDefault(); next(); }
      if (["ArrowLeft", "PageUp"].includes(e.key)) { e.preventDefault(); back(); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [next, back]);

  // 지금 읽을 자리를 늘 화면 가운데에 둔다.
  useEffect(() => {
    here.current?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [at.slide, at.step, at.started]);

  const isHere = (b: { slide: number; step: number }) =>
    at.started && b.slide === at.slide && b.step === at.step;
  const done = beats.findIndex((b) => isHere(b));

  return (
    <main className={styles.sheet}>
      <header className={styles.head}>
        <h1>발표 대본</h1>
        <p>
          2026 피지컬 AI 시스템 개발 프로젝트 최종발표회 · 발표 7분, 질의응답 3분
          <br />
          여기서 넘기면 발표 화면도 같이 넘어갑니다. 좌우 화살표를 써도 됩니다.
          <br />
          합해서 {Math.floor(total / 60)}분 {total % 60}초입니다.
        </p>
      </header>

      <div className={styles.bar}>
        <button type="button" onClick={back}>이전</button>
        <span>{done >= 0 ? `${done + 1} / ${beats.length}` : "시작 전"}</span>
        <button type="button" onClick={next} data-main>다음</button>
      </div>

      {pages.map((p) => (
        <section className={styles.page} key={p.no}>
          <div className={styles.meta}>
            <b>{p.no}</b>
            <span>{p.at}</span>
            <small>{p.sec}초</small>
          </div>
          <div className={styles.body}>
            <h2>{p.title}</h2>
            {p.beats.map((b, i) => (
              <div
                className={styles.beat}
                key={i}
                data-here={isHere(b)}
                ref={isHere(b) ? here : undefined}
                onClick={() => tell({ started: true, slide: b.slide, step: b.step })}
              >
                {b.cue && <span className={styles.cue}>{b.cue}</span>}
                {b.lines.map((l) => <p key={l}>{l}</p>)}
              </div>
            ))}
          </div>
        </section>
      ))}

      <section className={styles.qna}>
        <h2>질의응답에 나올 만한 것</h2>
        {qna.map((x) => (
          <div key={x.q}>
            <h3>{x.q}</h3>
            <p>{x.a}</p>
          </div>
        ))}
      </section>

      <footer className={styles.foot}>
        숫자는 전부 저장소의 실제 값에서 가져왔습니다. 확인되지 않은 수치는 넣지 않았습니다.
      </footer>
    </main>
  );
}
