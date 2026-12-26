# 새턴·드림캐스트 비공개 성능 시험판 122

기존 Pad121과 Lab121을 읽기 전용으로 사용한다. 로컬 perf-satdc 후보의 라이트 실행기는 감독 프로그램의 해시를 갱신했지만 SDL 직접 검사는 옛 파일을 가리켰다. 이 조합에서는 게임 시작 전 종료 코드 69가 나온다. 배포된 베타의 저속 원인으로 확정할 수 없다.

stage.py는 기존 입력과 후보 목록을 각각 대조하고 라이트 실행기의 SDL 직접 검사를 새 해시에 맞춘다. 임시 오버레이에만 쓴다. 원래 후보와 이전 이미지는 유지한다. 검증에서는 기존 실행기의 실제 파일 검사 구간을 임시 경로에서 실행해 일치하는 구성의 통과와 섞인 구성의 거부를 확인한다. 세션·상단 화면 인계와 실제 ROM 실행은 별도 시험 대상이다.

## 출력 경로

- 새턴은 기존 해상도 및 프레임 건너뛰기 설정을 유지한다. 두 기종군에 NEON 색상 변환 후보를 반영했다. 라이트 축소 경로는 그래픽 컨텍스트별 함수 주소를 재사용하고 화면 읽기 시간도 기록한다.
- 드림캐스트의 480 설정은 해당 전용 세션에서 960×540 창을 사용한다. 기존 1920×1080 대비 창 픽셀 수가 4분의 1이다. 960과 1440 설정은 기존 크기를 사용한다. /data/banana/dreamcast-full-readback 파일이 있으면 기존 출력 경로를 선택한다. 실제 속도와 가독성은 확인하지 않았다.
- 공용 A는 122, B는 121이다. 라이트의 커널과 복구 파티션은 기준 이미지 그대로다. Lite OTA 식별 정보는 0.8.0.122-beta7이다. GitHub 릴리스 피드는 바꾸지 않았다.
- 공용판의 실제 사운드는 여전히 비활성이다. 실기 부팅, 새턴 게임 속도, 입력, 스피커와 Wi-Fi, 실제 GitHub OTA 복구는 미검증이다. 이미지 공개 금지.

## 로컬 재현

기존 개인용 빌더의 작업 폴더가 필요하다. P는 독립 브랜치 저장소, D는 front-family-independent-1225의 절대 경로다.
perf-satdc의 두 오버레이와 해당 소스 트리, 별도 작업 중인 tools/duo-scanout/satdc 검사 자료, Lite와 공용판 121 결과 및 ARM64 SDK가 필요하다. 이 폴더에는 해당 외부 입력을 복사하지 않는다. 새 출력 경로에서만 실행한다.

~~~bash
set -euo pipefail
export P D X="$P/tools/duo-sa/satdc122" C=/mnt/g/Duo-Front-raw-cache18
cd "$D"
bash "$X/prepare.sh"
for f in lite sm; do
    (cd "${f}122" && unshare -m --propagation private bash "$X/build.sh" "$f")
done
(cd lite122 && bash ../lite113/ota-check.sh)
(cd sm122 && unshare -m --propagation private bash qa98.sh)
unshare -m --propagation private bash "$X/readback.sh" lite "$C/root-Perf122.squashfs" "$C/root-Pad121.squashfs"
unshare -m --propagation private bash "$X/readback.sh" sm sm122/A.sqfs sm121/A.sqfs
unshare -m --propagation private bash "$X/check-timing.sh" "$C/root-Perf122.squashfs" sm122/A.sqfs
L=/mnt/g/Duo-Front-Perf122-PRIVATE-1226
S=/mnt/g/Duo-Front-SM7750-Lab122-PRIVATE-1226
for o in "$L" "$S"; do (cd "$o" && sha256sum -c SHA256SUMS.txt); done
python3 -B "$X/archive.py" lite "$L"/*.img.gz "$C/root-Perf122.squashfs" lite122/source.json
python3 -B "$X/archive.py" sm "$S"/*.img.gz
~~~

## 검사 결과

- 전체 트리에서 Lite 13,794개 중 10개, 공용 9,092개 중 5개만 변경됐다. BananaFront와 PS2 구성은 유지했다.
- 각 루트에서 ARM64 동적 로더의 SDL 경로, 창 선택 100조합, 전체 크기와 축소 픽셀·패딩 검사를 통과했다. 소프트웨어 GLES로 라이트의 두 경로에서 각각 12프레임과 함수 조회 33회를 확인했다.
- 두 감독 프로그램의 모의 5FPS 로그 보존, 메뉴 일시정지 제외, 잘못된 행 거부를 호스트와 ARM64에서 확인했다. 이 수치는 실기 측정값이 아니다.
- 두 압축 이미지의 체크섬과 슬롯 내용을 다시 읽었다. 공용판 모의 부팅 전환 24건, 라이트의 모의 A → B → A 및 오프라인 업데이트 테스트가 통과했다.

## 로컬 파일 SHA-256

~~~text
834e4e3081865caab4faff0bdc72bc1c65054ad6090ec0e825a52d5d759f533c  DuoLite-Front-Perf122-PRIVATE-UNTESTED.img.gz
5054d285344b3978bbec0fb8381091e05dd0a69f67c9e109d604e2893453b97b  DuoLite-Front-Perf122-PRIVATE-UNTESTED.img
7082561f46de77bf00a1dfd07a03d977dd2ff856a7bf1cc6afba8be0d7314d97  Duo-DuoLitePlus-Lab122-PRIVATE-UNTESTED.img.gz
cce7d4578fcae6d148bb307d0b8d3bbbefb9c1360e95557deb4bdeb971f42fa6  Duo-DuoLitePlus-Lab122-PRIVATE-UNTESTED.img
~~~
