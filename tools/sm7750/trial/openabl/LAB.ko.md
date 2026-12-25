# 공용판 A/B 부팅 항목 검사

기존 README의 picker, guard, guard.arm을 빌드한 뒤 아래 명령을 실행한다.
ESP는 신뢰하는 Lab65 빌드의 일반 FAT 파일이고 BUILD는 lab-receipt.json,
A.sqfs, B.sqfs와 boot/init23-65.arm, boot/init23-66.arm이 있는 폴더다.

    python3 -B "$SRC/openabl/test-pins.py"
    python3 -B "$SRC/openabl/test-counted.py" --lab "$ESP" "$BUILD" ./picker ./guard
    python3 -B "$SRC/openabl/test-counted.py" --lab "$ESP" "$BUILD" ./picker qemu-aarch64 -cpu cortex-a53 ./guard.arm

원본 ESP는 mtype으로 읽는다. 실제 두 항목의 커널 경로, initrd 경로와 부팅 인자를
확인하고 압축 해제한 각 initrd에서 해당 빌드의 init 바이너리를 대조한다.
두 바이너리 모두 A와 B 각각의 슬롯 문자, 길이 및 SHA-256 구조체를 포함해야 한다.
이는 빌드 내부 일관성 검사다. 서명 검증이나 실제 init 실행을 대체하지 않는다.

별도의 빈 FAT16에 실제 부팅 항목 본문과 후보 루트의 해시를 사용한다.
파일명, 버전, 기본 선택 설정, EFI 변수 및 부팅 성공 신호는 시험용으로 생성한다.
두 모델에서 양방향 전환, 첫 시도 성공, 재시도 성공, 두 번 실패 후 이전 슬롯 선택을
검사한다. 이 시험은 실제 ESP에 쓰지 않으며 온라인 OTA를 활성화하지 않는다.
