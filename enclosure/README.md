# 3D 출력 케이스 (enclosure/)

Fusion 360 스크립트 → STL → Bambu Lab A1 mini, PETG 순서로 만든다.

> **v2.6 은 만능기판 노드(71 × 30 mm) 전용이다.** 외형 **95 × 49 × 24.1 mm** (v2.5 의 167 × 44 × 37.8 에서 줄었다).
> 배터리·스위치·LED 가 없어 지붕이 **한 장 평면**(보드 위 14 mm)이고, 레이더가 보드 위에 눕기 때문에 뚜껑에는 **라돔 창(24 × 18 mm, 두께 1.0 mm)** 만 있다.
> v2.2 기판용 v2.5 는 `fusion/*.v25.bak` 에 보관.

- **설계 파일은 코드다**: `fusion/enclosure_spec.py`(치수 전부) + `fusion/CsiNodeEnclosure.py`(Fusion API 생성기).
  실제 실행 위치는 `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/Scripts/CsiNodeEnclosure/` (동일 파일).
- **v2.6**: 만능기판 노드 전용. 보드 71 × 30, 지붕 한 장(배터리 구역·토글 슬롯·LED 창 삭제), 레이더는 보드 위라 뚜껑 포켓·리브 없이 라돔 창만. RP-SMA 는 +y 옆면 x = 26, 스냅은 x = 10 / 53, 키홀 x = −4.5 / 75.5. 외형 95 × 49 × 24.1 mm.
- **v2.5**: (v2.2 기판용, 보관) v2.4 + **래빗을 바깥쪽으로** 뺐다. 뚜껑은 1.3 mm 스커트가 바깥 면과 같은 면에서 바닥부터 올라가고, 트레이 테두리 바깥 1.5 mm가 0.8 mm 낮다(끼움 0.2). 뚜껑을 지붕 위로 세워 출력할 때 분리선 둘레에 서포트가 붙던 문제를 없앴다. 출력은 한 판(`print/CSI-NODE-PWR_v26_A1mini_PETG_all.3mf`, Bambu PETG Basic 검정, 서포트는 커버 안쪽·쿠폰만). 자세한 건 `print/README.md`.
- **v2.4**: 구매한 v2.2 기판 기준. 뚜껑 안쪽에 **만능기판 레이더 어댑터(28 × 22 mm) 포켓** + 1.0 mm 라돔 창, 배터리 구역 천장 27.7 mm, **RP-SMA 벌크헤드를 +y 옆면(x = 40, 스위치 옆)으로** 이동(짧은 피그테일), 스냅 위치 55/110, 책상 스탠드. 외형 167 × 44 × 37.8 mm.
- v3.0 스크립트(통합 보드용)는 `fusion/*.v30.bak` 에 보관 (이번 주 미사용).
- **슬라이스 완료 파일**: `print/CSI-NODE-PWR_v26_A1mini_PETG_all*.3mf` (A1 mini · Bambu PETG Basic 검정, 한 판). 자세한 건 `print/README.md`. 출력 설정·순서: `../docs/PRINTING_A1MINI.md`. 조립 순서(v2.2 기준 그림): `assembly_guide.html`.
- 치수 검증(Fusion 없이): `python3 fusion/enclosure_spec.py` → `clearance check: PASS`.
- `exports/`의 STL 4개는 **v2.3** (Fusion에서 실행·검증·클라우드 저장 "CSI-NODE-PWR-Enclosure-v2.3"). `python3 verify_stl.py` 레이캐스트 검사 통과, `python3 render_guide.py`로 `figures/` 렌더 재생성.
- Fusion에서 다시 돌리는 가장 빠른 길: 하단 **텍스트 명령** 창을 `Py`로 바꾸고 한 줄 실행:
  `import importlib.util;p='<스크립트 경로>/CsiNodeEnclosure.py';s=importlib.util.spec_from_file_location('CsiNodeEnclosure',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.run(None)`
