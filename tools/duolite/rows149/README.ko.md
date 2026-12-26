# Duo Lite 149 · FBNeo 세로 두 화면

148의 비공개 실험 경로에만 적용한다. 기존 portrait140 활성화 조건과 게임별 설정을 유지한다.
상단 BananaFront와 하단 banana-ui 모두 한 줄(최대 5 KiB)을 일반 메모리에 변환한 뒤
입력 좌표가 같은 행과 열의 변환 결과를 재사용한다. 다른 프레임으로 넘기지 않는다.
코어, 클럭, 동기화, 메뉴 입력, 기본 활성화 여부는 변경하지 않았다.

## 검증

224×320, 3:4 입력 변환 11회 중앙값(ms). ARM64 QEMU 실행 시간으로 게임 FPS나 실기 시간이 아니다.

|출력|16비트 이전 → 149|32비트 이전 → 149|
|---|---:|---:|
|상단|15.422 → 2.388|13.472 → 2.376|
|하단|12.014 → 1.879|8.726 → 1.598|

호스트, ARM64 QEMU, 호스트 ASan/UBSan에서 24가지 조건과 64쌍을 비교했다.
두 루트의 13,796개 항목 중 버전 관련 4개, 실행 파일 2개와 해당 매니페스트만 달라졌다.

## 남은 동기화 문제

kms.c는 상단 페이지 플립 완료 후 하단에 프레임을 공개한다.
하단 표시 확인 전에는 다음 프레임 예약을 거부한다. cadence.c는 실제 전송 헤더와 가상 시계를 쓴다.
매 16,667µs마다 한 번 요청하고 하단 준비에 3ms가 걸린다고 가정했다.
상단 기준 하단 위상 8ms, 요청 시점 12ms이면 60회 모두 성공하지만 요청 시점을 2ms로
옮기거나 하단 위상만 2ms로 바꾸면 30회만 성공한다. 실제 이벤트 간격은 측정 전이다.
실기 일괄 시험에서 같은 게임의 단일 화면과 확장 화면을 비교하고 두 화면 플립 시각,
예약 거절 횟수, 코어 실행 시간과 CPU 클럭을 함께 수집한다. 폭발 장면과 메뉴 복귀를 포함한다.

## 재현

기존 front-family-independent-1225 빌드 디렉터리, 전용 캐시와 마운트 네임스페이스가 필요하다.
빈 작업 경로에서 빌드하며 기존 결과를 덮어쓰지 않도록 별도 캐시 사본을 준비한다.

~~~bash
export TMPDIR=/dev/shm
bash "$A/test.sh"
work=$(mktemp -d /dev/shm/rows149.XXXXXXXX)
bash "$A/build.sh" "$work"
unshare -m --propagation private bash "$A/image.sh"
bash "$A/regression.sh"
bash "$A/../front-ota/transport130/ota.sh" --installed-148
~~~

A는 이 문서가 있는 디렉터리의 절대 경로다. OTA는 로컬 시험용 키와 가상 슬롯을 사용한다.
실제 SD 부팅이나 GitHub 온라인 설치를 검증하지 않았다.

## SHA-256

~~~
cf9695b3b2ad05232f46847118ea0bdab8b6df40d10bd018858f4c97c19a986f  DuoLite-Front-Rows149-PRIVATE-UNTESTED.img
f7a5d1b4f1f6b993d44693c5976abd323f92bd2ce60e63603e7fdbe0ccd99b11  DuoLite-Front-Rows149-PRIVATE-UNTESTED.img.gz
~~~
