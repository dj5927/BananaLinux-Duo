# Lab70 공용판 PS2 실행 연결

비공개 외장 SD용이다. Lab67의 음소거 및 OTA 차단은 유지한다.
실제 게임 부팅, 패드 인계, GPU 속도, BIOS 인식, 저장과 복구는 실기 미검증이다.
개인 BIOS, 게임, 기기 이미지와 비공개 빌드 입력은 포함하지 않는다.

1. 상위 PS68 panel.py를 적용한 공용판 UI 소스 사본에서
   python3 -B route.py UI_COPY/src 를 실행한다. main.cpp, library.cpp,
   settings.cpp, settings_gamepanel.cpp와 변경 헤더 의존 파일을 다시 빌드한다.
   공용판 도구로 링크하고 strip한 실행 파일을 UI로 지정한다.
2. ROOT는 비어 있는 작업 공간에 만든 Lab67 루트 사본, LITE는 Cpu63 루트다.
   PRODUCTS에는 PS68 armsx2-sdl과 PS69 presenter/presenter 및
   presenter/libSDL2-2.0.so.0만 준비한다. 수정 전에 각 빌드 검사를 통과해야 한다.
   아래 단계는 소유권을 보존하는 별도 Linux 환경에서 실행한다.

       python3 -B stage.py ROOT LITE PRODUCTS UI
       python3 -B gate.py ROOT UI_COPY/src
       bash library.sh ROOT NEW_CAPTURE_DIR
       bash packed.sh ROOT

3. 패킹한 SquashFS를 읽기 전용으로 마운트하고 2의 검사 세 가지를 반복한다.
   profiles.py에는 루트 다음에 horizontal의 18개 입력 재생 결과 폴더를 넘긴다.
   대상 Python으로 실행할 때는 PYTHONHOME을 마운트한 루트의 usr로 설정한다.

PS2 표식과 정확한 명령을 확인하고 BananaFront가 실행기를 직접 실행한다.
실행기는 부모가 만든 PID별 상태 파일 이름, 공유 부팅 정보, 기종, 상단 화면,
명령 FIFO, 외장 ROM 경로와 BIOS 폴더를 검사한다. 실제 카드를 쓰기 전에
PS2 BIOS는 /data/bios/ps2, 게임은 /data/roms/ps2 아래에 준비한다.
상단 화면 권한은 표시 프로세스에만 전달한다. 두 프로세스가 공유하는 프레임
크기는 640×360 또는 960×540이며 내부 해상도와 별개다. 기존 Lite 저장 경로와
분리해 /data/banana/sm7750-sa-test/ps2 아래를 사용한다.
