# enclosure — 3D 출력 케이스 (Fusion 360 스크립트 → STL → Bambu Lab A1 mini, PETG)

- **설계 파일은 코드다**: `fusion/enclosure_spec.py`(치수 전부) + `fusion/CsiNodeEnclosure.py`(Fusion API 생성기).
  실제 실행 위치는 `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/Scripts/CsiNodeEnclosure/` (동일 파일).
- **v2.5 (2026-08-21)**: v2.4 + **래빗을 바깥쪽으로** — 뚜껑은 1.3 mm 스커트가 바깥 면과 같은 면에서 바닥부터 올라가고, 트레이 테두리 바깥 1.5 mm가 0.8 mm 낮다(끼움 0.2). 뚜껑을 지붕 위로 세워 출력할 때 분리선 둘레에 서포트가 붙던 문제를 없앴다. 출력은 한 판(`print/CSI-NODE-PWR_v25_A1mini_PETG_all.3mf`, Bambu PETG Basic 검정, 서포트는 커버 안쪽·쿠폰만) — `print/README.md`.
- **v2.4 (2026-08-20 밤)**: 구매한 v2.2 기판 기준. 뚜껑 안쪽에 **만능기판 레이더 어댑터(28 × 22 mm) 포켓** + 1.0 mm 라돔 창, 배터리 구역 천장 27.7 mm, **RP-SMA 벌크헤드를 +y 옆면(x = 40, 스위치 옆)으로** 이동(짧은 피그테일), 스냅 위치 55/110, 책상 스탠드. 외형 167 × 44 × 37.8 mm.
- v3.0 스크립트(통합 보드용)는 `fusion/*.v30.bak` 에 보관 (이번 주 미사용).
- **슬라이스 완료 파일**: `print/CSI-NODE-PWR_v25_A1mini_PETG_all*.3mf` (A1 mini · Bambu PETG Basic 검정, 한 판) — `print/README.md`. 출력 설정·순서: `../docs/PRINTING_A1MINI.md`. 조립 순서(v2.2 기준 그림): `assembly_guide.html`.
- 치수 검증(Fusion 없이): `python3 fusion/enclosure_spec.py` → `clearance check: PASS`.
- `exports/`의 STL 4개는 **v2.3** (2026-08-20 21:32, Fusion에서 실행·검증·클라우드 저장 "CSI-NODE-PWR-Enclosure-v2.3"). `python3 verify_stl.py` 레이캐스트 검사 통과, `python3 render_guide.py`로 `figures/` 렌더 재생성.
- Fusion에서 다시 돌리는 가장 빠른 길: 하단 **텍스트 명령** 창을 `Py`로 바꾸고 한 줄 실행:
  `import importlib.util;p='<스크립트 경로>/CsiNodeEnclosure.py';s=importlib.util.spec_from_file_location('CsiNodeEnclosure',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.run(None)`
