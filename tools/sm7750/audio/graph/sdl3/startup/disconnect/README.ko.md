# 재생 도중 서버 중단 시험

상위 startup 안내대로 준비한 독립 시험 폴더를 복사한다. SRC는 원래 시험 폴더,
HERE는 이 디렉터리, CC는 SDL3가 있는 공용판 ARM64 컴파일러다.
복사본에서 실행한다. 기존 client와 graph.py, handoff.py는 교체된다.

    set -eu
    python3 -B "$HERE/prepare.py" "$SRC"
    cp "$HERE/fault.py" .
    "$CC" -O2 -Wall -Werror pump.c -lSDL3 -o client
    PLUGIN=./final SDL71_CANDIDATE=1 TEST_FRAMES=960 unshare --mount --propagation private bash test.sh "$SQFS" "$CONF"

가상 싱크에서 좌우 채널 표식을 읽고 시험용 PipeWire 자식만 종료한다.
주 스레드가 SDL 이벤트를 처리하며 콜백 종료까지 진행하는지 확인한다.
테스트가 서버를 재기동하고 같은 홈 프로세스의 복귀 효과음 두 개를 대조한다.
before.raw와 before-*.log는 중단 전 자료다. 중단 후의 무음 콜백 완료는
게임 소리가 자동 복구됐다는 뜻이 아니다. 실기와 실제 게임은 별도 검증 대상이다.
