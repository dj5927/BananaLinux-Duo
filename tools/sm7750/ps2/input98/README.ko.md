# 98차 PS2 하단 메뉴 패드 인계

ARMSX2에서 VMManager::IdlePollUpdate가 일시정지 중에도 InputManager::PollSources를 실행했다.
게임을 일시정지해도 메뉴 입력이 게임 바인딩에 도달하는 경로가 있었다.
기존 BananaFront 메뉴와 명령 응답은 유지한다. 별도 Qt 창을 띄우지 않는다.

- CPU 루프에서 SDL 이벤트를 추적한다. 다른 입력 훅이 설치돼 있으면 덮어쓰지 않는다.
- 일시정지 성공 후 진행 중이던 입력을 중립으로 돌리고 새 SDL 입력을 차단한 다음 pause_ok로 응답한다.
- 복귀 직전 대기 중인 이벤트를 처리한다. 실행 상태 복원에 성공해야 필터를 해제한다.
- 메뉴에서 누른 버튼과 방향키는 놓을 때까지 차단한다. 축은 ±0.125 범위에 들어온 다음 다시 전달한다.
- 실제 기기의 커널 독점 입력 여부, 패드 재연결 및 운영 중 메뉴 인계는 미확인이다.

## 빌드 및 검사

공용판은 상위 build.py의 PS31 경로를 사용한다. 기존 Lab96의 폐기 가능한 오버레이에서 stage.py ROOT ENGINE으로 교체한다.
라이트는 tools/duo-sa/ps2/output/build-output.py --input98 TREE OUT ARCHIVE DEST로 별도 컴파일한다.
기존 Cpu63 오버레이에 Pad98 버전과 오디오 변경을 먼저 준비하고 lite.py ROOT ENGINE을 실행한다.
두 스테이징 스크립트는 각각 이번 시험 파일의 해시만 허용한다. 마운트한 실제 SD에는 적용하지 않는다.

각 도구 모음별로 빈 폴더에서 python3 -B test-pad.py OUT을 실행한다.
엔진의 실제 헤더와 모의 전달 함수를 사용해 ARM64 QEMU에서 16개 SDL 장치 번호를 시험한다.
python3 -B test-loop.py MAIN_CPP는 생성한 Main.cpp의 일시정지 및 복귀 분기를 모의 VM에 연결해 호스트에서 100회 반복한다.
실제 ROM과 BIOS를 사용하지 않는다.

빌드 경로를 바꿨을 때 Lite ELF에서 .note.gnu.build-id의 8바이트가 달랐다.
독립 마운트 공간에서 같은 경로를 재현한 결과 양쪽 엔진 모두 이미지에 넣은 바이너리와 완전히 일치했다.
