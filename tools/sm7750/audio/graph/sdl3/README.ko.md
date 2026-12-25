# SM7750 PS2 오디오 전환 비교

신뢰하는 별도 Linux 빌드 환경에서 이 폴더만 빈 작업 디렉터리에 복사한다.
GRAPH는 상위 graph 폴더이며 AUDIO는 tools/duo-audio 경로다. 부모 HANDOFF.md를
따라 menu-handoff를 이 디렉터리에 빌드한다. SDL_SRC는 공용판 전용 빌드 트리의
banana-sdl3-3.4.10, CC는 같은 ARM64 도구 모음의 GCC다. ROOT는 읽기 전용으로
마운트한 Lab70 루트다. SQFS는 Lab70의 A.sqfs, CLIENT는 Layout51의 client.conf다.

    mkdir aligned
    cp "$AUDIO/front-wp.conf" aligned/
    sed 's/period-size = 1024/period-size = 960/;s/headroom = 512/headroom = 960/' "$AUDIO/front.conf" >aligned/front.conf
    python3 -B prepare.py "$GRAPH"
    "$CC" -O2 -Wall -Werror client.c -lSDL3 -o client
    python3 -B candidate.py "$SDL_SRC"
    bash loader.sh "$ROOT"
    bash compare.sh "$SQFS" "$CLIENT"

SDL3의 ALSA 재생 스레드가 첫 쓰기 전에 PCM을 시작하는 동작과 시작 임계값 1에
따라 첫 쓰기에서 자동 시작하는 동작을 비교한다. 녹음 경로는 변경하지 않는다.
원본 빌드의 오브젝트와 이미지에 덮어쓰지 않는다. SDL3 시험 프로그램은 ARMSX2와 같은
부동소수점 콜백 API를 사용한다. 각 실행은 사운드 장치 없이 하나의 PipeWire 그래프에서
홈 효과음 2개, 48 kHz 합성 스테레오 9600프레임, 복귀 효과음 2개를 순서대로 출력한다.
실제 게임, 패드, 물리 오디오 경로는 사용하지 않는다.

각 로그는 S16과 S32를 순서대로 검사하며 첫 오류에서 중단한다. 따라서 시도한 출력
건수가 다를 수 있다. 보고서에서 파형 일치와 경고를 분리하며 경고가 하나라도 있으면
종료 코드 1을 반환한다. QEMU 및 파일 출력 시간은 스피커 지연 측정값으로 쓰지 않는다.

Lab70 최초 비교에서 기존판은 5회 중 2회 두 형식의 파형 검사를 마쳤다.
9개 출력 중 게임음 2개는 8640프레임만 남았고 별도 1개는 홈 효과음 대조에 실패했다.
수정 후보는 5회 모두 두 형식이 일치했다. ALSA 버퍼 부족 경고는 기존판 7개,
후보 0개였다. PipeWire 그래프 처리 지연 경고는 양쪽 모두 6개였다.
따라서 두 빌드 모두 무경고 판정은 실패했다. 이 후보를 공개판에 설치하지 않았다.
