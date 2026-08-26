"use client";

import Image from "next/image";

import { useCallback, useEffect, useRef, useState } from "react";
import gsap from "gsap";
import { animate, stagger } from "animejs";
import shell from "./deck.module.css";
import { FloorPlan } from "./FloorPlan";
import styles from "./review.module.css";

const SLIDE_COUNT = 6;
// 장마다 클릭 몇 번에 끝나는지. 2장은 대표 기사 -> 나머지 기사 두 단계다.
const STEPS = [1, 1, 4, 3, 1, 2];
const slideNames = ["팀", "표지", "사고", "해결", "구조", "학습"];

/* 화면에 찍히는 쪽수. 2장 안에서 현황은 02, 기사부터 대안까지는 한 흐름이라 03 으로 묶는다. */
const TOTAL_PAGES = 6;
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
                <div><dt>뚫린 홈캠</dt><dd>12만여 대</dd></div>
                <div><dt>유포된 영상</dt><dd>180여 건</dd></div>
                <div><dt>거래 가격</dt><dd>건당 10~15달러</dd></div>
                <div><dt>촬영 기간</dt><dd>한 집에서 2년 이상</dd></div>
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

/** 새로 붙는 층. 뜨는 동작만 맡고, 작아지고 흐려지는 것은 CSS 가 한다. */
function SolveBlock({ state, children }: { state: "active" | "past"; children: React.ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const el = ref.current;
    const run = animate(el, {
      opacity: [0, 1], y: [34, 0], duration: 620, ease: "out(4)",
      // 인라인 값이 남으면 아래 past 규칙(작아지고 흐려지기)을 덮어쓴다.
      onComplete: () => { el.style.opacity = ""; el.style.transform = ""; el.style.translate = ""; },
    });
    return () => { run.revert(); };
  }, []);
  return <div className={styles.solveBlock} data-state={state} ref={ref}>{children}</div>;
}

function SolutionSlide({ step }: { step: number }) {
  const cards = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const root = cards.current;
    if (!root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const run = animate(Array.from(root.querySelectorAll<HTMLElement>("[data-outcome]")), {
      opacity: [0, 1], y: [46, 0], rotateX: [-26, 0], scale: [.94, 1],
      duration: 900, delay: stagger(230, { start: 260 }), ease: "out(5)",
    });
    return () => { run.revert(); };
  }, []);

  return (
    <div className={styles.solve}>
      <h2 className={styles.slideTitle} data-anime>그 빈자리를, <em>GroundingSense</em>가 채웁니다.</h2>

      <div className={styles.solveStack}>
        {/* 1단계 · 무엇을 아는가 */}
        <SolveBlock state={step === 0 ? "active" : "past"}>
          <div className={styles.outcomes} ref={cards}>
            {outcomes.map((o) => (
              <div className={styles.outcome} key={o.name} data-outcome>
                <strong>{o.name}</strong>
                <span>{o.detail}</span>
              </div>
            ))}
          </div>
        </SolveBlock>

        {/* 2단계 · 얼마나 넓게 */}
        {step >= 1 && (
          <SolveBlock state={step === 1 ? "active" : "past"}>
            <div className={styles.coverRow}>
              <div className={styles.coverText}>
                <p className={styles.coverLead}>노드 4대면 집 하나가 통째로 들어옵니다.</p>
                <div className={styles.coverStat}>
                  <strong>25 m²</strong>
                  <span>전용 26 m² 임대주택이 이 안에 들어옵니다<sup>*</sup></span>
                </div>
                <p className={styles.coverFoot2}><b>*</b>레이더 감지 거리 0.75~5 m 규격에서 잡은 설치 기준</p>
              </div>
              <figure className={styles.planFigure}><FloorPlan /></figure>
            </div>
          </SolveBlock>
        )}

        {/* 3단계 · 얼마에 */}
        {step >= 2 && (
          <SolveBlock state="active">
            <div className={styles.priceRow}>
              <div className={styles.priceMain}>
                <div><strong><CountUp to={2.4} active={step >= 2} decimals={1} />만 원</strong><span>노드 1대</span></div>
                <div><strong>약 <CountUp to={10} active={step >= 2} />만 원</strong><span>4대 한 세트</span></div>
              </div>
              <div className={styles.vs}>
                <div className={styles.vsRow} data-us="false">
                  <span className={styles.vsName}>기존 센서로 같은 집</span>
                  <i style={{ width: "100%" }} />
                  <b>208,500원</b>
                  <small>아는 것 2가지</small>
                </div>
                <div className={styles.vsRow} data-us="true">
                  <span className={styles.vsName}>GroundingSense</span>
                  <i style={{ width: "48%" }} />
                  <b>약 100,000원</b>
                  <small>아는 것 5가지</small>
                </div>
                <p className={styles.vsNote}>
                  방 3곳에 모션 센서, 문 2곳에 문열림 센서를 달았을 때 기준<sup>*</sup>
                </p>
              </div>
            </div>
          </SolveBlock>
        )}
      </div>
    </div>
  );
}

