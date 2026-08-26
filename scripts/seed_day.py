#!/usr/bin/env python3
"""시연용 하루치 기록을 심는다. 그럴듯해야 화면이 말이 된다.

    python3 scripts/seed_day.py [--db web/.data/care.db]

묵은 값을 지우고 아침부터 지금까지의 흐름을 다시 만든다.
쓰러짐은 하루에 한 번, 그것도 스스로 일어나신 것으로 둔다.
"쓰러지셨을 수 있어요" 가 열 줄씩 쌓이면 그건 데이터가 아니라 고장으로 읽힌다.
"""
import argparse, datetime as dt, json, secrets, sqlite3, sys

# 시계 시각으로 심으면 새벽에 돌렸을 때 하루가 통째로 비어 버린다.
# 지금부터 거슬러 올라가며 그린다. 언제 돌려도 하루가 차 있다.
# 비율로 둔다. span 을 줄여도 하루의 모양은 그대로다.
BACK_RATIO = [(0.95, "active"),   # 기상
              (0.78, "away"),     # 아침 외출
              (0.69, "active"),   # 귀가
              (0.50, "away"),     # 오후 외출
              (0.39, "active")]   # 귀가
FALL_RATIO = 0.30                 # 쓰러짐 의심 (스스로 일어나심)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="web/.data/care.db")
    ap.add_argument("--phone", default="01000001111")
    ap.add_argument("--span", type=float, default=18.0, help="하루를 몇 시간짜리로 그릴지")
    ap.add_argument("--ago", type=float, default=0.0,
                    help="하루 전체를 이만큼 시간 뒤로 민다. 화면 시계에 맞춰 찍을 때 쓴다")
    a = ap.parse_args()

    db = sqlite3.connect(a.db)
    row = db.execute("SELECT id FROM members WHERE phone=?", (a.phone,)).fetchone()
    if not row:
        print(f"{a.phone} 회원이 없습니다. 먼저 가입해 주세요."); sys.exit(1)
    m = row[0]

    now = dt.datetime.now().timestamp() - a.ago * 3600
    since = now - a.span * 3600
    ago = lambda h: now - h * 3600
    uid = lambda p: p + secrets.token_urlsafe(9)

    # 최근 하루치만 다시 그린다. 그 앞의 기록은 남긴다.
    db.execute("DELETE FROM status_log WHERE member=? AND t>=?", (m, since))
    db.execute("DELETE FROM alerts WHERE member=? AND t>=?", (m, since))
    db.execute("DELETE FROM presence WHERE member=? AND t>=?", (m, since))

    for ratio, st in BACK_RATIO:
        t = ago(ratio * a.span)
        db.execute("INSERT INTO status_log(member,t,status) VALUES(?,?,?)", (m, t, st))
        zone = "away" if st == "away" else "home"
        db.execute("INSERT INTO presence(member,t,role,device,zone,dist_m,acc_m,source) "
                   "VALUES(?,?,'subject','phone',?,?,20,'gps')",
                   (m, t, zone, 1800 if st == "away" else 0))

    t = ago(FALL_RATIO * a.span)
    db.execute("""INSERT INTO alerts(id,member,t,kind,severity,status,message,ack_t,ack_by,meta,stage)
                  VALUES(?,?,?,'fall','critical','resolved',?,?,?,?,'self')""",
               (uid("a_"), m, t,
                "급격한 움직임 뒤 잠시 멈춰 있었습니다.",
                t + 24, "자동 다시 움직이기 시작했습니다.",
                json.dumps({"ladder_s": 30, "report_s": 60})))

    db.commit()
    n = db.execute("SELECT count(*) FROM status_log WHERE member=? AND t>=?", (m, since)).fetchone()[0]
    print(f"최근 하루치를 심었습니다. 나가고 들어오신 것 {n}번, 쓰러짐 의심 1번(스스로 일어나심)")

if __name__ == "__main__":
    main()
