# 공용 139차 PPSSPP·PS2 내장 패드 배열

게임을 시작할 때마다 두 실행기가 settings.conf의 마지막 face_layout 값을 읽는다.
닌텐도는 SDL A/B/X/Y 순서로 b1/b0/b2/b3, Xbox는 b0/b1/b3/b2를 사용한다.
개별 설정이면 실행 환경을 그대로 유지한다. 기존 설정 파일에 쓰지 않는다.
PS2에서는 프레임 표시 프로세스에 이 변경을 전달하지 않는다.

## 모델 판정

- 실행기에 이미 있는 보드 확인 절차를 사용한다. sysfs의 이름, 물리 경로,
  USB ID, 버튼과 축 비트를 공용판 BananaFront·RetroArch 패치와 대조한다.
- 이름은 Retroid Pocket Duo Gamepad, 물리 경로는 rsinput-gamepad/input0,
  버스 3, 제조사 2022, 제품 3001, 버전 0이다. ID는 16진수다.
- 듀오는 트리거 축 2·5, 오른쪽 스틱 축 3·4다. 플러스는 트리거 버튼 6·7,
  오른쪽 스틱 축 2·3이다. 방향키는 버튼과 첫 번째 HAT 형식을 지원한다.
- 확인된 장치가 하나일 때만 SDL 사용자 매핑에 해당 GUID를 등록한다.
  다른 GUID의 기존 줄은 유지한다. evdev를 직접 열거나 입력을 독점하지 않는다.
  장치 정보가 없거나 조건이 맞지 않으면 원래 배열을 사용한다.

## 재현

독립 WSL 빌드 폴더와 기존 비공개 공용 131·137차 결과가 필요하다.
P는 작업 브랜치의 소스 루트다. 이미지 생성은 새 출력 경로에서만 실행한다.

```bash
set -e
export P
U="$P/tools/sm7750/layout139"
python3 -B "$U/test_policy.py"
unshare -m --propagation private bash "$U/check.sh" stage
unshare -m --propagation private bash "$U/image.sh"
unshare -m --propagation private bash "$U/check.sh" installed
unshare -m --propagation private bash "$U/compare.sh"
bash "$U/installed.sh"
```

## 검증 범위

실행기에서 새 호출문을 추출해 모의 sysfs와 설정 파일로 시험했다.
기종 2종, 엔진 2개, 강제 배열 2개를 조합했다. 각 엔진의 ARM64 SDL3에서
장치명 CRC와 사용자 매핑을 확인하고 반대 매핑을 뒤늦게 등록해 우선순위를 검사했다.
개별 설정, 다른 기종의 트리거, 잘못된 물리 경로, 가이드 버튼 누락도 확인했다.
실제 장치 열기·물리 입력·게임 실행·SD 부팅은 미검증이다.
동일 GUID를 가진 장치를 실행 도중 추가하는 경우까지 구별하지는 못한다.

137차 공용 A 대비 9,094개 항목 중 두 실행기와 두 배열 모듈만 변경됐다.
복구 B는 131차와 동일하다. 설치 전후 8개 조합의 시험 결과가 일치했다.
두 모델에서 한국어·영어 PS2 홈 옵션 저장 및 재실행 4건, 가상 오디오 경로와
한글 경로 검사가 통과했다. 압축 해제한 5,895,111,168바이트의 해시와
MBR, exFAT 주·보조 영역, gzip CRC를 검사했다. 공개 배포와 실기 OTA는 수행하지 않았다.

## 비공개 시험 이미지 SHA-256

```
b1a805133030a29dcb245562788834e9a06fdf3b8e8fbd7d022b700ea6df5e9d  Duo-DuoLitePlus-Lab139-PRIVATE-UNTESTED.img
0b8af777a8f32c28c6c527b454540569bfb915e497e3f6534c280e41a5d38861  Duo-DuoLitePlus-Lab139-PRIVATE-UNTESTED.img.gz
```
