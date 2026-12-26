# Lab120 공용 SD 비공개 시험

retroid-duo와 retroid-duo-lite-plus 전용이다. duolite는 대상에서 제외했다.
Lab118의 복구 루트 Lab38에는 ELIZA HiFi.conf가 없다. 새 이미지의 A는 Lab118을 유지하고 B는 Lab116으로 교체했다.
복구 시 EasyRPG는 사용할 수 없다. 두 슬롯에 모두 공용판 PS2 패드 필터와 해상도 메뉴가 있다.
이전 이미지는 유지한다. 실제 SD, 내부 저장소, 공개 업데이트 채널은 변경하지 않는다.

## 오디오 상태

두 모델의 두 슬롯에서 각각 소스로 만든 토폴로지 1개, ARMADA 원본 18개, 모듈 파일 29개를 확인했다.
원본 대조는 파일 동일성 검사다. 부팅 설정은 GPU만 활성화하고 세션의 ALSA 기본 출력은 null이다.
물리 출력 및 무선망은 미검증이다. 원본 기록은 펌웨어 사용 승인과 재배포를 확인하지 않는다.
Lab119의 이어폰 판정 코드는 아직 연결하지 않았다. 이 이미지를 공개하거나 OTA로 게시하지 않는다.

## 재현

별도 Linux 빌드 환경에서 기존 개인용 Lab118, Lab116 및 빌드 도구와 원본 자료가 필요하다.
P는 저장소 루트, D는 기존 빌드 루트, CANONICAL과 ARMADA는 각각 동일성 기록과 firmware 디렉터리를 포함한 개인용 입력 경로다.
prepare.sh는 새 작업 폴더와 출력 위치가 비어 있을 때만 사용한다. 기존 Lab120 검사에는 준비와 빌드 단계를 생략한다.

~~~bash
set -eu
export D P
T="$P/tools/sm7750/audio/pair120"
cd "$D"
bash "$T/prepare.sh"
cd sm120
python3 -B "$T/test-pair.py"
unshare -m --propagation private bash "$T/check.sh" "$CANONICAL" "$ARMADA"
bash build120.sh
unshare -m --propagation private bash qa98.sh
bash checkB.sh
O=/mnt/g/Duo-Front-SM7750-Lab120-PRIVATE-1226
(cd "$O" && sha256sum -c SHA256SUMS.txt)
python3 -B "$T/read-image.py" "$O"/*.img.gz
~~~

## 검사 결과

- 압축 이미지 내부의 A와 B 루트 해시, 각 슬롯의 빈 영역, MBR, exFAT 주·백업, gzip CRC와 전체 해시를 확인했다.
- 잘못된 슬롯 구성 33건과 입력 불일치 4건을 거부했다.
- 호스트와 ARM64에서 모의 부팅 전환 및 복구 24건을 확인했다. 실제 GitHub 다운로드와 실기 복구는 포함하지 않는다.
- 각 슬롯에서 PS2 메뉴 캡처 18건과 가상 ELIZA 설정 검사를 통과했다. 실기 패드와 프레임 속도는 확인하지 않았다.
- A와 B의 가상 PCM 인계 및 연결 중단 시험을 통과했다. PipeWire 그래프 xrun 보고는 0건이다. 강제 연결 중단 시 예상된 ALSA 오류가 기록된다.

## 로컬 이미지 SHA-256

~~~text
a269a01960c0d0f5ae5d741d0e2b0fae39ab7546ab6668974c9efea77d819c6e  Duo-DuoLitePlus-Lab120-PRIVATE-UNTESTED.img.gz
1c4285867092d4c6c7ed452fa9894df300ac66fe784315bdfdbcffd5b034576d  Duo-DuoLitePlus-Lab120-PRIVATE-UNTESTED.img
~~~
