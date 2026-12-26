# 공용판 ScummVM 114 시험 기록

SM7750 공용 Lab113의 별도 A 슬롯 복사본에 라이트 Sat113 ScummVM 2026.4.0, 데이터, 라이선스와 게임별 설정 도구를 추가한다. 이전 B 복구 슬롯은 그대로 둔다. 라이트 SD에는 변경이 없다.

- 게임 폴더 안의 .scummvm 파일에는 게임 ID 한 줄을 넣거나 자동 감지를 위해 비워 둔다. 표준 경로는 /data/roms/scummvm 아래다.
- 기존 BananaFront 하단 게임 메뉴, 터치 마우스, 키보드 및 명령 FIFO 경로를 사용한다. 화면비와 필터링, 자막은 게임 시작과 재시작 시 다시 읽는다.
- 기존 공용판의 상단 전용 SDL2를 사용한다. 사운드는 공용판의 기존 무음 정책을 유지한다.
- 실제 SD에서 직접 적용하면 안 된다. 루트 권한의 격리된 빌드 환경에서만 사용한다. 공개 펌웨어 또는 OTA로 배포하지 않는다.

## 재현 순서

1. Lab113 UI의 독립 사본에 python3 -B ui.py ui/src 를 실행한다. 기존 공용 빌드의 clock46 컴파일 기록과 PS68 오브젝트를 사용해 작업 디렉터리에서 build.py 를 실행하고 ARM64 strip 처리한다.
2. Lab113 A를 읽기 전용 하위 레이어로 두고 임시 overlay 루트를 만든다. Sat113 A는 별도 읽기 전용으로 마운트한다. python3 -B stage.py ROOT LITE_ROOT STRIPPED_UI 를 한 번만 실행한다. 실패 시 overlay를 폐기한다.
3. bash check.sh ROOT UI_SRC EMPTY_SCAN_PATH 로 경로 허용 규칙과 양 기종 한글·영문 목록을 확인한다. SCAN 경로는 아직 없어야 한다.
4. 기존 공용 SD 빌드에서 새 A를 압축하고 양쪽 슬롯 해시를 갱신한 뒤 init과 ESP를 다시 생성한다. unshare -m --propagation private bash readback.sh A.sqfs UI_SRC STRIPPED_UI 로 확인한다.

## 검증 범위

실제 ARM64 UI 및 ScummVM 실행 파일은 QEMU에서 점검했다. test-launch.py는 물리 기기 판별과 자식 프로세스를 대역으로 교체하고 별도 임시 저장소에서 실행한다. 파일 이름의 공백과 한글, 옵션 전달, 잘못된 세션 차단, 재시작 1회 및 종료 정리를 검사한다. 실제 DRM 출력, 패드 입력과 터치 좌표, ROM 구동, 실기 복구는 미검증이다.

PS2 메뉴 캡처 18건과 A/B 모의 복구·확정 검사 24건을 통과했다. 가상 출력 검사는 실제 스피커 시험과 구별한다.

~~~text
87de9a06e5de1e65f32f080247e9afac97a621f32f5d2cc80853ab0a632c52a9  Duo-DuoLitePlus-Lab114-PRIVATE-UNTESTED.img.gz
c55c4d25ea71339592da9da8e939cb7115251e5de7352e260405cf0a0ac18aea  Duo-DuoLitePlus-Lab114-PRIVATE-UNTESTED.img
~~~
