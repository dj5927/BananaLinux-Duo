# Duo Lite PPSSPP 효과음 복원

기존 Lite 배포 준비 폴더에는 PPSSPP가 UI/BackgroundAudio.cpp에서 읽는 기본 효과음
7개가 빠져 있었다. Lite 전용 실행 파일에서도 같은 WAV 파일 이름 7개를 확인했다.
소스 버전은 facf1f401c5fe1cf56c66463352c80ec1f2f7419이다.
파일 이름 중 sfx_leaderbord_submitted.wav는 소스에 적힌 철자를 그대로 사용한다.

이 도구에는 음원, 바이너리 또는 게임이 들어 있지 않다. 개인 시험용으로 보유한
동일한 PPSSPP 빌드 소스에서만 읽는다. SOURCE는 assets와 UI가 있는 소스 경로,
ROOT는 신뢰하는 Lite Pad82 작업 루트의 폐기 가능한 사본이다.
시스템 루트나 원본에서 실행하지 않는다. 기존 효과음이 있거나 버전, 길이, 형식,
해시와 PS2 참조가 맞지 않으면 중단한다. 준비가 중단되면 해당 사본을 폐기한다.

    python3 -B test-sounds.py "$ROOT" "$SOURCE"
    python3 -B sounds.py stage "$ROOT" "$SOURCE"
    python3 -B sounds.py check "$ROOT" "$SOURCE"
    python3 -B verify-psp.py "$ROOT"

준비 과정은 PPSSPP 파일 목록과 이를 참조하는 PS2 목록을 함께 갱신한다.
이후 이미지 생성기가 전체 루트 영수증을 다시 작성해야 한다. 압축 후 읽기 전용
루트에서 마지막 두 명령을 다시 실행한다. verify-psp.py는 해당 이미지의 실행기에서
구성 검사 함수만 불러온다. 신뢰하는 빌드 산출물에서만 사용한다.

Psp85에서 호스트와 대상 ARM64 Python으로 두 실행기의 구성 검사를 통과했다.
실기에서의 효과음, 게임 오디오 지연, 그래픽 초기화와 게임 부팅은 별도 시험 대상이다.
