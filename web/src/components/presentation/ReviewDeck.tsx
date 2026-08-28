"use client";

import Image from "next/image";

import { useCallback, useEffect, useRef, useState } from "react";
import gsap from "gsap";
import { animate, stagger } from "animejs";
import shell from "./deck.module.css";
import { FloorPlan } from "./FloorPlan";
import styles from "./review.module.css";
import { SLIDE_COUNT, STEPS } from "./deckMap";

const slideNames = ["팀", "표지", "사고", "해결", "설치", "앱", "질문", "원리", "수집", "모델", "검증", "총정리", "시연", "마무리"];
// 쪽수 옆에 붙는 장 이름. 지금 어디쯤인지 보이라고 둔다.
const chapters = ["", "", "문제", "제품", "설치", "앱", "원리", "원리", "수집", "모델", "검증", "정리", "시연", ""];
// 표지와 마무리는 배경을 어둡게 깔아 발표의 앞뒤를 묶는다.
const darkSlides = new Set([0, 1, 6, 13]);

/* 화면에 찍히는 쪽수. 2장 안에서 현황은 02, 기사부터 대안까지는 한 흐름이라 03 으로 묶는다. */
const TOTAL_PAGES = 14;
function pageNo(slide: number, step: number) {
  if (slide <= 1) return slide;
  if (slide === 2) return step === 0 ? 2 : 3;
  return slide + 1;
}

// 실제로 기사를 확인하고 내용을 요약한 것만 싣는다. 제목만 보고 지어내지 않는다.
const headlines = [
  { title: "내가 옷 갈아입는 모습이 음란물사이트에?…'홈캠' 12만대 해킹 충격", press: "서울신문", when: "2025.12",
    kind: "홈캠",
    summary: "집 안을 보려고 단 홈캠 12만여 대가 뚫렸다. 찍힌 안방 영상은 해외 사이트에서 건당 10~15달러에 팔렸다." },
  { title: "IP캠에 담긴 사생활 180여 건 무단 유출…불법 음란사이트 유포", press: "SBS", when: "2025.11",
    kind: "IP캠",
    summary: "한 피해자의 안방은 2년 넘게 찍혔고 영상 30여 건이 퍼졌다. 중국 사이트가 한 건에 10~15달러를 받고 팔았다." },
  { title: "IP카메라 12만대 해킹…가정집 영상 불법 판매 4명 검거", press: "뉴스1", when: "2025.11",
    kind: "홈캠",
    summary: "해킹 영상으로 성착취물을 만들어 판 4명이 잡혔다. 이들이 올린 것이 한 사이트 1년 치 게시물의 62%였다." },
  { title: "[단독] 중국 해커, 국내 IP 카메라 해킹… 4,500개 사생활 영상 노출", press: "보안뉴스", when: "2024.10",
    kind: "IP카메라",
    summary: "중국 해커가 국내 IP카메라 4,500여 대를 뚫어 알몸과 욕실 영상을 텔레그램에 뿌리고, 고화질은 따로 팔았다." },
  { title: "'40만 가구 월패드 해킹, 영상 유포' 보안전문가 법정구속", press: "파이낸셜뉴스", when: "2024.05",
    kind: "월패드",
    summary: "숙박업소 공용 와이파이를 거쳐 638개 단지 서버에 들어갔다. 40만 가구를 찍어 사진 40만 장을 남기고 징역 4년을 받았다." },
  { title: "Ecovacs home robots can be hacked to spy on their owners", press: "TechCrunch", when: "2024.08",
    kind: "로봇청소기",
    summary: "블루투스로 130 m 밖에서 접속해 PIN을 우회하면 카메라와 마이크가 켜진다. DEF CON 32 에서 공개됐다." },
  { title: "6개월간 '아기방 홈캠' 몰래 본 시모…\"싸우고 스킨십도 했는데\"", press: "머니투데이", when: "2026.06",
    kind: "홈캠",
    summary: "아기를 보려고 단 홈캠이었다. 해킹이 아니라 계정을 아는 가족이 6개월간 부부의 침실을 들여다봤다." },
  { title: "IP카메라 해킹해 만든 성착취물 판매한 범죄자들 잡혀", press: "보안뉴스", when: "2025.07",
    kind: "IP카메라",
    summary: "한 명은 6만 3천 대, 다른 한 명은 7만 대를 뚫었다. 만든 파일 545개와 648개를 팔아 3,500만 원과 1,800만 원을 챙겼다." },
  { title: "IP 카메라 1,600여 대 또 해킹... 사생활 침해 언제까지?", press: "보안뉴스", when: "2024.09",
    kind: "IP카메라",
    summary: "비밀번호를 기계로 맞혀 1,600여 대를 장악했다. 대부분 초기 비밀번호를 그대로 쓰던 가정집과 학원의 중국산 CCTV였다." },
  { title: "Robot Vacuums Hacked To Spy On Their Owners", press: "Kaspersky", when: "2024.10",
    kind: "로봇청소기",
    summary: "미국 미네소타와 캘리포니아, 텍사스에서 로봇청소기가 제멋대로 움직이며 욕설을 내뱉었다. 공격자는 카메라 영상까지 실시간으로 봤다." },
  { title: "표적 식별부터 물리적 공격까지… IP 카메라 해킹의 섬뜩한 진화", press: "보안뉴스", when: "2025.03",
    kind: "IP카메라",
    summary: "이제는 사생활 문제만이 아니다. 전쟁 지역에서 병력 이동을 파악하고 표적을 고르는 데 IP 카메라 영상이 동원되고 있다." },
];



