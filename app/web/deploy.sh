#!/bin/sh
# 설정 페이지를 GitHub Pages(공개 저장소)로 배포한다.
#   sh app/web/deploy.sh
# 팀 저장소는 비공개라 Pages 를 못 쓰므로, 페이지 3개 파일만 공개 저장소
# LEEJIHOON-PKNU/groundingsense-setup 으로 밀어 넣는다 (비밀 정보 없음).
# 배포 주소: https://leejihoon-pknu.github.io/groundingsense-setup/
set -e
cd "$(dirname "$0")"
OWNER=LEEJIHOON-PKNU
REPO=groundingsense-setup
TOKEN=$(gh auth token --user $OWNER)   # gh 활성 계정과 무관하게 팀 계정 토큰 사용

D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
git clone -q --depth 1 "https://$OWNER:$TOKEN@github.com/$OWNER/$REPO.git" "$D"
cp index.html gsprov.js app.js "$D/"
cd "$D"
git -c user.name=$OWNER -c user.email=$OWNER@users.noreply.github.com add -A
git diff --cached --quiet && { echo "바뀐 것 없음"; exit 0; }
git -c user.name=$OWNER -c user.email=$OWNER@users.noreply.github.com commit -qm "설정 페이지 갱신 (팀 저장소 app/web 에서 배포)"
git push -q origin main
echo "배포됨 → https://leejihoon-pknu.github.io/groundingsense-setup/ (반영까지 ~1분)"
