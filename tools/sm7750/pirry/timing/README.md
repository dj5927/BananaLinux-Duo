# Pirry 오디오와 CPU 배정 검사

## 확인한 동작

- Lite의 SD 이미지에서 추출한 SM6125 DTB에 CPU 0~3은 capacity-dmips-mhz
  0x400, 뒤 네 코어는 0x666으로 기재돼 있다. 기존 메인 오브젝트는 YabauseExec
  루프 전에 YabThreadSetAffinityRaw(0xF)를 호출한다. 스레드 구현은 이 값을
  sched_setaffinity에 넘긴다. 호출 성공 시 메인 루프가 앞의 네 코어로 제한된다.
- Lite와 SM7750 양쪽 소스를 각각의 컴파일 옵션으로 전처리해 SH2 코어 3과 SH2Dyn,
  비디오 코어 1을 확인했다. CPU 배정 패치는 두 스레드 함수를 비워 부모의 허용
  CPU 집합을 상속한다. 커널 주파수 정책, 발열 제한, CPU 온라인 상태는 변경하지 않는다.
  두 결과물에서 각각 11개와 15개 명령을 가진 함수를 단일 ret로 대체한 것을 검사한다.
- SDL2의 기존 호출은 장치가 반환하는 형식 변경을 허용했다. 믹서는 44.1kHz,
  S16 스테레오를 전제로 한다. 48kHz float 스테레오, 4096 프레임을 강제한
  시험 드라이버에서 콜백이 32768바이트였고 기존 목표 채움량은 13023프레임으로
  7056프레임 용량보다 컸다. 변경 후 SDL2가 변환을 담당해 콜백은 2048바이트,
  초기 채움량은 기존 기본값인 2940프레임이다. 실제 기기에서 같은 형식이
  협상됐다는 증거는 없다. 첫 소리 지연이나 게임 속도의 실측 개선 폭도 미확인이다.

## 재현

기종마다 별도 복사본에서 실행한다. SOURCE는 신뢰하는 비공개 Pirry 소스 및
banana-build 디렉터리가 있는 루트다. MAIN_CPP와 MAIN_OBJ는 Fps61에서 만든
해당 기종의 main.cpp와 main.o다. CC, STRIP, OBJDUMP는 대응하는 AArch64 도구다.
CPU 패치를 적용하려면 마지막 build.py까지 실행한다.

    python3 -B prepare.py "$SOURCE"
    python3 -B compile.py "$SOURCE" "$CC"
    python3 -B verify-main.py "$SOURCE" "$MAIN_CPP"
    python3 -B build.py "$SOURCE" "$MAIN_OBJ" sndsdl.o "$STRIP" "$OBJDUMP"

fixture.sh는 시험 전용 SDL2를 만든다. SAT13_SDL은 원본 configure와 Makefile,
오브젝트가 있는 SDL2 디렉터리다. fake 폴더의 라이브러리를 이미지에 넣지 않는다.
RUNTIME은 실제 기종용 SDL2 경로다. 경로는 절대 경로를 쓴다.

    bash fixture.sh "$SAT13_SDL"
    SDL_AUDIODRIVER=dummy qemu-aarch64 -L "$ROOT" -E LD_LIBRARY_PATH="$RUNTIME:$ROOT/usr/lib:$ROOT/lib" ./check
    SDL_AUDIODRIVER=dummy qemu-aarch64 -L "$ROOT" -E LD_LIBRARY_PATH="$PWD/fake/build/.libs:$ROOT/usr/lib:$ROOT/lib" ./negotiation

기종별로 4회 재개방 후 잠근 상태에서 합성한 스테레오 131072프레임을 대조했다.
Lite 시험 이미지의 엔진, 감독 프로그램, 실행 스크립트에 기록된 해시는 함께 갱신하고
상위 디렉터리의 verify-lite.sh로 대조한다. 공용판은 상위 stage.py의 비공개
시험 폴더까지만 제작한다. 게임을 실행하거나 펌웨어를 배포하지 않는 검사다.

## 게임별 설정과 표시 시간

    python3 -B settings.py ROOT/usr/libexec/banana
    python3 -B test-frames.py
    python3 -B frames.py PATH_TO_COMPLETED_PIRRY_LOG

settings.py는 임시 폴더에서 해상도 3종과 프레임 건너뛰기, 컴퓨트 셰이더,
인터레이스 높이 옵션을 조합한다. 한글 제목 2개의 독립적인 설정 결과 48개를 비교한다.
SM7750에서는 시험 폴더의 usr/libexec/banana/sm7750/pirry를 인자로 사용한다.

Lite에서 시험 종료 후 다음 게임 실행 전에 /data/banana/owner-sa-test/pirry/logs/pirry-test.log를
검사한다. frames.py는 파일 끝 64 KiB 안의 완전한 duo-frame 숫자 행만 집계한다.
window_fps는 기록 구간의 제출 프레임 수와 경과 시간으로 계산한다. 구간 사이의 시간과
첫 프레임 이전의 에뮬레이션 시간이 빠지므로 게임 자체의 FPS와 다를 수 있다.
read_ms는 GL 읽기, rotate_hud_ms는 회전과 HUD 합성, flip_ms는 표시 요청과
확인 대기의 프레임당 평균이다. windows가 0이면 측정 자료가 부족하다.
test-frames.py의 숫자는 계산 확인용 합성 입력이다.