const flow = [
  { tag: "잰다", who: "방 안 노드 4대",
    line: "네 귀퉁이에서 서로 Wi-Fi를 주고받습니다. 사람이 지나가면 전파가 흔들립니다.",
    wire: "ESP-NOW" },
  { tag: "판단한다", who: "허브 1대",
    line: "센서 3대 값과 자기 값을 합쳐 재실·활동·낙상을 가립니다. 집 안에서 끝납니다.",
    wire: "HTTPS" },
  { tag: "올린다", who: "집 공유기",
    line: "5초마다 결론만 올립니다. 낙상이면 그 즉시 따로 보냅니다.",
    wire: "웹 푸시" },
  { tag: "알린다", who: "보호자 폰",
    line: "잠금화면에 경보가 뜹니다. 다시 움직이시면 경보를 스스로 거둡니다.",
    wire: null },
];

function ArchitectureSlide() {
  const row = useRef<HTMLDivElement>(null);

  // 클릭하지 않아도 카드가 하나씩 이어서 뜬다.
  useEffect(() => {
    const root = row.current;
    if (!root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const steps = animate(Array.from(root.querySelectorAll<HTMLElement>("[data-flow]")), {
      opacity: [0, 1], y: [30, 0], scale: [.95, 1],
      duration: 760, delay: stagger(400, { start: 300 }), ease: "out(5)",
    });
    const wires = animate(Array.from(root.querySelectorAll<HTMLElement>("[data-flowwire]")), {
      opacity: [0, 1], scaleX: [0, 1],
      duration: 520, delay: stagger(400, { start: 620 }), ease: "out(4)",
    });
    return () => { steps.revert(); wires.revert(); };
  }, []);

  return (
    <div className={styles.arch}>
      <div className={styles.archHead}>
        <h2 className={styles.slideTitle} data-anime>집에서 보호자 폰까지,<br /><em>이렇게 갑니다.</em></h2>
        <p data-anime>실제 서비스가 도는 순서입니다</p>
      </div>

      <div className={styles.flowRow} ref={row}>
        {flow.map((f, i) => (
          <div className={styles.flowCell} key={f.tag}>
            <div className={styles.flowStep} data-flow>
              <span className={styles.flowNo}>{i + 1}</span>
              <strong>{f.tag}</strong>
              <span className={styles.flowWho}>{f.who}</span>
              <p>{f.line}</p>
            </div>
            {f.wire && (
              <div className={styles.flowWire} data-flowwire>
                <span>{f.wire}</span>
                <i aria-hidden="true" />
              </div>
            )}
          </div>
        ))}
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

function DatasetSlide({ step }: { step: number }) {
  return (
    <div className={styles.data}>
      <div className={styles.dataCopy}>
        <h2 className={styles.slideTitle} data-anime>카메라는<br /><em>학습할 때만<br />썼습니다.</em></h2>
        <p className={styles.dataLead} data-anime>
          카메라가 정답을 쓰고,<br />Wi-Fi와 레이더가 그 정답을 배웠습니다.
        </p>
        <div className={styles.dataBoundary} data-anime>
          <div><span>수집 단계</span><strong>카메라로 자세 자동 라벨</strong></div>
          <div><span>제품 단계</span><strong>카메라 완전 제거</strong></div>
        </div>
        <Reveal at={1} step={step}>
          <ul className={styles.dataRules}>
            <li>버튼 타임라인을 다시 세워 라벨을 붙이고</li>
            <li>동작이 시작되는 앞 1.0초는 잘라내고</li>
            <li>신호가 없는 창은 학습에서 뺐습니다</li>
          </ul>
        </Reveal>
      </div>

      <div className={styles.dataEvidence}>
        <div className={styles.dataMedia} data-anime>
          <figure className={styles.dataPose}>
            <video src="/present/figures/pose_labels_demo.mp4" poster="/present/figures/pose_labels_poster.png"
                   autoPlay muted loop playsInline aria-label="세 사람의 자세를 카메라가 자동으로 라벨링한 실제 데이터" />
            <figcaption>카메라가 만든 정답 · 영상은 저장하지 않음</figcaption>
          </figure>
          <figure className={styles.dataCollect}>
            <Image src="/present/figures/collect_page.png" alt="실제 데이터 수집 페이지" fill sizes="26vw" />
            <figcaption>실제 수집 화면</figcaption>
          </figure>
        </div>

        <Reveal at={1} step={step} className={styles.dataStats}>
          <div className={styles.dataNumbers}>
            <div><strong><CountUp to={1909} active={step >= 1} /></strong><span>학습 창</span></div>
            <div><strong><CountUp to={7} active={step >= 1} /></strong><span>참여자</span></div>
            <div><strong><CountUp to={7} active={step >= 1} /></strong><span>동작 클래스</span></div>
            <div><strong><CountUp to={86} active={step >= 1} /></strong><span>특징</span></div>
          </div>
          <p className={styles.dataBarsCaption}>클래스별 학습 창 수. 한쪽으로 쏠리지 않게 맞췄습니다</p>
          <div className={styles.dataBars}>
            {classes.map((c) => (
              <div key={c.key}>
                <i data-grow style={{ height: `${(c.n / MAX_N) * 100}%` }} />
                <b>{c.n}</b>
                <span>{c.key}</span>
              </div>
            ))}
          </div>
        </Reveal>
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

  const selectSlide = useCallback((target: number, atEnd = false) => {
    const bounded = Math.max(0, Math.min(SLIDE_COUNT - 1, target));
    setSlide((current) => {
      directionRef.current = bounded >= current ? 1 : -1;
      return bounded;
    });
    setStep(atEnd ? STEPS[bounded] - 1 : 0);
  }, []);

  // 장 안에 단계가 남아 있으면 먼저 그걸 소비하고, 다 쓰면 다음 장으로 간다.
  const next = useCallback(() => {
    if (!started) { setStarted(true); return; }
    if (step < STEPS[slide] - 1) { setStep(step + 1); return; }
    selectSlide(slide + 1);
  }, [selectSlide, slide, step, started]);

  const previous = useCallback(() => {
    if (!started) return;
    if (step > 0) { setStep(step - 1); return; }
    if (slide === 0) { setStarted(false); return; }
    selectSlide(slide - 1, true);
  }, [selectSlide, slide, step, started]);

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
    <ArchitectureSlide key="arch" />,
    <DatasetSlide key="data" step={step} />,
  ][slide];

  return (
    <div
      className={shell.deck}
      data-slide={slide}
      onClick={(event) => {
        // 버튼과 링크는 자기 일을 하게 두고, 빈 곳을 눌렀을 때만 넘긴다.
        if ((event.target as HTMLElement).closest("button, a, video")) return;
        next();
      }}
    >
      <div className={styles.paper} aria-hidden="true" />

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
          <b>{String(pageNo(slide, step)).padStart(2, "0")}</b><span>/</span><span>{String(TOTAL_PAGES).padStart(2, "0")}</span>
        </div>
      )}


    </div>
  );
}
