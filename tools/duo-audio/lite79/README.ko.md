# Duo Lite 비공개 오디오 시험

Cpu63 전용이다. 독립된 작업 폴더와 읽기 전용 원본 위의 임시 overlay를 사용한다.
실제 운영 루트에는 적용하지 않는다. 출처가 확인된 빌드 디렉터리만 사용한다.

- SDL은 Lite SDL 3.4.10 소스와 buildroot-build가 있는 폴더다.
  KMS_OBJ는 Lite 전용 SDL_kmsdrmvideo-owner-v2.o이며 STOCK은 Cpu63
  usr/lib/banana/owner-gpu-test/libSDL3.so.0이다.
- PW는 Lite PipeWire 1.2.8 Meson 빌드 경로다. STARTUP은 저장소의
  tools/sm7750/audio/graph/sdl3/startup이다. 같은 소스 변환을 Lite 컴파일러로 실행한다.
- ROOT는 쓰기 가능한 폐기용 overlay다. 원본과 다른 브랜치는 유지한다.

    set -eu
    python3 -B "$HERE/build.py" "$SDL" "$KMS_OBJ" "$STOCK" v1
    python3 -B "$STARTUP/build.py" "$PW" plugin defer
    python3 -B "$HERE/stage.py" "$ROOT" v1/libSDL3.so.0 plugin/libasound_module_pcm_pipewire.so

기존 화면 출력 오브젝트를 넣은 대조 빌드가 기존 SDL3와 일치할 때만 ALSA를 바꾼다.
재생은 첫 쓰기로 시작하고 녹음은 기존 시작 절차를 유지한다. PipeWire 출력의
period-size와 headroom을 48 kHz에서 각각 960프레임으로 맞춘다.
홈의 30ms 설정은 유지한다. SDL3를 공유하는 PPSSPP와 ARMSX2의 두 파일 목록과
상호 참조 해시를 함께 갱신한다. 원본 및 시험 파일 해시가 다르면 중단된다.

이 과정은 루트 준비 단계다. 이미지 생성 시 전체 파일 목록과 source_receipt_sha256을
다시 만든 뒤 압축 루트에서 재검사해야 한다. 장치 부팅과 실제 스피커 출력은 별도 시험 대상이다.

## Audio80에서 적용할 추가 변경

Audio79의 PS2 방식 인계 시험에서 홈 복귀 첫 효과음 일부가 누락됐다.
Audio80은 새 Cpu63 overlay에서 위의 stage.py 대신 stage80.py를 사용한다.
LITE는 원래 Cpu63과 동일한 UI 빌드 폴더이며 ui, rebuild.sh, banana-ui가 필요하다.
공유 오브젝트나 원본을 변경하지 않도록 별도 빈 작업 폴더에서 실행한다.
HERE, LITE, ROOT는 절대 경로로 지정한다. CC와 CXX는 Lite ARM64 컴파일러다.

    mkdir -p ui/src
    cp "$LITE/ui/src/"{sound.h,menu_pcm_recovery.h,duolite_shared_audio.h} ui/src/
    ln -s "$LITE/ui/rnds" ui/rnds
    python3 -B "$HERE/prime.py" "$LITE/ui/src/sound.cpp"
    python3 -B "$HERE/link.py" "$LITE"
    python3 -B "$HERE/stage80.py" "$ROOT" v1/libSDL3.so.0 plugin/libasound_module_pcm_pipewire.so
    mkdir replay
    (cd replay && bash "$HERE/replay.sh" "$ROOT" "$PWD/../ui")

재생 시험은 실제 Lite sound.cpp의 releaseForGuest(false,false)를 사용한다.
실제 게임 대신 스테레오 신호를 보내며 물리 출력 대신 파일에 기록한다.
16비트와 32비트 출력 모두에서 홈 진입과 복귀 효과음, 전체 게임 신호,
그래프와 재생 대상의 버퍼 경고를 확인한다. 타이밍은 QEMU 환경의 결과다.
