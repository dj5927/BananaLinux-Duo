# SM7750 PSP 93차 오프라인 시험

Duo 및 Duo Lite Plus 전용이다. Lab92의 실행 허용 목록과 음소거 정책은 유지한다.
전용 빈 디렉터리에서 build.py에 SM Buildroot out, Lite SDL3 원본 보관 디렉터리,
lite-psp-sync/psp/SDLMain.cpp 순서로 인수를 준다. 로컬 입력 파일은 해시를 검사한다.
두 바이너리를 배포하거나 시스템 SDL3에 덮어쓰지 않는다.

검증 명령은 unshare --mount --propagation private bash /경로/test.sh /경로/Lab92.sqfs /경로/out 이다.
QEMU와 SM 도구 체인이 필요하다. 실제 DRM 장치는 사용하지 않는다.

* PPSSPPSDL SHA-256 ac81ade820cd25e2c0b4a17e64edeb33e0c9828b45c894531807d6e742c211fd
* libSDL3.so.0 SHA-256 3c18331841f5b139ba86a89f434fc95fcb3e4117166b6dcc1bcd1d9bafe9ed90
* 원본과 SDL3 전역 내보내기 목록 일치. Lua os_tmpname 링크 경고가 남았다.
* 실제 ARM64 SDL3에서 잘못된 FD에 GET_LEASE 실패 후에도 입력 초기화와 VT_SETMODE를 호출하던 현상을 재현했다. 수정 후 오류가 보존되고 같은 호출이 사라졌다.
* fixture.c는 생성한 C 함수에 가짜 DRM 응답을 제공한다. 양쪽 모델 환경과 커넥터, CRTC, 모드, 임대 객체 수 및 구성 오류를 검사했다.
* GLES 전용이다. 게임 상태 G/M 및 일시정지 P 통신 코드는 포함했다. 실제 감독 프로세스 연결, 패드 전환, 렌더링과 사운드는 미검증이다. 정상 경로의 udev 입력도 별도 확인해야 한다.
