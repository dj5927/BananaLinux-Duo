# 공용판 Lab168 · PPSSPP 하단 메뉴

retroid-duo, retroid-duo-lite-plus 전용 비공개 시험 이미지다. Lite 단독판은 psp167을 사용한다.
A는 Lab168, 복구 B는 131이다. Lab155의 두 SDL 입력 루프가 P만 수신하고 실행기와
하단 UI도 종료와 메뉴만 허용했다. 게임 중 저장·불러오기 1~5와 빨리감기를 추가했다.
엔진은 psp167의 dispatch.inc를 공유하고 기존 화면 임대, 패드 라우팅과 별도 메모리스틱을 유지한다.
패킷은 UI 스레드에서 게임 상태를 재확인한 뒤 PPSSPP의 기본 키 처리기로 보낸다.
메뉴와 부팅 중에는 명령을 제한한다. 상태 표시는 저장 성공 통지가 아니다.

## 재현

기존 97 엔진 캐시, 131·137·155 빌드 트리, SM 및 Lite 툴체인과 abl157/src.tar.gz가 있는
독립 WSL 빌드 루트에서 실행한다. P는 독립 소스 루트다. 캐시 psp168 디렉터리를 먼저 만든다.
image.sh는 출력이 존재하면 중단한다. 물리 디스크와 기기에는 쓰지 않는다.

~~~bash
export P TMPDIR=/dev/shm
h=$P/tools/sm7750/psp/shared168
mkdir -p /mnt/g/Duo-Front-raw-cache18/psp168
bash "$h/build.sh"
bash "$h/ui.sh"
unshare -m --propagation private bash "$h/image.sh"
python3 -B "$h/wire.py"
for check in installed compare;do
    unshare -m --propagation private bash "$h/$check.sh"
done
for check in readback recovery pair trial regression;do
    bash "$h/$check.sh"
done
~~~

## 검증 범위

원본 UI와 엔진 재빌드가 Lab155와 일치했다. 루트 9,094개 중 files.sha256의 5개만 변경됐다.
ARM64 동적 로딩, 구성 파일 해시, 모의 소켓 50건과 상태 보고, 두 보드와 두 언어의
메뉴 버튼·F1 및 방향키·버튼·스틱 24개 조합을 검사했다.
PS2의 해상도 1.5, EE 속도 -1, 건너뛰기 1, 터보 2가 설정 파일에 저장됐다.
실제 게임의 저장 복원, 패드 독점, 음향 지연, 프레임 속도는 실기에서 확인해야 한다.

5,895,111,168바이트 이미지의 두 루트와 패딩, ESP, exFAT, 압축 CRC 및 원본 해시를 확인했다.
pair.sh의 155 A와 168 B는 모의 업데이트용 임시 조합이다. 실제 배포용 부팅 파일은
루트 해시를 고정하므로 168 루트만 구형 이미지에 덮어쓰면 부팅 검증에 실패한다.
실기 온라인 OTA와 전원 차단 복구는 검증되지 않았다. 공개 릴리스 대상에서 제외한다.

regression.sh에서 Lab168 UI의 재빌드 일치를 확인하고, 준비 중 취소와 지연 응답을
24개 조합으로 검증했다. 두 설치 실행기의 모의 VM 응답은 각각 30건 통과했다.
trial.sh는 임시 FAT 사본으로 OpenABL 선택과 B 확정, 명시적 A 복귀를 재현했다.
호스트와 ARM64의 모의 BLI 및 슬롯 정책 검사는 각각 2,608건 통과했다.
