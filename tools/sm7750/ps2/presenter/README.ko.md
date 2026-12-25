# SM7750 PS2 상단 화면 전달 시험

Lab67과 같은 공용판 도구를 사용한다. PS68 엔진은 Vulkan 프레임을 위쪽 행부터
RGBA로 공유한다. 별도 표시 프로그램은 프레임 번호가 복사 전후 동일한 짝수일 때만
RGB888로 변환한다. 상단 전용 SDL2가 640×360 또는 960×540을 1080×1920으로
회전 확대한다. 전체 해상도의 중간 버퍼는 만들지 않는다.

이 폴더의 파일을 빈 시험 폴더에 복사한다. DISPLAY_SRC는 tools/sm7750/sa-display,
PS2는 tools/duo-sa/ps2, CC는 공용판 aarch64-linux-gcc의 절대 경로다.
SM_SDL, SAT13_SDL, HUD는 sa-display의 기존 입력을 그대로 쓴다.
ROOT는 신뢰할 수 있는 Lab67 추출본이며 PS31은 기존 비공개 소스 폴더다.

    bash build.sh "$DISPLAY_SRC" "$SM_SDL" "$SAT13_SDL" "$HUD"
    python3 -B present.py "$PS31/armsx2-presenter.c"
    "$CC" -O2 -Wall -Werror -I"$PS2/output" present.c -lSDL2 -ldl -o presenter
    bash test.sh "$ROOT" "$CC" "$DISPLAY_SRC/screen.c"
    bash verify.sh "$ROOT"

test.sh는 가상 DRM 장치를 사용한다. 실제 SDL2에 합성 RGBA 프레임을 넘겨
두 보드와 두 크기에서 출력 전체를 비교한다. 잘못된 CRTC 응답을 받은 뒤
다음 프레임 요청도 거부해야 한다. verify.sh는 라이브러리 선택 및 세션 없는
요청의 거부를 확인한다. 실기 프레임 표시, 성능, 패드나 하단 메뉴는 검사하지 않는다.

비공개 실행기 연결 시 표시 전용 폴더는 /usr/lib/banana/sm7750-ps2-test/presenter다.
SDL2 경로는 이 프로세스에만 지정한다. 엔진은 SDL3를 계속 사용한다.
BANANA_SM7750_PS2_PRESENT 값은 sm7750-ps2-v1이고 상단 lease 환경은 sa-display와
동일하다. UID와 GID는 1000이며 표시 프로세스에만 상단 lease를 전달한다.
이 단계에서는 표식 파일이나 실행 경로를 설치하지 않는다.
