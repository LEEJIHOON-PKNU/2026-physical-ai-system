@echo off
rem GroundingSense 허브 설정 도구 (윈도우) — 이 파일을 더블클릭하세요.
rem 웹 블루투스는 localhost 에서만 동작해서, 조그만 로컬 서버를 하나 띄웁니다.
cd /d %~dp0
start "" "http://localhost:8642"
py -m http.server 8642 --bind 127.0.0.1 2>nul || python -m http.server 8642 --bind 127.0.0.1
