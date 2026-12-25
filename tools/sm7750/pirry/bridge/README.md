# SM7750 Lab65 새턴 실행 연결

비공개 SD 시험용이다. 공용판의 음소거 정책과 OTA 차단을 유지한다.
게임 실행 중 상단은 새턴이 쓰고 하단 메뉴와 F 키는 BananaFront가 처리한다.
기존 RA 허용 목록은 그대로 둔다. PS2 등 다른 SA는 이 경로로 실행되지 않는다.

1. sa-panel의 stage.py 적용 후 별도 UI 사본에 duo-sa/ps2/horizontal 패치를 적용한다.
   이 디렉터리에서 python3 -B bridge.py UI_COPY 를 실행한다.
   검사 명령을 제거하므로 계측용 빌드와 구분한다. 바뀐 헤더의 의존 파일을 포함해
   대상 도구로 다시 빌드하고 strip한 banana-ui를 준비한다.
2. 상위 pirry 단계에서 생성한 비활성 Lab64 루트를 별도 사본으로 준비한다.
   python3 -B install.py ROOT banana-ui 로 등록한다. 배포 중인 루트에 실행하지 않는다.
3. root 권한의 격리된 검사 환경에서 python3 -B gate.py ROOT UI_COPY/src 로
   보드와 실행 명령, 표식 파일을 검사한다. bash library.sh ROOT NEW_DIR 로
   qemu-aarch64에서 두 보드의 한국어 및 영어 목록을 확인한다.
   NEW_DIR은 존재하지 않는 경로여야 한다. 빈 파일로만 검사한다.
4. 패킹 후 읽기 전용으로 마운트한 루트에도 3단계를 반복한다.
   Lab65에서 두 언어와 두 보드, RA 조합 528개 중 기존 25개 허용,
   새턴 설정 48개와 게임별 분리를 확인했다.

실제 GPU 출력, 패드 인계, 프레임 속도, 스피커, SD 부팅은 미검증이다.
