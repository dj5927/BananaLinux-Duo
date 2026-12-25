# Lab70 홈과 PS2 오디오 전환 시험

SM7750의 전용 시험용 PipeWire 1.2.8과 SDL3 후보를 사용한다.
이 스크립트는 배포 루트, 시스템 ALSA, 실제 스피커를 수정하지 않는다.

## 변경점

- 재생용 ALSA 플러그인을 연결만 한 상태로 준비한다. 기존 플러그인은 prepare에서
  활성화된 그래프에 바로 연결한다. 비활성 연결만 적용하면 포맷 협상 대기 중 멈추므로
  재생 시에는 기존 start에서 활성화한 뒤 협상을 진행한다. 녹음 동작은 유지한다.
- 홈의 48 kHz 전용 경로에서 PCM을 새로 열면 960프레임 무음을 먼저 쓴다.
  최초 효과음 앞에 최대 한 주기 분량을 추가한다. 이미 열린 장치에는 반복하지 않는다.
  쓰기 실패 및 부분 쓰기는 재생 준비 실패로 처리한다.
- 동일한 빌드 디렉터리의 컴파일 명령과 링크 명령을 읽고 별도 위치에서 빌드한다.
  컴파일러가 기록하는 소스 경로를 정규화한다. 빌드 입력은 신뢰하는 사본만 사용한다.

## 재현

빈 작업 폴더에서 상위 sdl3 안내대로 client, candidate, aligned, graph.py, handoff.py를
준비한다. GRAPH는 tools/sm7750/audio/graph, HERE는 이 폴더, UI는 Lab70 UI 트리,
PW는 원래 PipeWire Meson 빌드 디렉터리(pw), CXX는 공용판 ARM64 컴파일러다.
준비 스크립트가 이 시험 폴더의 handoff.py를 바꾸므로 다른 비교 시험과 섞지 않는다.

    python3 -B "$HERE/build.py" "$PW" final defer
    python3 -B "$HERE/prime.py" "$UI/src/sound.cpp"
    "$CXX" -O2 -std=c++17 -DBANANA_ALSA -DBANANA_SM7750_OWNER_TEST -I"$UI" -I"$UI/src" "$GRAPH/menu-handoff.cpp" sound.cpp -lasound -lpthread -o menu-handoff
    python3 -B "$HERE/prepare.py"
    export PLUGIN=final SDL71_CANDIDATE=1 TEST_FRAMES=960
    for n in 1 2 3 4 5; do
        unshare --mount --propagation private bash "$GRAPH/sdl3/test.sh" "$SQFS" "$CLIENT" >"final$n.log" 2>&1 || echo failed >>"final$n.log"
    done
    python3 -B "$HERE/check.py" final{1..5}.log

각 로그에서 두 출력 형식, 홈 효과음 8개, 스테레오 합성음 2개, 그래프와 대상 장치
경고를 모두 검사한다. 5회 비교에서 플러그인만 변경했을 때 3회 통과했다.
두 실패 모두 32비트 홈 복귀 첫 스크롤 효과음의 앞 512프레임이 누락됐다.
홈 무음을 추가한 뒤 5회 통과했다. 초기화 시간은 실제 첫 소리가 들리는 시점과 다르다.
실제 게임의 재생 중 일시정지, 장치 분리, 오디오 서버 중단과 재연결은 검증하지 않았다.

별도 작업 경로에서 1회, 소스 경로 정규화 후 3회를 추가했다. 합계 9회 18개 출력에서
전체 파형과 무경고 검사가 통과했다. 정규화 후 두 경로에서 생성한 플러그인 SHA-256은
ac8e1b4c6cb6f4303819e2940dcf5a7503390f9b0cbae654155777c74395dc0c로 일치했다.
시험용 파일 출력 전용이다. Lab70의 물리 오디오 정책이나 파일은 변경하지 않았다.

## Lab77 압축 루트 재검사

Lab70 사본의 시험용 경로만 변경한다. prime.py를 적용한 UI와 전용 ALSA 플러그인,
PS2 전용 SDL3를 사용한다. PS2 armsx2-owner-manifest.json 안의 libSDL3.so.0
바이트 수와 SHA256도 갱신한 뒤 bridge/check.py를 통과해야 한다.
기존 오프라인 ABI 파일과 B 복구 슬롯은 유지한다.

준비된 시험 폴더에서 실행한다. UI_BIN은 strip한 banana-ui다.
스크립트는 압축 루트에서 세 파일을 대조한 뒤 해당 루트의 플러그인과 SDL3를
사용한다. 메뉴 측은 같은 음향 소스로 컴파일한 시험 프로그램을 사용한다.

    set -euo pipefail
    unshare --mount --propagation private bash "$HERE/packed.sh" "$SQFS" "$UI_BIN" "$PLUGIN_SO" "$SDL_SO" "$CONF" 2>&1 | tee packed.log
    python3 -B "$HERE/check.py" packed.log

disconnect 폴더에서 같은 시험을 할 때는 마지막 check.py를 제외한다.
중단 시험은 강제 종료로 발생하는 오류를 확인하며 정상 재생 검사의 대상이 아니다.
실제 스피커와 OTA는 계속 차단한다.
