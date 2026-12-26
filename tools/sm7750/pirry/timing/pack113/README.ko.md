# 새턴 표시 시간 기록 113

라이트 Sat113과 공용 Lab113은 새턴 종료 후 기존 pirry-test.log 맨 아래에 Pirry timing 행을 추가한다. 별도 메뉴 조작은 필요 없다. 다음 실행 시 이 파일은 초기화된다.

| 대상 | 로그 경로 |
|---|---|
| 라이트 | /data/banana/owner-sa-test/pirry/logs/pirry-test.log |
| 공용 | /data/banana/sm7750-sa-test/pirry/logs/pirry-test.log |

## 해석

- windows가 0이면 집계할 정상 구간이 부족하다. 로그 끝 64KiB에서 형식과 시간 검사를 통과한 숫자 행만 사용한다.
- excluded_menu_windows는 일시정지 중이거나 복귀 직후라서 제외한 구간 수다. 왕복할 때마다 최대 한 구간의 정상 플레이도 함께 빠질 수 있다.
- window_fps는 표시 완료 기준이다. 프레임 건너뛰기 상태에 따라 게임 내부 진행 속도와 다를 수 있다.
- read_ms는 GPU 화면 읽기, rotate_hud_ms는 회전과 HUD 합성, flip_ms는 표시 요청과 확인 대기의 프레임당 평균이다. 나머지 시간은 에뮬레이션과 다른 대기를 포함한다.

## 빌드 및 확인

기존 resume104/build.py에 --pause-markers 옵션을 추가해 각 SDK로 빌드한다. 일회용 루트에서 Idle107과 Lab111 구성을 준비하고 이 디렉터리의 stage.py ROOT ENGINE을 각각 실행한다. 원본 및 교체 엔진, 실행기의 해시를 확인한다. 라이트는 조립 시 source_receipt_sha256과 front-variant를 새로 작성한다. 공용은 A와 B의 해시를 반영한 부팅 init 두 개를 다시 생성한다. 설치된 SD 카드에서 스테이징하지 않는다.

~~~bash
python3 -B compare.py "$OLD" "$NEW"
PYTHONHOME="$NEW/usr" qemu-aarch64 -L "$NEW" "$NEW/usr/bin/python3.14" -B test-packed.py "$NEW"
python3 -B test-window.py "$SDL_PANEL_C" "$LITE_MAIN_CPP" "$LITE_CC" "$LITE_ROOT"
~~~

두 루트의 ARM64 실행기로 로그 누락, 잘린 첫 행, 메뉴 복귀, 연속 5fps와 파일 경로 포함 행을 검사했다. Lite SDL2의 표시 집계 코드와 합성 시계로 메뉴 4초와 지속 저속을 구분했다. 이전 이미지 대비 라이트는 13,794개 항목 중 7개, 공용은 8,993개 중 2개가 변경됐다. 설정된 변경 범위를 벗어난 파일이나 권한 변경은 없었다.

게임이나 BIOS를 사용하지 않았다. 실기 속도 개선, 공용 사운드 활성화 및 온라인 OTA 설치를 검증한 빌드는 아니다. 공용 기종은 기존 GPU 전용 부팅 설정을 유지한다. 두 이미지는 로컬 비공개 시험용이다.

~~~text
2def4aded8769c3d75303691dfc584d42909c8bec790d5525b6f610dee2a4754  DuoLite-Front-Sat113-PRIVATE-UNTESTED.img.gz
bbe07b7214178a578eb770f8bf504f1a00878b4281932275d8d2a172171106d5  DuoLite-Front-Sat113-PRIVATE-UNTESTED.img
daa7e573ea16551417e49dc6a1a5fc4f0f89e7f18b60b168c62388deb5b7c9bd  Duo-DuoLitePlus-Lab113-PRIVATE-UNTESTED.img.gz
942a035bcbcb421cc03867650afda98931bd5ed1a4d6a4f341de76832b88e8ad  Duo-DuoLitePlus-Lab113-PRIVATE-UNTESTED.img
~~~
