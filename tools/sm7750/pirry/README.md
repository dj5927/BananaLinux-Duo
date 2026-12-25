# Saturn FPS 응답과 SM7750 시험 실행기

## Lite

Pad59의 실행기는 fps 파일에 순번을 쓰고 3초 이내의 control-ack를 기다렸다.
기존 Pirry는 파일을 지우고 화면 표시를 전환했으나 순번을 회신하지 않았다.
그 결과 첫 요청 이후 실행기가 추가 명령을 거부할 수 있었다.

SAT39 전용 main.cpp 사본 옆에 fps.h를 놓고 python3 fps-port.py main.cpp를
한 번 실행한 뒤 원래 빌드 방식으로 다시 링크한다. 기존 내부 메뉴의 이벤트는 유지한다.
실행기에서 받은 요청은 에뮬레이션 루프가 한 번만 적용한다. 순번을 확인하고,
이전 응답을 덮어쓰지 않으며 응답 공개가 실패하면 표시 상태를 복원한다.
이미지 제작 시 엔진 해시를 감독 프로그램에, 감독 프로그램 해시를 실행 스크립트에 갱신한다.

    bash verify-lite.sh EXTRACTED_FPS61_ROOT CROSS_GXX

실제 이미지에서 읽은 감독 프로그램과 별도 AArch64 시험 루프로 32회 전환,
처리 중 재요청, 잘못된 순번, 오래된 응답을 검사했다. 표시 상태 응답은 게임 속도
측정값이 아니다. 실제 OSD 렌더링은 기기에서 확인해야 한다.

## Duo 및 Duo Lite Plus

Lab54의 버전 조회는 성공하지만 본 실행 경로는 컴파일 검사 전용으로 종료한다.
해당 파일은 그대로 둔다. 별도 시험 빌드는 공용판 기종 및 부팅 검사, 읽기 전용
시험 마커, UID 1000, 상단 화면 세션과 실제 DRM lease의 객체를 검사한다.
디스플레이 검사에서 카드 설정을 변경하지 않는다. 게임 실행 전에 SDL로 물리 패드
한 개의 GUID와 이름을 얻는다. 기존 17버튼 이상 배열을 가정하며 실제 매핑은 미확인이다.

이 폴더를 비어 있는 별도 작업 디렉터리에 복사하고 신뢰하는 비공개 빌드 입력을 사용한다.
SM_PIRRY는 기존 SM7750 banana-build, SAT39는 Lite main.cpp 및 lite-surface.h가
있는 폴더, GUARD는 pirry-owner-test-guard.h, SM_UI_SRC는 Lab54 UI의 src다.
RUNTIME에는 strip한 SM7750 실행 파일과 sa-display에서 만든 공용판 SDL2만 넣는다.

    python3 -B build.py SM_PIRRY SAT39 GUARD SM_UI_SRC
    mkdir runtime
    "$CROSS_STRIP" -o runtime/yabasanshiro yabasanshiro
    cp -L "$SDL_BUILD/build/.libs/libSDL2-2.0.so.0" runtime/
    bash test.sh LAB54_ROOT runtime "$CROSS_GXX" runtime/yabasanshiro
    python3 -B stage.py PAD59_ROOT runtime scratch
    python3 -B test-stage.py scratch
    bash fps-qa.sh "$CROSS_GXX" scratch/usr/libexec/banana/sm7750/pirry/supervisor.py LAB54_ROOT

모의 DRM 구성 2건 허용, 23건 거부와 기본 환경의 기동 거부를 검사했다.
준비 폴더에 기동 마커를 만들지 않는다. 실제 UI 실행 허용 목록과 Lab54 이미지는
변경하지 않았다. 실기에서 패드·GLES·오디오·종료 후 화면 복귀를 확인해야 한다.
