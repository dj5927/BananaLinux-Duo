# SM7750 새턴 무음 시험판의 오디오 처리 속도

Lab65 세션의 ALSA 기본 장치는 null이다. 이 장치는 PCM을 재생 시간만큼
기다리지 않고 받아들인다. SDL2 콜백이 너무 자주 실행되면 새턴의 버퍼를
비우며 CPU 시간을 소모한다. 이 문제는 게임이나 BIOS 없이도 재현할 수 있다.

상위 stage.py는 공용판 전용 무음 설정 경로일 때만 SDL dummy를 선택한다.
화면 시험용이므로 소리가 나지 않는다. 실제 ALSA 및 front-audio 설정은 유지한다.
이 변경은 Lite와 RetroArch에 적용되지 않는다.

실행할 때는 신뢰하는 빌드 루트를 사용한다. CC는 대상 sysroot가 있는 ARM64 컴파일러다.

    "$CC" -O2 -Wall -Werror pace.c -lSDL2 -o pace
    python3 -B test-pace.py "$ROOT"

기존 현상은 bash run.sh "$ROOT" alsa 로 비교한다. 이 시험은 ALSA 설정을
해당 루트의 muted-alsa.conf로 고정하며 과속일 때 종료 코드 1을 반환한다.
실제 ALSA 장치나 게임을 실행하지 않는다.

QEMU에서 44.1 kHz, 512 프레임, 스테레오 S16 콜백을 150 ms 예열한 뒤
1초 동안 호출량과 프로세스 CPU 시간을 기록한다. Lab65의 ALSA null은
366395904 프레임, Lab67의 dummy는 3회 모두 46080 프레임이었다.
dummy의 타이머 정밀도와 호스트 부하에 따라 차이가 생길 수 있다.
35~55 프레임/ms 범위 검사는 과속과 정지를 찾기 위한 것이며 실제 오디오
동기화나 게임 속도를 보증하지 않는다.
