# PS2 하단 메뉴 패드 재연결 시험 121

Duo Lite(SM6125)와 공용판(SM7750)에서 홈은 장치 변경 알림을 소비하지만 PS2 게임 루프에는 입력 장치 재검색 처리가 없었다. 패드 분리 시 기존 입력 파일이 끊어지고 F 해제 이벤트가 도착하지 않는 경우를 재현했다. 최초 실기 제보가 이 경로 하나로 설명되는지는 확인되지 않았다.

## 변경

- PS2 실행 중 장치 변경 또는 입력 FD의 오류, 연결 종료, 무효 상태를 확인한다. 이전 poll 결과를 모두 처리한 뒤 다음 대기 전에 입력 장치를 다시 연다.
- 기존 F 조합, 누른 버튼 목록과 미완료 터치만 취소한다. 메뉴 페이지와 선택 줄, 일시정지 응답 상태는 유지한다. 재연결만으로 저장, 불러오기 또는 게임 복귀를 실행하지 않는다.
- 이전 PS2 일시정지 필터와 메뉴를 유지했다. 홈 PS2 타일에서 X를 누르면 기본값, 게임 중 F 메뉴의 성능 설정에서는 게임별 내부 해상도와 EE 속도, 사이클 건너뛰기, 배속을 바꾼다. 화면 설정의 전송 해상도는 별도다. 게임별 옵션은 다음 실행에 적용한다.
- Lite의 부팅 표시 버전과 OTA 식별 정보는 0.8.0.121-beta7로 맞춘다. 공용판의 A는 새 UI, B는 기존 Lab118이다. 공용판은 물리 오디오 비활성 상태다.

## 재현

기존 개인용 Linux 빌드 트리와 입력 파일, 두 ARM64 툴체인을 사용하는 절차다. 실제 장치에는 실행하지 않는다.
P는 저장소 루트, D는 front-family-independent-1225 절대 경로다. 같은 이름의 출력이 없는 별도 작업 환경에서 실행한다.
시험용 입력 주입 UI는 replay121에서만 빌드한다. 설치용 UI의 해시는 두 이미지 조립 단계에서 각각 확인한다.

~~~bash
set -euo pipefail
export P D
cd "$D"
V="$P/tools/duo-sa/ps2/reconnect121"
C=/mnt/g/Duo-Front-raw-cache18
I="$C/root-Sat113.squashfs"
bash "$V/prepare-ui.sh" "$I" "$C/Sat113-menu"
bash "$V/prepare-lite.sh"
(
    cd lite121
    bash ../lite113/ota-check.sh
    unshare -m --propagation private bash "$V/build-lite.sh" "$I"
    unshare -m --propagation private bash "$V/check-lite.sh"
    O=/mnt/g/Duo-Front-Pad121-PRIVATE-1226
    (cd "$O" && sha256sum -c SHA256SUMS.txt)
    python3 -B "$V/read-lite.py" "$O"/*.img.gz "$C/root-Pad121.squashfs" source.json
)
(
    cd sm121
    unshare -m --propagation private bash "$V/build-shared.sh"
    unshare -m --propagation private bash qa98.sh
    unshare -m --propagation private bash "$V/compare-shared.sh"
    O=/mnt/g/Duo-Front-SM7750-Lab121-PRIVATE-1226
    (cd "$O" && sha256sum -c SHA256SUMS.txt)
    python3 -B "$V/check-shared.py" "$O"/*.img.gz
)
unshare -m --propagation private bash "$V/installed-profiles.sh" "$C/root-Pad121.squashfs" sm121/A.sqfs
~~~

## 검사 범위

- 두 UI의 입력 검색 코드를 호스트에서 검사했다. 임시 디렉터리의 실제 inotify 알림과 가상 장치 정보를 사용해 각각 100회 재연결하고 방향키 100회를 확인했다.
- Lite 시험용 ARM64 UI에서 F를 누른 채 일시정지 응답 대기 중 파이프를 끊었다. MODE/F1, 버튼/축/스틱, 한국어/영어 12조합에서 화면 420장과 설정 파일 12개가 기존 기준과 일치했다.
- Lite Sat113과 공용 Lab120 A의 실행기별로 기본값 144개, 게임별 조합 288개, 입력 결과 12개를 확인했다. Lite 설치용 UI의 화면 70장과 설정 파일 2개도 기준과 일치했다.
- 공용판은 PS2 설정 캡처 18건과 모의 슬롯 전환 24건, Lite는 기존 커널 및 기기 트리 보존과 임시 파일을 이용한 A → B → A 전환을 확인했다.
- 검증하지 않은 항목은 실물 패드와 실제 게임의 동시 입력, 실기 부팅, 소리 지연, 프레임 속도, GitHub OTA 실기 복구다. 두 이미지 모두 비공개 시험용이며 공개 채널에는 등록하지 않는다.
- 최종 두 루트의 실행기에서도 각각 기본값 144개, 게임별 조합 288개와 설치용 UI의 한영 설정 2개를 다시 검증했다.
- 공용 슬롯 9,092개 항목의 파일 내용과 소유권·모드를 대조했다. BananaFront만 교체됐으며 새 실행 파일 권한은 0755다. 복구용 Lab118은 읽기 전용 이미지의 기존 0777을 유지한다.

## 비공개 로컬 이미지 SHA-256

~~~text
21201138c9b835b7d493e6c11d153611cb5ee76bacfb304499ca652c827e7140  DuoLite-Front-Pad121-PRIVATE-UNTESTED.img.gz
3b61c0b3d5d7311bbdc2b9284531c14928f0825da038f3e2d33317431594e139  DuoLite-Front-Pad121-PRIVATE-UNTESTED.img
ba14cda58e270e62b2e5d55d5928ec3e69cd7153e040ec561d374cd3b97619d9  Duo-DuoLitePlus-Lab121-PRIVATE-UNTESTED.img.gz
482ba6773d1a172427b66d548ced46aef422f2f256d78024e116722216ab3da9  Duo-DuoLitePlus-Lab121-PRIVATE-UNTESTED.img
~~~
