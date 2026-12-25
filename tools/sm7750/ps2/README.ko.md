# SM7750용 ARMSX2 엔진 및 하단 메뉴 통신 시험

공용판 전용 빌드 트리와 검토한 PS31 소스 사본을 사용하는 독립 시험이다.
기기용 실행 항목이나 허용 표식을 설치하지 않는다. Lite의 바이너리와 라이브러리는 복사하지 않는다.

- PS31은 Main.cpp, GSHeadlessPresent.cpp와 두 banana_owner 헤더가 들어 있는 폴더다.
- OUT은 공용판 Buildroot 출력, PS2는 저장소의 tools/duo-sa/ps2 폴더다.
- DEST는 새 빌드 폴더, ROOT는 신뢰하는 Lab67 루트 사본이다.
- LITE_UI는 PS2 메뉴 헤더가 있는 Pad59 src, SM_UI는 Lab65의 src다.
- BRIDGE는 Cpu63의 run-owner-armsx2 파일이다. 시험에서는 OwnerBridge 클래스만 사용한다.

    python3 -B build.py "$PS31" "$OUT" "$DEST" "$PS2"
    bash smoke.sh "$ROOT" "$DEST/armsx2-sdl"
    "$OUT/host/bin/aarch64-linux-g++" -static -O2 -std=c++17 -I"$PS31" -I"$LITE_UI" -I"$SM_UI" round.cpp -o round
    setpriv --reuid=1000 --regid=1000 --clear-groups timeout 10 python3 -B round.py "$BRIDGE" ./round

링커 맵과 ARM64 명령을 확인해 프레임 공유 코드가 최종 실행 파일에 연결됐는지 확인한다.
기존 공용판 라이브러리로 버전을 읽고 유효한 세션이 없는 세 가지 요청이 모두 거부되는지 검사한다.
메뉴 시험에서는 실제 엔진의 요청 파일 처리, Python 브리지, BananaFront 상태 판독기와
메뉴 상태 머신을 연결한다. VM 일시정지와 재개만 모의 응답으로 대체한다.
상태 파일의 소유자는 UID 1000이어야 한다. Lite 기본값인 UID 0으로는 거부돼야 한다.

아직 공용판 표시 프로세스, 기종별 세션 검사와 게임 실행기 연결이 필요하다.
실제 GPU 출력, 게임 실행, 물리 패드, 오디오 및 세이브는 미검증이다.

## UI 사본 적용

    python3 -B panel.py "$SM_UI_COPY" "$LITE_UI"

SM_UI_COPY는 공용판 src의 독립 사본이다. main.cpp를 다시 컴파일한 뒤
기존 공용판 오브젝트로 링크한다. 일시정지와 재개를 기다릴 때만 폴링을
최대 12ms로 제한한다. 일시정지 확인 전에는 B 취소 이외의 조작을 막는다.
상태 파일을 읽을 때 공용판은 UID 1000을 요구한다.
이 패치는 기존 실행 허용 목록을 변경하지 않는다. PS2의 nativeEasy 진입은
실제 표시 프로세스와 세션 검증이 준비된 다음에 연결해야 한다.