/** step 이 at 에 닿으면 나타난다. 자리는 처음부터 잡아 두어 화면이 튀지 않는다. */
function Reveal({ at, step, className, children }: {
  at: number; step: number; className?: string; children: React.ReactNode;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const open = step >= at;

  useEffect(() => {
    if (!open || !ref.current || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const shown = animate(ref.current, { opacity: [0, 1], y: [24, 0], duration: 640, ease: "out(4)" });
    return () => { shown.revert(); };
  }, [open]);

  return (
    <div ref={ref} className={`${styles.reveal}${className ? ` ${className}` : ""}`} data-open={open}>
      {children}
    </div>
  );
}

/** 0 에서 목표값까지 올라간다.
 *  앞을 숫자 폭 공백(U+2007)으로 채워 글자 수를 최종값과 항상 같게 만든다.
 *  그래서 자릿수가 늘어도 뒤에 붙는 단위가 밀리지 않는다. */
function CountUp({ to, active, decimals = 0 }: { to: number; active: boolean; decimals?: number }) {
  const [n, setN] = useState(0);
  const fmt = (v: number) =>
    v.toLocaleString("ko-KR", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  const shown = fmt(n).padStart(fmt(to).length, "\u2007");

  useEffect(() => {
    if (!active) { setN(0); return; }
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) { setN(to); return; }
    const begin = performance.now();
    let raf = 0;
    const tick = (now: number) => {
      const t = Math.min((now - begin) / 1100, 1);
      setN(to * (1 - Math.pow(1 - t, 3)));
      if (t < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [to, active, decimals]);

  // 숫자와 채움 공백은 같은 폭 칸에 하나씩 넣는다. 글자마다 폭이 다른 글꼴에서도 안 흔들린다.
  return (
    <span className={styles.count}>
      {[...shown].map((ch, i) =>
        /[\d\u2007]/.test(ch)
          ? <span key={i} className={styles.countCh}>{ch}</span>
          : <span key={i}>{ch}</span>,
      )}
    </span>
  );
}

function Brand() {
  return (
    <div className={shell.brand} aria-label="Team Grounding">
      <span className={shell.brandMark} aria-hidden="true"><i /><i /><i /><i /></span>
      <span>Team Grounding</span>
    </div>
  );
}

function TeamSlide() {
  const members = ["이지훈", "박세은", "나민교", "이건"];
  return (
    <div className={styles.team}>
      <div className={styles.teamLogo} data-anime>
        <Image src="/present/pknu-logo.png" alt="국립부경대학교" width={2680} height={493} priority />
      </div>
      <p className={styles.teamProgram} data-anime>
        2026 피지컬 AI 시스템 개발 프로젝트<br />
        <span>국립부경대학교 공학교육혁신센터 주관</span>
      </p>
      <h1 className={styles.teamName} data-anime>Team Grounding</h1>

      <div className={styles.teamFoot} data-anime>
        <ul className={styles.teamMembers}>
          {members.map((name) => <li key={name}>{name}</li>)}
        </ul>
        <p className={styles.teamMajor}>국립부경대학교 정보융합대학 전자공학전공</p>
      </div>
    </div>
  );
}

function CoverSlide() {
  return (
    <div className={styles.cover}>
      <div className={styles.coverCopy}>
        <span className={styles.topicBadge} data-anime>IoT</span>
        <h1 className={styles.coverTitle} data-anime>카메라 없는 비접촉 돌봄 센서</h1>
        <p className={styles.coverDefine} data-anime>Wi-Fi CSI + 24 GHz Radar 기반 재실·활동·낙상 추정 시스템</p>
      </div>
      <p className={styles.coverPresenter} data-anime>
        <span>발표자</span>
        <small>국립부경대학교 정보융합대학 전자공학전공</small>
        <b>이지훈</b>
      </p>
    </div>
  );
}

function HeadlineStream() {
  const box = useRef<HTMLDivElement>(null);

  // 가운데를 지나는 기사에만 초점이 맞는다. 멀어질수록 흐려지고 조금 작아진다.
  useEffect(() => {
    const root = box.current;
    if (!root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const cards = Array.from(root.querySelectorAll<HTMLElement>("[data-card]"));
    let raf = 0;

    const tick = () => {
      const rect = root.getBoundingClientRect();
      const mid = rect.top + rect.height / 2;
      const reach = rect.height / 2 || 1;
      for (const card of cards) {
        const b = card.getBoundingClientRect();
        const d = Math.min(Math.abs(b.top + b.height / 2 - mid) / reach, 1);
        card.style.opacity = String(1 - d * 0.72);
        card.style.transform = `scale(${1 - d * 0.07})`;
      }
      raf = requestAnimationFrame(tick);
    };

    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);

  return (
    <div className={styles.stream} ref={box}>
      <div className={styles.streamTrack}>
        {[...headlines, ...headlines].map((item, i) => (
          <article className={styles.streamCard} data-card key={`${item.title}-${i}`}>
            <p>{item.title}</p>
            <small><b>{item.kind}</b>{item.summary}</small>
            <footer><span>{item.press}</span><span>{item.when}</span></footer>
          </article>
        ))}
      </div>
    </div>
  );
}

const alternatives = [
  { name: "홈캠", price: "34,860원", knows: "찍히는 곳은 전부", flaw: "그래서 뚫립니다", warn: true },
  { name: "모션 센서", price: "53,100원", knows: "움직임이 있었다", flaw: "쓰러져 안 움직이면 빈 방과 똑같습니다" },
  { name: "문열림 센서", price: "24,600원", knows: "문이 열렸다", flaw: "열고 닫으면 안에 있어도 나간 걸로 압니다" },
];

function IncidentSlide({ step }: { step: number }) {
  const cardsRef = useRef<HTMLDivElement>(null);
  const nowRef = useRef<HTMLDivElement>(null);
  const shown = step >= 3;

  // 첫 박자: 세 수치가 하나씩 올라온다.
  useEffect(() => {
    const root = nowRef.current;
    if (step !== 0 || !root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    // 다른 장과 달리 옆에서 밀려 들어온 뒤 숫자만 한 번 더 커진다.
    const cards = Array.from(root.querySelectorAll<HTMLElement>("[data-status]"));
    const slide = animate(cards, {
      opacity: [0, 1], x: [-44, 0], duration: 900,
      delay: stagger(230, { start: 220 }), ease: "out(5)",
    });
    const pop = animate(Array.from(root.querySelectorAll<HTMLElement>("[data-status] strong")), {
      scale: [.72, 1], duration: 720,
      delay: stagger(230, { start: 420 }), ease: "out(6)",
    });
    return () => { slide.revert(); pop.revert(); };
  }, [step]);

  // 대표 기사 층이 실제로 보일 때 왼쪽 띠가 위에서 아래로 그어진다.
  const featuredOn = step >= 1 && !shown;
  useEffect(() => {
    if (!featuredOn || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const bar = document.querySelector<HTMLElement>("[data-bar]");
    if (!bar) return;
    const facts = Array.from(document.querySelectorAll<HTMLElement>("[data-fact]"));
    const run = animate(bar, {
      scaleY: [0, 1], duration: 820, delay: 240, ease: "out(3)",
      onComplete: () => { bar.style.transform = ""; bar.style.scale = ""; },
    });
    const num = facts.length
      ? animate(facts, {
          opacity: [0, 1], y: [16, 0], duration: 560,
          delay: stagger(110, { start: 620 }), ease: "out(4)",
        })
      : null;
    return () => { run.revert(); num?.revert(); };
  }, [featuredOn]);

  // 기사가 물러난 뒤에 카드가 하나씩 올라온다. 두 층이 겹쳐 있어 화면이 튀지 않는다.
  useEffect(() => {
    const root = cardsRef.current;
    if (!shown || !root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const run = animate(Array.from(root.querySelectorAll<HTMLElement>("[data-alt-card]")), {
      opacity: [0, 1], y: [34, 0], scale: [.94, 1],
      duration: 820, delay: stagger(210, { start: 320 }), ease: "out(5)",
    });
    return () => { run.revert(); };
  }, [shown]);

  return (
    <div className={styles.incident}>
      <h2 className={styles.slideTitle} data-anime>
        {step === 0 ? (
          <>혼자 계신 분은 늘었는데<br /><em>지키는 방법은 그대로입니다.</em></>
        ) : (
          <>안부를 확인하려고 단 카메라가<br /><em>사생활까지 내보냅니다.</em></>
        )}
      </h2>

      <div className={styles.incidentSwap}>
        <div className={styles.swapLayer} data-on={step === 0}>
          <div className={styles.statusNow} ref={nowRef}>
            <div className={styles.statusCards}>
              <article data-status>
                <span className={styles.statusQ}>65세 이상 인구 중 혼자 사는 비율</span>
                <strong>23.6%</strong>
                <p>역대 최고</p>
                <cite>통계청 · 2025.05</cite>
              </article>
              <article data-status>
                <span className={styles.statusQ}>정부가 설치해준 장치</span>
                <strong className={styles.statusWord}>버튼식 응급벨<br />적외선 감지기</strong>
                <p>30만 가구에 설치</p>
                <cite>보건복지부 응급안전안심서비스</cite>
              </article>
              <article data-status data-warn>
                <span className={styles.statusQ}>그 장치가 한 해 동안 한 일</span>
                <strong>35만 건</strong>
                <p>&lsquo;움직임이 없다&rsquo;는 신호로 사람이 직접 확인</p>
                <cite>보건복지부 · 2025년 집계</cite>
              </article>
            </div>
            <p className={styles.statusNote} data-status>
              움직였는지 아닌지만 압니다.<br /><b>걷는지, 앉았는지, 쓰러졌는지는 구분하지 못합니다.</b>
            </p>
          </div>
        </div>

        <div className={styles.swapLayer} data-on={step >= 1 && !shown}>
          <div className={styles.incidentStage}>
            <article className={styles.featured} data-anime>
              <i className={styles.featuredBar} data-bar aria-hidden="true" />
              <header><span>대표 사례</span><span>서울신문 · 2025.12.07</span></header>
              <h3>홈캠 12만 대가 뚫렸고,<br />안방 영상은 건당 10달러에 팔렸습니다.</h3>
              <p className={styles.featuredSummary}>
                집 안을 보려고 단 홈캠 12만여 대가 해킹됐습니다. 찍힌 안방 영상은 해외 사이트에서
                건당 10~15달러에 거래됐고, 성착취물로 만들어져 유포됐습니다.
                한 피해자의 집은 2년 넘게 찍혔지만 본인은 끝까지 몰랐습니다.
                뚫린 경로도 특별하지 않았습니다. 초기 비밀번호를 바꾸지 않은 카메라가 대부분이었고,
                영상을 팔던 4명이 검거됐습니다.
              </p>
              <dl>
                <div data-fact><dt>뚫린 홈캠</dt><dd>12만여 대</dd></div>
                <div data-fact><dt>유포된 영상</dt><dd>180여 건</dd></div>
                <div data-fact><dt>거래 가격</dt><dd>건당 10~15달러</dd></div>
                <div data-fact><dt>촬영 기간</dt><dd>한 집에서 2년 이상</dd></div>
              </dl>
            </article>

            <Reveal at={2} step={step} className={styles.streamWrap}>
              <p className={styles.streamLabel}>이 밖에도 계속 나옵니다</p>
              <HeadlineStream />
            </Reveal>
          </div>
        </div>

        <div className={styles.swapLayer} data-on={shown} ref={cardsRef}>
          <div className={styles.altBlock}>
            <p className={styles.altLead} data-alt-card>지금 고를 수 있는 건 둘 중 하나뿐입니다.</p>
            <div className={styles.altCards}>
              {alternatives.map((row) => (
                <div className={styles.altCard} key={row.name} data-alt-card data-warn={row.warn ?? false}>
                <header>
                  <span>{row.name}</span>
                  <b>{row.price}<sup>*</sup></b>
                </header>
                <strong>{row.knows}</strong>
                <p>{row.flaw}</p>
              </div>
              ))}
            </div>
            <p className={styles.altPunch} data-alt-card>
              믿고 켜 둘 수 있으면서 쓰러진 걸 알아채는 건, 아직 없습니다.
            </p>
            <p className={styles.altFoot} data-alt-card>
<sup>*</sup> TP-Link Tapo C200, 필립스 Hue 모션 센서, 스마트싱스 문열림센서의 다나와 최저가입니다.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

const outcomes = [
  { name: "재실", detail: "방 안에 사람이 있는지" },
  { name: "활동", detail: "걷기 · 앉기 · 눕기 · 뛰기" },
  { name: "낙상 의심", detail: "쓰러진 뒤 정지가 이어지는지" },
  { name: "호흡", detail: "분당 호흡수" },
  { name: "수면", detail: "자는 중인지 뒤척이는지" },
];

// 세 단계를 한 자리에서 갈아 끼운다. 설명문은 지워지지 않고 아래에 쌓인다.
const solveCaptions = [
  "카메라 없이 이 다섯 가지를 압니다.",
  "기기 한 대는 이렇게 만들어집니다.",
  "네 대면 집 하나가 통째로 들어옵니다.",
  "값은 기존 센서를 다 다는 것의 절반입니다.",
];

/** 무대 한 칸. 켜질 때만 떠오르고, 꺼져도 안에서는 계속 움직인다. */
function SolveScene({ on, children }: { on: boolean; children: React.ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el || !on || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const run = animate(el, {
      opacity: [0, 1], scale: [.955, 1], y: [24, 0],
      duration: 620, ease: "out(4)",
      onComplete: () => { el.style.opacity = ""; el.style.transform = ""; el.style.translate = ""; el.style.scale = ""; },
    });
    return () => { run.revert(); };
  }, [on]);

  return <div className={styles.solveScene} data-on={on} ref={ref}>{children}</div>;
}

function SolutionSlide({ step }: { step: number }) {
  const cards = useRef<HTMLDivElement>(null);
  const price = useRef<HTMLDivElement>(null);
  const build = useRef<HTMLVideoElement>(null);
  const [built, setBuilt] = useState(false);

  // 조립 영상은 그 박자에 들어올 때 처음부터 한 번 돈다. 끝나면 완제품 모습으로 바뀐다.
  useEffect(() => {
    const v = build.current;
    if (!v) return;
    if (step === 1) { setBuilt(false); v.currentTime = 0; v.playbackRate = 1.9; void v.play(); } else { v.pause(); }
  }, [step]);

  // 3단계에 들어오면 두 막대가 왼쪽에서 자란다.
  useEffect(() => {
    const root = price.current;
    if (step !== 3 || !root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const bars = Array.from(root.querySelectorAll<HTMLElement>("[data-vsbar]"));
    const run = animate(bars, {
      scaleX: [0, 1], duration: 980, delay: stagger(220, { start: 420 }), ease: "out(4)",
      onComplete: () => bars.forEach((b) => { b.style.transform = ""; b.style.scale = ""; }),
    });
    return () => { run.revert(); };
  }, [step]);
  useEffect(() => {
    const root = cards.current;
    if (!root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const run = animate(Array.from(root.querySelectorAll<HTMLElement>("[data-outcome]")), {
      opacity: [0, 1], y: [46, 0], rotateX: [-26, 0], scale: [.94, 1],
      duration: 900, delay: stagger(230, { start: 260 }), ease: "out(5)",
    });
    // 첫 설명문은 카드 다섯 개가 다 뜬 뒤에 따라 나온다.
    const late = document.querySelector<HTMLElement>('[data-late="true"]');
    const tail = late
      ? animate(late, {
          opacity: [0, 1], y: [14, 0], duration: 620, delay: 1620, ease: "out(4)",
          onComplete: () => { late.style.opacity = ""; late.style.transform = ""; late.style.translate = ""; },
        })
      : null;
    return () => { run.revert(); tail?.revert(); };
  }, []);

  return (
    <div className={styles.solve}>
      <h2 className={styles.slideTitle} data-anime>그 빈자리를, <em>GroundingSense</em>가 채웁니다.</h2>

      <div className={styles.solveStage}>
        {/* 1단계 · 무엇을 아는가 */}
        <SolveScene on={step === 0}>
          <div className={styles.outcomes} ref={cards}>
            {outcomes.map((o) => (
              <div className={styles.outcome} key={o.name} data-outcome>
                <strong>{o.name}</strong>
                <span>{o.detail}</span>
              </div>
            ))}
          </div>
        </SolveScene>

        {/* 2단계 · 기기가 어떻게 생겼는가. 케이스에 보드와 안테나가 들어가 완제품이 된다. */}
        <SolveScene on={step === 1}>
          <div className={styles.nodeRow}>
            <div className={styles.nodeStage}>
              <video ref={build} className={styles.nodeClip} data-on={!built}
                     src="/present/node-assembly.mp4" muted playsInline
                     onEnded={() => setBuilt(true)}
                     aria-label="케이스에 보드와 안테나가 들어가 완제품이 되는 모습" />
              {/* 조립이 끝나면 완제품 모습으로 넘어간다. */}
              <Image className={styles.nodeShot} data-on={built} src="/present/node-hero.png"
                     alt="다 만들어진 노드" width={1656} height={947} />
            </div>
            <ul className={styles.nodeParts}>
              <li><b>케이스</b><span>3D 프린터로 뽑습니다</span></li>
              <li><b>보드</b><span>Wi-Fi 칩과 레이더 한 장</span></li>
              <li><b>안테나</b><span>옆으로 뺐습니다</span></li>
            </ul>
          </div>
        </SolveScene>

        {/* 3단계 · 얼마나 넓게. 감춰져 있어도 평면도는 계속 돈다. */}
        <SolveScene on={step === 2}>
            <div className={styles.coverRow}>
              <div className={styles.coverText}>
                <div className={styles.coverStat}>
                  <strong>50 m²</strong>
                  <span>전용 46 m² 국민임대가 이 안에 들어옵니다<sup>*</sup></span>
                </div>
                <p className={styles.coverFoot2}><b>*</b>네 귀퉁이에 두면 방 한가운데가 가장 멉니다.
                  대각선 10 m 까지, 7 m × 7 m 방이 기준입니다. 레이더 규격은 6 m 인데 5 m 로 낮춰 잡았습니다.</p>
              </div>
              <figure className={styles.planFigure}><FloorPlan /></figure>
            </div>
        </SolveScene>

        {/* 4단계 · 얼마에 */}
        <SolveScene on={step === 3}>
            <div className={styles.priceRow} ref={price}>
              <div className={styles.priceMain}>
                <div><strong><CountUp to={2.4} active={step >= 3} decimals={1} />만 원</strong><span>노드 1대</span></div>
                <div><strong>약 <CountUp to={10} active={step >= 3} />만 원</strong><span>4대 한 세트</span></div>
              </div>
              <div className={styles.vs}>
                <div className={styles.vsRow} data-us="false">
                  <span className={styles.vsName}>기존 센서로 같은 집</span>
                  <i data-vsbar style={{ width: "100%" }} />
                  <b>208,500원</b>
                  <small>아는 것 2가지</small>
                </div>
                <div className={styles.vsRow} data-us="true">
                  <span className={styles.vsName}>GroundingSense</span>
                  <i data-vsbar style={{ width: "48%" }} />
                  <b>약 100,000원</b>
                  <small>아는 것 5가지</small>
                </div>
                <p className={styles.vsNote}>
                  방 3곳에 모션 센서, 문 2곳에 문열림 센서를 달았을 때 기준<sup>*</sup>
                </p>
              </div>
            </div>
        </SolveScene>
      </div>

      <ol className={styles.solveCaps}>
        {solveCaptions.map((line, i) => (
          <li key={line} data-on={step >= i} data-now={step === i} data-late={i === 0}>
            <b>{i + 1}</b>{line}
          </li>
        ))}
      </ol>
    </div>
  );
}

// 5페이지. 꽂고, 앱이 알아서 잡고, 스스로 기준을 잡고, 바로 지켜본다.
// 앱은 블루투스로 노드를 찾은 뒤, 그 폰이 붙어 있는 Wi-Fi 정보를 그대로 허브에 넣는다.
// 오른쪽은 1·3번이 평면도, 2번이 아이폰 화면, 4번이 실제로 도는 앱 영상이다.
const watchBeats = [
  { icon: "plug", title: "콘센트에 꽂습니다",
    line: "네 귀퉁이에 한 대씩. 그중 한 대가 대표를 맡습니다.",
    note: "기기 4대" },
  { icon: "wifi", title: "앱이 알아서 잡습니다",
    line: "블루투스로 대표 기기를 찾아 집 Wi-Fi 목록을 띄웁니다. 비밀번호만 넣으면, 값이 올라오는 것까지 앱이 스스로 확인합니다.",
    note: "주소도 코드도 안 칩니다" },
  { icon: "room", title: "스스로 기준을 잡습니다",
    line: "아무도 없는 방을 몇 분 재 둡니다.",
    note: "자동" },
  { icon: "bell", title: "바로 지켜봅니다",
    line: "모델이 걷는지 앉았는지 쓰러졌는지 가려 냅니다.",
    note: "설치 끝" },
];

/** 걸음마다 붙는 작은 그림. 선으로만 그려 프로젝터에서도 뭉개지지 않는다. */
function StepIcon({ name }: { name: string }) {
  const common = { fill: "none", stroke: "currentColor", strokeWidth: 1.9, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  return (
    <svg viewBox="0 0 32 32" className={styles.setupIcon} aria-hidden="true">
      {name === "plug" && (
        <g {...common}>
          <path d="M12 4v6M20 4v6" />
          <path d="M8 10h16v3a8 8 0 0 1-8 8 8 8 0 0 1-8-8z" />
          <path d="M16 21v7" />
        </g>
      )}
      {name === "lead" && (
        <g {...common}>
          <circle cx="7" cy="7" r="2.4" />
          <circle cx="25" cy="7" r="2.4" />
          <circle cx="7" cy="25" r="2.4" />
          <circle cx="24" cy="22" r="5.4" />
          <path d="M9 8.6 20.5 18M23 9.2l.6 7.5M9.4 23.2 18.7 22" />
        </g>
      )}
      {name === "wifi" && (
        <g {...common}>
          <path d="M4.5 12.5a17 17 0 0 1 23 0" />
          <path d="M9 17.6a11 11 0 0 1 14 0" />
          <path d="M13.4 22.6a5 5 0 0 1 5.2 0" />
          <circle cx="16" cy="26.6" r="1.3" fill="currentColor" stroke="none" />
        </g>
      )}
      {name === "room" && (
        <g {...common}>
          <rect x="4.5" y="6.5" width="23" height="19" rx="2.5" />
          <path d="M4.5 16.5h9M13.5 6.5v10" strokeDasharray="3 3" />
        </g>
      )}
      {name === "bell" && (
        <g {...common}>
          <rect x="9.5" y="3.5" width="13" height="25" rx="3" />
          <path d="M13.5 24.5h5" />
          <path d="M14 10.5h4M12.6 14h6.8" />
        </g>
      )}
    </svg>
  );
}

function ArchitectureSlide({ step }: { step: number }) {
  const list = useRef<HTMLOListElement>(null);
  const planRef = useRef<HTMLElement>(null);
  const clip = useRef<HTMLVideoElement>(null);

  // 마지막 박자에 들어오면 영상을 처음부터 튼다.
  useEffect(() => {
    const v = clip.current;
    if (!v) return;
    if (step >= 3) { v.currentTime = 0; void v.play(); } else { v.pause(); }
  }, [step]);
  // 1번은 꽂기만 한 평면도, 3번은 기준을 재는 평면도, 2·4번은 폰이다.
  const planState = step === 2 ? 1 : 0;
  const showPlan = step === 0 || step === 2;

  // 들어올 때 평면도가 자리를 잡는다.
  useEffect(() => {
    const el = planRef.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const run = animate(el, {
      opacity: [0, 1], scale: [.9, 1], duration: 820, delay: 200, ease: "out(4)",
      onComplete: () => { el.style.opacity = ""; el.style.transform = ""; el.style.scale = ""; },
    });
    return () => { run.revert(); };
  }, []);

  // 새 박자가 열릴 때마다 그 줄이 밀려 들어오고, 그림과 꼬리표가 뒤따라 튄다.
  useEffect(() => {
    const root = list.current;
    if (!root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const row = root.querySelectorAll<HTMLElement>("[data-beatrow]")[step];
    if (!row) return;
    const tile = row.querySelector<HTMLElement>("[data-tile]");
    const note = row.querySelector<HTMLElement>("[data-note]");
    const runs = [
      animate(row, {
        opacity: [0, 1], x: [-46, 0], scale: [.97, 1], duration: 700, delay: 120, ease: "out(5)",
        onComplete: () => { row.style.opacity = ""; row.style.transform = ""; row.style.translate = ""; row.style.scale = ""; },
      }),
      tile && animate(tile, {
        scale: [.4, 1], rotate: [-18, 0], duration: 720, delay: 300, ease: "out(6)",
        onComplete: () => { tile.style.transform = ""; tile.style.scale = ""; tile.style.rotate = ""; },
      }),
      note && animate(note, {
        opacity: [0, 1], scale: [.7, 1], duration: 520, delay: 440, ease: "out(6)",
        onComplete: () => { note.style.opacity = ""; note.style.transform = ""; note.style.scale = ""; },
      }),
    ].filter(Boolean) as { revert: () => void }[];
    return () => { runs.forEach((r) => r.revert()); };
  }, [step]);

  return (
    <div className={styles.watch}>
      <h2 className={styles.slideTitle} data-anime>사서 꽂는 것으로 <em>끝납니다.</em></h2>

      <div className={styles.watchRow}>
        <ol className={styles.watchList} ref={list}>
          {watchBeats.map((b, i) => (
            <li key={b.title} data-on={step >= i} data-now={step === i} data-beatrow>
              <span className={styles.watchTile} data-tile><StepIcon name={b.icon} /></span>
              <div>
                <strong>{b.title}</strong>
                <p>{b.line}</p>
              </div>
              <span className={styles.watchNote} data-note>{b.note}</span>
            </li>
          ))}
        </ol>

        {/* 한 자리에 하나만 둔다. 꽂을 때는 집, 그 뒤로는 폰이다. */}
        <div className={styles.watchStage}>
          <figure className={styles.watchPlan} ref={planRef} data-on={showPlan}>
            <FloorPlan state={planState} />
          </figure>

          <div className={styles.device} data-on={!showPlan}>
            <span className={styles.deviceGlow} aria-hidden="true" />
            <div className={styles.deviceScreen}>
              <Image className={styles.shot} data-state={step === 1 ? "now" : step > 1 ? "past" : "next"}
                     src="/present/app/app-02-linked.png" alt="연결이 끝난 화면" width={1206} height={2622} priority />
              {/* 마지막 박자는 그림이 아니라 실제로 도는 앱을 찍은 것이다. */}
              <video ref={clip} className={styles.shot} data-state={step >= 3 ? "now" : "next"}
                     src="/present/app/app-run.mp4" muted loop playsInline
                     aria-label="앱이 실제로 도는 모습" />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// 원리로 넘어가기 전 한 박자. 무엇을 안 쓰고 무엇을 쓰는지만 크게 말한다.
const askOut = ["카메라", "마이크", "몸에 차는 기기"];

function AskSlide() {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = root.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const outs = animate(Array.from(el.querySelectorAll<HTMLElement>("[data-out]")), {
      opacity: [0, 1], y: [26, 0], duration: 620,
      delay: stagger(180, { start: 320 }), ease: "out(4)",
    });
    const bars = animate(Array.from(el.querySelectorAll<HTMLElement>("[data-strike]")), {
      scaleX: [0, 1], duration: 420, delay: stagger(180, { start: 620 }), ease: "out(3)",
    });
    const use = animate(Array.from(el.querySelectorAll<HTMLElement>("[data-use]")), {
      opacity: [0, 1], y: [34, 0], scale: [.92, 1], duration: 880, delay: 1320, ease: "out(5)",
    });
    return () => { outs.revert(); bars.revert(); use.revert(); };
  }, []);

  return (
    <div className={styles.ask} ref={root}>
      <h2 className={styles.slideTitle} data-anime>그럼 <em>무엇으로 압니까.</em></h2>

      <div className={styles.askRow}>
        {askOut.map((w) => (
          <span className={styles.askOut} key={w} data-out>
            {w}<i data-strike aria-hidden="true" />
          </span>
        ))}
      </div>

      <div className={styles.askUse} data-use>
        <span>대신 쓰는 것</span>
        <strong>전파의 흔들림</strong>
        <p>집 안을 도는 Wi-Fi 신호와, 기기마다 붙은 작은 레이더.<br />사람 몸에 부딪히면 그 값이 흔들리고,<br />어떻게 흔들렸는지로 지금 무엇을 하고 계신지 가려 냅니다.</p>
      </div>
    </div>
  );
}

// 원리 페이지. 재는 것 둘이 아래로 모여 모델로 들어간다.
const principles = [
  {
    tag: "측정 1",
    head: "Wi-Fi 신호",
    lines: ["기기 네 대가 서로 전파를 주고받습니다", "사람이 지나가면 그 전파가 흔들립니다", "이 흔들림을 초당 수백 번 읽습니다"],
    note: "CSI",
  },
  {
    tag: "측정 2",
    head: "24 GHz 레이더",
    lines: ["기기마다 작은 레이더가 붙어 있습니다", "사람까지의 거리와 움직임을 잽니다", "숨 쉬는 정도의 움직임까지 잡습니다"],
    note: "0.75 ~ 5 m",
  },
  {
    tag: "판단",
    head: "모델이 가릅니다",
    lines: ["두 값에서 특징 데이터를 뽑습니다", "그 데이터로 학습을 진행합니다", "행동을 분류할 수 있게 됩니다"],
    note: "걷기 · 앉기 · 눕기 · 낙상",
  },
];

function PrincipleSlide({ step }: { step: number }) {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = root.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const card = el.querySelectorAll<HTMLElement>("[data-prin]")[step];
    if (!card) return;
    const lines = Array.from(card.querySelectorAll<HTMLElement>("li"));
    const tag = card.querySelector<HTMLElement>("[class*=prinTag]");
    const head = card.querySelector<HTMLElement>("strong");
    const note = card.querySelector<HTMLElement>("em");
    const runs = [
      animate(card, {
        opacity: [0, 1], y: [40, 0], scale: [.95, 1], duration: 720, delay: 100, ease: "out(5)",
        onComplete: () => { card.style.opacity = ""; card.style.transform = ""; card.style.translate = ""; card.style.scale = ""; },
      }),
      tag && animate(tag, {
        opacity: [0, 1], scale: [.6, 1], duration: 520, delay: 260, ease: "out(6)",
        onComplete: () => { tag.style.opacity = ""; tag.style.transform = ""; tag.style.scale = ""; },
      }),
      head && animate(head, {
        opacity: [0, 1], y: [16, 0], duration: 560, delay: 340, ease: "out(4)",
        onComplete: () => { head.style.opacity = ""; head.style.transform = ""; head.style.translate = ""; },
      }),
      animate(lines, {
        opacity: [0, 1], x: [-18, 0], duration: 520,
        delay: stagger(170, { start: 480 }), ease: "out(4)",
        onComplete: () => lines.forEach((n) => { n.style.opacity = ""; n.style.transform = ""; n.style.translate = ""; }),
      }),
      note && animate(note, {
        opacity: [0, 1], y: [12, 0], duration: 520, delay: 1050, ease: "out(4)",
        onComplete: () => { note.style.opacity = ""; note.style.transform = ""; note.style.translate = ""; },
      }),
    ].filter(Boolean) as { revert: () => void }[];
    // 마지막 박자에서 두 줄기가 아래로 모인다.
    if (step === 2) {
      const paths = Array.from(el.querySelectorAll<SVGPathElement>("[data-join] path"));
      paths.forEach((p) => { const L = p.getTotalLength(); p.style.strokeDasharray = String(L); p.style.strokeDashoffset = String(L); });
      runs.push(animate(paths, {
        strokeDashoffset: 0, duration: 760, delay: stagger(140, { start: 120 }), ease: "out(3)",
      }));

    }
    return () => { runs.forEach((r) => r.revert()); };
  }, [step]);

  return (
    <div className={styles.prin} ref={root}>
      <h2 className={styles.slideTitle} data-anime>둘을 재서 <em>하나로 가릅니다.</em></h2>

      <div className={styles.prinTri}>
        <div className={styles.prinTop}>
          {principles.slice(0, 2).map((p, i) => (
            <div className={styles.prinCard} key={p.head} data-prin data-on={step >= i} data-now={step === i}>
              <span className={styles.prinTag}>{p.tag}</span>
              <strong>{p.head}</strong>
              <ul>{p.lines.map((l) => <li key={l}>{l}</li>)}</ul>
              <em>{p.note}</em>
            </div>
          ))}
        </div>

        <svg className={styles.prinJoin} viewBox="0 0 100 100" preserveAspectRatio="none"
             data-join data-on={step >= 2} aria-hidden="true">
          <path id="joinL" d="M 20 0 L 50 100" />
          <path id="joinR" d="M 80 0 L 50 100" />
          {/* 두 값이 아래로 흘러 내려가는 것을 점으로 보여 준다. */}
          <circle r="3.2" className={styles.prinDot}>
            <animateMotion dur="1.8s" repeatCount="indefinite" begin="0.4s">
              <mpath href="#joinL" />
            </animateMotion>
          </circle>
          <circle r="3.2" className={styles.prinDot}>
            <animateMotion dur="1.8s" repeatCount="indefinite" begin="1.1s">
              <mpath href="#joinR" />
            </animateMotion>
          </circle>
        </svg>

        <div className={styles.prinBottom}>
          <div className={styles.prinCard} data-prin data-on={step >= 2} data-now={step === 2}>
            <span className={styles.prinTag}>{principles[2].tag}</span>
            <strong>{principles[2].head}</strong>
            <ul>{principles[2].lines.map((l) => <li key={l}>{l}</li>)}</ul>
            <em>{principles[2].note}</em>
          </div>
        </div>
      </div>
    </div>
  );
}

const classes = [
  { key: "빈방", n: 283 }, { key: "낙상", n: 288 }, { key: "눕기", n: 250 },
  { key: "뛰기", n: 263 }, { key: "앉기", n: 284 }, { key: "가만히", n: 270 },
  { key: "걷기", n: 271 },
];
const MAX_N = 288;

// 수집 페이지. 세 사람을 따로 찍었고, 그 자료로 모델을 여럿 만들어 골랐다.
// 이 뼈대 영상 때문에 제품에도 카메라가 있는 줄 아는 분이 있어, 화면에 못을 박아 둔다.
const posePeople = [
  { src: "/present/demo/pose-1.mp4", name: "이건" },
  { src: "/present/demo/pose-2.mp4", name: "나민교" },
  { src: "/present/demo/pose-3.mp4", name: "박세은" },
];

function CollectSlide({ step }: { step: number }) {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = root.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const runs: { revert: () => void }[] = [];

    if (step === 0) {
      const cells = Array.from(el.querySelectorAll<HTMLElement>("[data-pose]"));
      runs.push(animate(cells, {
        opacity: [0, 1], y: [46, 0], scale: [.93, 1],
        duration: 860, delay: stagger(260, { start: 220 }), ease: "out(5)",
        onComplete: () => cells.forEach((n) => {
          n.style.opacity = ""; n.style.transform = ""; n.style.translate = ""; n.style.scale = "";
        }),
      }));
      // 자료를 빠르게 돌려 한 바퀴가 금방 보이게 한다.
      el.querySelectorAll<HTMLVideoElement>("[data-pose] video").forEach((v) => { v.playbackRate = 2.2; });
    }
    if (step === 1) {
      const nums = Array.from(el.querySelectorAll<HTMLElement>("[data-num]"));
      const bars = Array.from(el.querySelectorAll<HTMLElement>("[data-bar]"));
      runs.push(animate(nums, {
        opacity: [0, 1], y: [24, 0], duration: 640,
        delay: stagger(160, { start: 200 }), ease: "out(4)",
      }));
      runs.push(animate(bars, {
        scaleY: [0, 1], duration: 800, delay: stagger(90, { start: 620 }), ease: "out(6)",
        onComplete: () => bars.forEach((n) => { n.style.transform = ""; n.style.scale = ""; }),
      }));
    }
    return () => { runs.forEach((r) => r.revert()); };
  }, [step]);

  return (
    <div className={styles.collect} ref={root}>
      <h2 className={styles.slideTitle} data-anime>사람을 바꿔 가며 <em>직접 모았습니다.</em></h2>

      {step === 0 && (
        <>
          <div className={styles.poseRow}>
            {posePeople.map((p) => (
              <figure className={styles.poseCell} key={p.src} data-pose>
                <video src={p.src} autoPlay muted loop playsInline aria-label={`${p.name} 자세 자료`} />
              </figure>
            ))}
          </div>
          <div className={styles.footBlock}>
            <p className={styles.collectFoot}>
              세 사람이 같은 동작을 번갈아 하며 176번을 나눠 찍었습니다. 아무도 없는 방도 따로 찍었습니다.
            </p>
            <p className={styles.camNote}>
              <b>이 뼈대는 제품 화면이 아닙니다.</b> 자료를 모으는 동안에만 폰 카메라를 켜서,
              어떤 동작인지 자세 인식(MediaPipe)이 정답을 자동으로 달게 했습니다.
              영상은 저장도 전송도 하지 않았고, 학습이 끝나면 카메라는 빠집니다.
            </p>
          </div>
        </>
      )}

      {step === 1 && (
        <>
          <div className={styles.collectNums}>
            <div data-num><strong><CountUp to={176} active /></strong><span>녹화 세션</span></div>
            <div data-num><strong><CountUp to={1909} active /></strong><span>학습 창</span></div>
            <div data-num><strong><CountUp to={7} active /></strong><span>동작 종류</span></div>
          </div>
          <div className={styles.collectBars}>
            {classes.map((cl) => (
              <div key={cl.key}>
                <i data-bar style={{ height: `${(cl.n / MAX_N) * 100}%` }} />
                <b>{cl.n}</b>
                <span>{cl.key}</span>
              </div>
            ))}
          </div>
          <p className={styles.collectFoot}>한쪽으로 쏠리지 않게 동작마다 250창 넘게 맞췄습니다.</p>
        </>
      )}
    </div>
  );
}

// 여러 모델을 시험해 본 페이지. 여기 나오는 것이 최종본은 아니다.
function ModelSlide() {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = root.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const chips = Array.from(el.querySelectorAll<HTMLElement>("[data-mchip]"));
    const facts = Array.from(el.querySelectorAll<HTMLElement>("[data-mfact]"));
    const runs = [
      animate(chips, { opacity: [0, 1], scale: [.4, 1], duration: 420, delay: stagger(44, { start: 160 }), ease: "out(5)" }),
      animate(facts, { opacity: [0, 1], y: [20, 0], duration: 620, delay: stagger(170, { start: 760 }), ease: "out(4)" }),
    ];
    const v = el.querySelector<HTMLVideoElement>("video");
    if (v) v.playbackRate = 1.6;
    return () => { runs.forEach((r) => r.revert()); };
  }, []);

  return (
    <div className={styles.model} ref={root}>
      <h2 className={styles.slideTitle} data-anime>여러 개의 모델을 <em>시험해 봤습니다.</em></h2>

      <div className={styles.modelRow}>
        <div className={styles.modelLeft}>
          <div className={styles.mchips}>
            {Array.from({ length: 24 }).map((_, i) => (
              <span key={i} data-mchip data-pick={i === 9} />
            ))}
          </div>
          <p className={styles.mchipNote} data-mfact>
            같은 자료로 스무 개 넘게 학습해 두고 하나씩 붙여 봤습니다. 여기 보이는 것은 그중 하나입니다.
          </p>
          <div className={styles.mfacts}>
            <div data-mfact><strong>2,601</strong><span>낙상 학습에 쓴 창</span></div>
            <div data-mfact><strong>0.97</strong><span>낙상이라고 부른 것 중 진짜</span></div>
            <div data-mfact><strong>0.82</strong><span>실제 낙상 중 잡아낸 것</span></div>
          </div>
        </div>

        <figure className={styles.trialFig} data-mfact>
          <video src="/present/demo/trial.mp4" autoPlay muted loop playsInline
                 aria-label="시험하는 동안 어긋나던 장면" />
          <figcaption>
            붙여 보는 동안에는 이렇게 어긋났습니다.
            <b>왼쪽 카메라 화면은 저희가 채점하려고 같이 찍어 둔 기록입니다. 모델은 Wi-Fi 와 레이더 값만 보고 판단합니다.</b>
          </figcaption>
        </figure>
      </div>
    </div>
  );
}

const finalClips = [
  { src: "/present/demo/final-1.mp4", head: "모델 테스트 장면 1", line: "걷다가 자세가 낮아지면 눕기로 넘어갑니다" },
  { src: "/present/demo/final-2.mp4", head: "모델 테스트 장면 2", line: "걷는 동안에는 걷기로 이어집니다" },
];

function ClipSlide() {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = root.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const cells = Array.from(el.querySelectorAll<HTMLElement>("[data-clip]"));
    el.querySelectorAll<HTMLVideoElement>("video").forEach((v) => { v.playbackRate = 1.8; });
    const run = animate(cells, {
      opacity: [0, 1], y: [40, 0], scale: [.95, 1],
      duration: 880, delay: stagger(280, { start: 220 }), ease: "out(5)",
      onComplete: () => cells.forEach((n) => {
        n.style.opacity = ""; n.style.transform = ""; n.style.translate = ""; n.style.scale = "";
      }),
    });
    return () => { run.revert(); };
  }, []);

  return (
    <div className={styles.clip} ref={root}>
      <h2 className={styles.slideTitle} data-anime>최종 모델의 <em>검증 결과입니다.</em></h2>

      <div className={styles.clipRow}>
        {finalClips.map((cl) => (
          <figure className={styles.clipCell} key={cl.src} data-clip>
            <video src={cl.src} autoPlay muted loop playsInline aria-label={cl.head} />
            <figcaption>
              <strong>{cl.head}</strong>
              <span>{cl.line}</span>
            </figcaption>
          </figure>
        ))}
      </div>

      <div className={styles.footBlock}>
        <p className={styles.clipFoot}>
          왼쪽은 카메라로 본 실제 모습, 가운데는 자세 인식, 오른쪽이 그때 앱에 뜬 글자입니다.
        </p>
        <p className={styles.camNote}>
          <b>왼쪽 둘은 맞았는지 채점하려고 둔 것입니다.</b> 오른쪽 앱에 뜬 글자는 카메라를 전혀 보지 않고
          Wi-Fi 와 레이더 값만으로 나온 판단입니다. 실제 집에는 카메라를 달지 않습니다.
        </p>
      </div>
    </div>
  );
}

// 앱 페이지. 아이폰 시뮬레이터에서 도는 앱을 그대로 찍어 기기 틀에 넣었다.
const appScreens = [
  { src: "/present/app/app-03-home-v2.png", alt: "잘 계십니다 화면",
    tag: "평소", head: "한 줄로 끝" },
  { src: "/present/app/app-06-day-v2.png", alt: "오늘 하루 화면",
    tag: "하루", head: "나가고 들어온 시각" },
  { src: "/present/app/app-04-alert-v2.png", alt: "낙상 감지 화면",
    tag: "이상", head: "낙상 감지" },
];

function AppSlide() {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = root.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const cells = Array.from(el.querySelectorAll<HTMLElement>("[data-screen]"));
    const run = animate(cells, {
      opacity: [0, 1], y: [64, 0], rotateY: [-14, 0], scale: [.9, 1],
      duration: 980, delay: stagger(320, { start: 260 }), ease: "out(5)",
      onComplete: () => cells.forEach((n) => {
        n.style.opacity = ""; n.style.transform = ""; n.style.translate = ""; n.style.scale = ""; n.style.rotate = "";
      }),
    });
    const caps = animate(Array.from(el.querySelectorAll<HTMLElement>("[data-cap]")), {
      opacity: [0, 1], y: [18, 0], duration: 620,
      delay: stagger(320, { start: 620 }), ease: "out(4)",
    });
    const rest = animate(Array.from(el.querySelectorAll<HTMLElement>("[data-rest]")), {
      opacity: [0, 1], y: [16, 0], duration: 620, delay: 1500, ease: "out(4)",
    });
    return () => { run.revert(); caps.revert(); rest.revert(); };
  }, []);

  return (
    <div className={styles.app} ref={root}>
      <h2 className={styles.slideTitle} data-anime>보호자는 <em>이 세 화면을 봅니다.</em></h2>

      <div className={styles.appRow}>
        {appScreens.map((sc) => (
          <figure className={styles.appCell} key={sc.src}>
            <div className={styles.appDevice} data-screen>
              <Image src={sc.src} alt={sc.alt} width={1206} height={2622} priority />
            </div>
            <figcaption data-cap>
              <span>{sc.tag}</span>
              <strong>{sc.head}</strong>
            </figcaption>
          </figure>
        ))}
      </div>

      <p className={styles.appRest} data-rest>
        안부 묻기, 신고서 만들기, 보호자 초대도 이 앱 안에서 바로 합니다.
      </p>
    </div>
  );
}

// 총정리. 앞에서 나온 것을 한 화면에 다시 세운다.
const recap = [
  { tag: "집 안", head: "기기 4대",
    lines: ["방 네 귀퉁이에 하나씩", "그중 한 대가 나머지 셋의 값을 모음", "카메라도 마이크도 없음"] },
  { tag: "서버", head: "모델이 판단",
    lines: ["집 공유기를 지나 밖으로", "5초마다 지금 상태를 올림", "낙상이면 5초를 기다리지 않고 바로 경보"] },
  { tag: "보호자", head: "폰이 알림",
    lines: ["잠금화면에 경보", "119 전화, 괜찮습니다 둘 중 하나", "집 주소와 지병이 적힌 신고서가 만들어짐"] },
];

function RecapSlide() {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = root.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const cols = Array.from(el.querySelectorAll<HTMLElement>("[data-recap]"));
    const runs = [
      animate(cols, {
        opacity: [0, 1], y: [50, 0], scale: [.92, 1],
        duration: 880, delay: stagger(300, { start: 240 }), ease: "out(5)",
        onComplete: () => cols.forEach((n) => {
          n.style.opacity = ""; n.style.transform = ""; n.style.translate = ""; n.style.scale = "";
        }),
      }),
      animate(Array.from(el.querySelectorAll<HTMLElement>("[data-recaptag]")), {
        opacity: [0, 1], scale: [.6, 1], duration: 480,
        delay: stagger(300, { start: 420 }), ease: "out(6)",
      }),
      animate(Array.from(el.querySelectorAll<HTMLElement>("[data-recapline]")), {
        opacity: [0, 1], x: [-16, 0], duration: 460,
        delay: stagger(80, { start: 620 }), ease: "out(4)",
      }),
      animate(Array.from(el.querySelectorAll<HTMLElement>("[data-arrow]")), {
        opacity: [0, 1], scaleX: [0, 1],
        duration: 520, delay: stagger(300, { start: 700 }), ease: "out(4)",
      }),
      animate(Array.from(el.querySelectorAll<HTMLElement>("[data-recapfoot]")), {
        opacity: [0, 1], y: [22, 0], duration: 760, delay: 1600, ease: "out(4)",
      }),
    ];
    return () => { runs.forEach((r) => r.revert()); };
  }, []);

  return (
    <div className={styles.recap} ref={root}>
      <h2 className={styles.slideTitle} data-anime>집에서 폰까지, <em>이 세 칸이 전부입니다.</em></h2>

      <div className={styles.recapRow}>
        {recap.map((r, i) => (
          <div className={styles.recapCell} key={r.tag}>
            <div className={styles.recapCard} data-recap>
              <span data-recaptag>{r.tag}</span>
              <strong>{r.head}</strong>
              <ul>{r.lines.map((l) => <li key={l} data-recapline>{l}</li>)}</ul>
            </div>
            {i < recap.length - 1 && <i className={styles.recapArrow} data-arrow aria-hidden="true" />}
          </div>
        ))}
      </div>

      <p className={styles.recapFoot} data-recapfoot>
        찍는 것이 없으니 새어 나갈 것도 없습니다. 집 밖으로는 결론 한 줄만 나갑니다.
      </p>
    </div>
  );
}

// 시연. 노트북에 카메라를 꽂지 않는다.
// 아이패드가 /stage 를 열어 방 안을 보내고, 오른쪽은 서비스에서 바로 읽어 온다.
const ROOM_KEY = "Uwr69bo";

// 시연은 실물로 한다. 그래서 화면에는 "시연 화면입니다" 한 장만 띄운다.
// 아이패드(/stage)와 보호자 폰을 나란히 놓던 화면은 아래에 그대로 두었으니,
// 다시 쓰려면 이 값만 true 로 바꾸면 된다.
const SHOW_SCREENS: boolean = false;

// 아이패드는 https 주소에서만 카메라를 열 수 있다. 그래서 방 안 사진은 늘 공개
// 주소를 거쳐 온다. 발표를 내 노트북(http://localhost, http://192.168...)에서
// 띄우면 사진은 여기 없으니 공개 주소에서 대신 받아 온다. 다른 주소를 쓰려면
// 슬라이드를 ?stage=<주소> 로 한 번 열면 그 값을 기억한다.
const PUBLIC_SITE = "https://groundingsense.vercel.app";

function stageBase(): string {
  if (typeof window === "undefined") return "";
  try {
    const q = new URLSearchParams(window.location.search).get("stage");
    if (q) {
      const url = (/^https?:\/\//.test(q) ? q : `https://${q}`).replace(/\/+$/, "");
      window.localStorage.setItem("gs.stage", url);
      return url;
    }
    const saved = window.localStorage.getItem("gs.stage");
    if (saved) return saved;
  } catch { /* 사생활 보호 모드면 기억하지 않는다 */ }
  return window.location.protocol === "https:" ? "" : PUBLIC_SITE;
}

type RoomState = { home?: string; status?: string; updated?: number; alert?: { message?: string } | null };

function LiveSlide({ step }: { step: number }) {
  const [cam, setCam] = useState<{ data: string | null; live: boolean }>({ data: null, live: false });
  const [phone, setPhone] = useState<{ data: string | null; live: boolean }>({ data: null, live: false });
  const [room, setRoom] = useState<RoomState | null>(null);
  const [host, setHost] = useState("");

  useEffect(() => { if (SHOW_SCREENS) setHost((stageBase() || window.location.origin).replace(/^https?:\/\//, "")); }, []);

  // 아이패드가 보내는 방 안을 받아 온다. 둘째 자리(phone)는 창 하나를 보낼 수
  // 있는 노트북이 있을 때만 쓰고, 없으면 오른쪽은 서비스 값으로 그린다.
  useEffect(() => {
    if (!SHOW_SCREENS) return;
    let alive = true;
    const pull = async () => {
      for (const [name, set] of [["cam", setCam], ["phone", setPhone]] as const) {
        try {
          const r = await fetch(`${stageBase()}/api/stage?room=${name}`, { cache: "no-store" });
          const j = await r.json();
          if (alive) set({ data: j.data ?? null, live: !!j.live });
        } catch { if (alive) set((v) => ({ ...v, live: false })); }
      }
    };
    void pull();
    const id = window.setInterval(pull, 180);
    return () => { alive = false; window.clearInterval(id); };
  }, []);

  // 아이폰 화면이 안 올라올 때를 대비해, 서비스에서 읽은 값으로 같은 화면을 그린다.
  useEffect(() => {
    if (!SHOW_SCREENS) return;
    let alive = true;
    const pull = async () => {
      try {
        const r = await fetch(`/api/room?k=${ROOM_KEY}`, { cache: "no-store" });
        if (!r.ok) return;
        const j = await r.json();
        if (alive) setRoom(j);
      } catch { /* 잠깐 끊긴 것은 넘어간다 */ }
    };
    void pull();
    const id = window.setInterval(pull, 1500);
    return () => { alive = false; window.clearInterval(id); };
  }, []);

  const st = room?.status ?? "";
  const tone = st === "fall_risk" ? "fall" : st === "away" ? "away" : "ok";
  const head = tone === "fall" ? "낙상 감지" : tone === "away" ? "집에 안 계십니다" : "잘 계십니다";
  const sub = tone === "fall"
    ? (room?.alert?.message ?? "쓰러지신 뒤 움직임이 없습니다.")
    : tone === "away" ? "지금은 밖에 계세요." : "방 안에서 움직이고 계세요.";

  if (step === 0) {
    return (
      <div className={styles.liveIntro}>
        <h2 className={styles.slideTitle} data-anime>이제 <em>직접 해 보겠습니다.</em></h2>
      </div>
    );
  }

  if (!SHOW_SCREENS) {
    return (
      <div className={styles.liveStage}>
        <strong>시연 화면입니다</strong>
      </div>
    );
  }

  return (
    <div className={styles.liveFull}>
      <div className={styles.liveShot} data-live={cam.live}>
        <div className={styles.liveTag}>시연 화면입니다</div>
        {cam.data
          ? <img src={cam.data} alt="지금 방 안" />
          : <span>아이패드 사파리에서 <b>{host || "이 주소"}/stage?room=cam</b> 을 열고 카메라를 켜 주세요</span>}
      </div>

      <div className={styles.liveDevice} data-stream={phone.live}>
        {phone.data ? (
          <img className={styles.liveMirror} src={phone.data} alt="보호자 폰 화면" />
        ) : (
          <div className={styles.liveScreen} data-tone={tone}>
            <span className={styles.liveHome}>{room?.home ?? "어머니 댁"}</span>
            <div className={styles.liveCard} data-tone={tone}>
              <strong>{head}</strong>
              <p>{sub}</p>
            </div>
            <i>119 전화 걸기</i>
            <b>괜찮습니다</b>
          </div>
        )}
      </div>
    </div>
  );
}

function ClosingSlide() {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = root.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const run = animate(Array.from(el.querySelectorAll<HTMLElement>("[data-end]")), {
      opacity: [0, 1], y: [30, 0], filter: ["blur(10px)", "blur(0px)"],
      duration: 900, delay: stagger(260, { start: 240 }), ease: "out(4)",
    });
    return () => { run.revert(); };
  }, []);

  return (
    <div className={styles.closing} ref={root}>
      <strong className={styles.closingBig} data-end>감사합니다</strong>
      <p className={styles.closingSub} data-end>궁금한 점을 여쭤 주시면 답하겠습니다</p>
      <div className={styles.closingWho} data-end>
        <span>Team Grounding</span>
        <small>국립부경대학교 정보융합대학 전자공학전공</small>
      </div>
    </div>
  );
}

export function ReviewDeck() {
  // 처음엔 빈 화면으로 두고, 한 번 넘겨야 0장이 뜬다.
  const [started, setStarted] = useState(false);
  const [slide, setSlide] = useState(0);
  const [step, setStep] = useState(0);
  const slideRef = useRef<HTMLElement>(null);
  const directionRef = useRef(1);
  // 대본과 발표 화면이 서로 다른 기기에 있어도 같이 넘어가게 위치를 서버에 둔다.
  const seen = useRef(0);
  const mine = useRef(false);

  const tell = useCallback((where: { started: boolean; slide: number; step: number }) => {
    mine.current = true;
    void fetch("/api/deck", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(where),
      keepalive: true,
    }).then((r) => r.json()).then((j) => { seen.current = j.seq ?? seen.current; })
      .catch(() => { /* 잠깐 끊긴 것은 넘어간다 */ });
  }, []);

  const selectSlide = useCallback((target: number, atEnd = false) => {
    const bounded = Math.max(0, Math.min(SLIDE_COUNT - 1, target));
    setSlide((current) => {
      directionRef.current = bounded >= current ? 1 : -1;
      return bounded;
    });
    const s = atEnd ? STEPS[bounded] - 1 : 0;
    setStep(s);
    tell({ started: true, slide: bounded, step: s });
  }, [tell]);

  // 장 안에 단계가 남아 있으면 먼저 그걸 소비하고, 다 쓰면 다음 장으로 간다.
  const next = useCallback(() => {
    if (!started) { setStarted(true); tell({ started: true, slide, step }); return; }
    if (step < STEPS[slide] - 1) { setStep(step + 1); tell({ started: true, slide, step: step + 1 }); return; }
    selectSlide(slide + 1);
  }, [selectSlide, slide, step, started, tell]);

  const previous = useCallback(() => {
    if (!started) return;
    if (step > 0) { setStep(step - 1); tell({ started: true, slide, step: step - 1 }); return; }
    if (slide === 0) { setStarted(false); tell({ started: false, slide: 0, step: 0 }); return; }
    selectSlide(slide - 1, true);
  }, [selectSlide, slide, step, started, tell]);

  // 다른 기기에서 넘긴 것을 따라간다. 내가 보낸 것은 다시 받지 않는다.
  useEffect(() => {
    let alive = true;
    const pull = async () => {
      try {
        const r = await fetch("/api/deck", { cache: "no-store" });
        const j = await r.json();
        if (!alive || typeof j.seq !== "number") return;
        if (j.seq <= seen.current) return;
        seen.current = j.seq;
        if (mine.current) { mine.current = false; return; }
        setStarted(!!j.started);
        setSlide((cur) => { directionRef.current = j.slide >= cur ? 1 : -1; return j.slide; });
        setStep(j.step);
      } catch { /* 잠깐 끊긴 것은 넘어간다 */ }
    };
    void pull();
    const id = window.setInterval(pull, 220);
    return () => { alive = false; window.clearInterval(id); };
  }, []);

  useEffect(() => {
    const old = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = old; };
  }, []);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (["ArrowRight", "PageDown", " "].includes(event.key)) { event.preventDefault(); next(); }
      if (["ArrowLeft", "PageUp"].includes(event.key)) { event.preventDefault(); previous(); }
      if (event.key === "Home") selectSlide(0);
      if (event.key === "End") selectSlide(SLIDE_COUNT - 1, true);
      if (event.key.toLowerCase() === "f") void document.documentElement.requestFullscreen?.();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [next, previous, selectSlide]);

  useEffect(() => {
    const root = slideRef.current;
    if (!started || !root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const q = (sel: string) => Array.from(root.querySelectorAll<HTMLElement>(sel));
    const runs = [
      // 기본: 아래에서 떠오른다
      q("[data-anime]").length && animate(q("[data-anime]"), {
        opacity: [0, 1], y: [26, 0], duration: 720, delay: stagger(70), ease: "out(4)",
      }),
      // 카드: 살짝 커지며 튀어오른다
      q("[data-pop]").length && animate(q("[data-pop]"), {
        opacity: [0, 1], y: [30, 0], scale: [.94, 1], duration: 620,
        delay: stagger(80, { start: 160 }), ease: "out(5)",
      }),
      // 표: 왼쪽에서 밀려 들어온다
      q("[data-slide-in]").length && animate(q("[data-slide-in]"), {
        opacity: [0, 1], x: [-28, 0], duration: 560,
        delay: stagger(90, { start: 200 }), ease: "out(4)",
      }),
      // 막대: 바닥에서 자란다
      q("[data-grow]").length && animate(q("[data-grow]"), {
        scaleY: [0, 1], duration: 760, delay: stagger(70, { start: 260 }), ease: "out(6)",
      }),
    ].filter(Boolean) as { revert: () => void }[];
    const ctx = gsap.context(() => {
      gsap.fromTo(root,
        { x: directionRef.current * 20, scale: .99, opacity: .2, filter: "blur(6px)" },
        { x: 0, scale: 1, opacity: 1, filter: "blur(0px)", duration: .65, ease: "power3.out" });
    }, root);
    return () => { runs.forEach((r) => r.revert()); ctx.revert(); };
  }, [slide, started]);

  const current = [
    <TeamSlide key="team" />,
    <CoverSlide key="cover" />,
    <IncidentSlide key="incident" step={step} />,
    <SolutionSlide key="solve" step={step} />,
    <ArchitectureSlide key="arch" step={step} />,
    <AppSlide key="app" />,
    <AskSlide key="ask" />,
    <PrincipleSlide key="how" step={step} />,
    <CollectSlide key="data" step={step} />,
    <ModelSlide key="model" />,
    <ClipSlide key="clip" />,
    <RecapSlide key="recap" />,
    <LiveSlide key="live" step={step} />,
    <ClosingSlide key="closing" />,
  ][slide];

  return (
    <div
      className={`${shell.deck} ${styles.deckSkin}${darkSlides.has(slide) ? ` ${styles.deckDark}` : ""}`}
      data-slide={slide}
      onClick={(event) => {
        // 버튼과 링크는 자기 일을 하게 두고, 빈 곳을 눌렀을 때만 넘긴다.
        if ((event.target as HTMLElement).closest("button, a, video")) return;
        next();
      }}
    >
      <div className={styles.paper} aria-hidden="true" />
      {/* 어두운 바닥을 위에 겹쳐 두고 투명도만 바꾼다. 색이 끊기지 않고 넘어간다. */}
      <div className={styles.paperDark} aria-hidden="true" />

      <header className={`${shell.deckHeader} ${!started || slide === 0 ? shell.deckHeaderQuiet : ""}`}>
        <Brand />
        {/* 팀 로고와 같은 타이밍으로 뜨고 사라진다. */}
        <span className={styles.headerLogo} data-hidden={!started || slide === 0}>
          <Image src="/present/pknu-logo.png" alt="국립부경대학교" width={2680} height={493} />
        </span>
      </header>

      <main className={shell.deckMain}>
        <section ref={slideRef} className={shell.slide} aria-label={`${slide}장: ${slideNames[slide]}`} aria-live="polite">
          {started ? current : null}
        </section>
      </main>

      {/* 표지가 01 이다. 팀 소개는 번호 밖이고, 표지는 번호를 갖되 화면에만 감춘다. */}
      {started && slide > 1 && (
        <div className={`${shell.slideCounter} ${styles.counterBottom}`}>
          {chapters[slide] && <em>{chapters[slide]}</em>}
          <b>{String(pageNo(slide, step)).padStart(2, "0")}</b><span>/</span><span>{String(TOTAL_PAGES).padStart(2, "0")}</span>
        </div>
      )}


    </div>
  );
}
