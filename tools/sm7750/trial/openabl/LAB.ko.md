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

## 확인 도중 중단 상태 구분

Lab82의 두 기종과 A→B, B→A에서 첫째 또는 둘째 시도에 메뉴가 준비되는 경우를 검사한다.
시험 FAT16을 세 지점에서 정상적으로 분리하고 다시 연결해 기록을 읽는다.

- await-rename에서는 횟수가 감소한 부팅 항목과 정확한 시도 기록이 모두 있어야 한다.
- await-guard에서는 고정 이름으로 변경한 항목과 시도 기록이 남아 있어야 한다.
  이 상태만으로 이미 부팅 성공이 확정됐다고 처리하지 않는다.
- record-cleared에서는 고정 이름을 확인하고 기록이 지워졌음을 확인한다.

세 지점에서 기본 항목, 후보 및 이전 항목의 내용 해시를 대조한다. 기록 조기 삭제,
잘린 기록, 두 이름 동시 존재, 이전 항목 변경, 잘못된 기본값과 덧붙인 기록도
거부해야 한다. 예상 기록은 시험 코드가 생성한다. 전원 차단이나 부분 섹터 쓰기를
재현하지 않으며 실기에서 불완전한 기록을 자동으로 지우지 않는다.
