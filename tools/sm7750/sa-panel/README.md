# SM7750 하단 설정 패널 비교

Lab54 소스 사본에 PS50의 하단 패널과 검사 명령을 이식한다.
기존 게임 실행 허용 목록이나 실제 패드 소유권 전환 코드는 변경하지 않는다.
테스트용 실행 파일은 이미지에 설치하지 않는다.

1. 별도 작업 공간에 Lab54 UI 소스와 PS50 UI 소스를 준비한다. 각 폴더 아래에 src가 필요하다.
   Lab54는 node54의 sound.cpp를 포함한다. 비공개 소스와 기준 이미지는 이 저장소에 포함되지 않는다.
2. `python3 stage.py SM_UI_COPY PS50_UI` 실행 후 Lab54용 도구로 UI를 다시 빌드한다.
   입력과 결과 파일의 SHA-256을 검사하며 이미 적용된 사본은 거부한다.
3. 기준 PS50에서 owner-dashboard-check로 만든 menu-ko 및 menu-en을 준비한다.
   `bash run.sh LAB54_ROOT SM_UI_COPY/banana-ui /path/to/menu stock`으로 비교한다.
4. 입력 재생 검사는 별도 menu-ui 사본에서만 수행한다. PS50의 armsx2-owner-menu.h를
   src에 복사하고 main.cpp 첫 줄에 해당 헤더를 include한다.
   menu-ui 상위에서 tools/duo-sa/ps2/evdev/inject.py를 실행하고 다시 빌드한다.
   run.sh의 바이너리를 menu-ui/banana-ui로 바꾸고 매번 새로운 출력 폴더로 검사한다.
   두 환경 변수를 모두 해제하면 hat, TEST_BUTTON=1은 버튼, TEST_STICK=1은 스틱이다.

두 보드 식별자와 한국어·영어, 네 가지 검사 방식의 조합 16개에서 각각 35장과
게임별 설정 파일이 PS50과 바이트 단위로 일치했다. PS2의 내부 해상도, 출력 크기,
EE 속도와 스킵, 터보 배율은 중복과 값도 확인했다. C++과 셸의 실행 허용 검사에서
각각 528개 조합 중 25개만 통과했다.

기존판과 이식판 모두 fork-standalone-style-check에서 SwanStation까지 통과한 뒤
RPG 단계에서 실패한다. SM7750의 boardEmulatorSystem은 EasyRPG와 MKXP를 제외하므로
openGame이 RPG 설정을 만들지 않는다. 전체 메뉴 통과로 집계하지 않는다.
이 검사는 QEMU의 가상 입력을 사용한다. 실제 게임 중 패드 전환, 설정이 적용된 렌더링,
속도와 사운드는 별도 검증이 필요하다.
