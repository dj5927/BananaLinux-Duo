# Lab87 공용판 게임 목록의 확장자 확인

신뢰하는 Lite Psp85와 공용 Lab82의 압축 루트를 읽기 전용으로 사용한다.
SM은 공용판의 폐기 가능한 overlay이며 LITE는 라이트 루트다. HERE는 이 폴더,
CC는 Lite용 ARM64 C 컴파일러다. 격리된 빌드 환경의 빈 폴더에서 실행한다.

    unshare --net bash "$HERE/probe.sh" "$SM" "$LITE"
    python3 -B "$HERE/formats.py" stage "$SM" "$LITE" sm.tsv lite.tsv
    bash "$HERE/library.sh" "$SM" "$PWD/first"

새로 압축한 공용판을 읽기 전용으로 마운트한 뒤 별도 빈 폴더에서 다시 검사한다.

    unshare --net bash "$HERE/probe.sh" "$PACKED" "$LITE"
    python3 -B "$HERE/formats.py" check "$PACKED" "$LITE" sm.tsv lite.tsv
    bash "$HERE/library.sh" "$PACKED" "$PWD/second"

probe는 각 코어를 QEMU에서 따로 로드하고 libretro API 버전과 함수 심볼, 지원
확장자 목록을 읽는다. 게임이나 BIOS를 실행하지 않는다. 두 루트에서 코어 21개의
확장자 집합이 모두 같아야 한다. Kairo98은 보고된 13개 형식, Beetle PCE Fast는
카트리지용 pce를 제외한 6개 형식이 라이트 설정과 같을 때만 공용판 기본값에 반영한다.

두 기종에서 한국어와 영어로 게임 목록을 열어 한글 이름의 HDI와 ISO, D88과 CHD가
표시되고 잘못된 형식이 제외되는지 검사한다. 사용자 파일과 개별 설정은 변경하지 않는다.
실기 저장장치 접근, BIOS 인식과 게임 속도는 별도 확인 대상이다.
