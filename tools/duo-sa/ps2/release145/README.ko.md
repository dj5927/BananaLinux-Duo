# PS2 메뉴 복귀와 공용판 슬롯 검사 · Lite 145 / 공용 146

## 메뉴를 닫은 버튼이 게임으로 넘어가는 조건

일시정지가 확인된 하단 메뉴를 버튼으로 닫는 경우 UI는 같은 버튼의 해제를 기다린다.
이전 코드는 누른 뒤 350ms와 해제 뒤 20ms 중 빠른 시각에 게임을 재개했다.
예를 들어 349ms에 버튼을 놓으면 1ms 뒤 재개가 허용됐다.

새 코드는 해당 버튼의 해제를 확인하면 그 시각부터 20ms 동안 재개를 보류한다.
다른 키나 중복 해제는 마감 시각을 바꾸지 않는다. 해제가 없으면 기존대로
350ms 이후 첫 확인 시점에 재개한다. 이미 재개한 뒤에 도착한 이벤트로 다시 멈추지 않는다.
이 변경으로 게임 실행이나 홈 복귀에 대기 시간을 추가하지 않는다.

4개 버튼 코드, 해제 누락 또는 0~401ms의 해제, 1·4·12·16ms 확인 주기를 조합했다.
Lite와 공용판 각각 6,448개 순서에서 기존 코드의 조기 재개 320건이 수정 후 0건이 됐다.
호스트와 QEMU ARM64 결과가 일치했다. 실제 기기에서 350ms 넘게 누른 버튼이
게임으로 전달되는지와 엔진의 실제 입력 확인 주기는 실기 시험 대상으로 남는다.

## 공용판 복구 실험

144와 146은 부팅할 때 슬롯별 길이와 해시를 고정한다. A는 두 버전 모두
437,522,432바이트이며 해시는 다르다. B는 기존 131 복구 슬롯을 유지한다.
recovery.sh는 두 버전의 실제 슬롯 파일과 각 빌드의 lab-pins.h를 사용한다.
check_view_bytes로 실제 바이트를 확인한 뒤 mount_choices에서 마운트 동작만
모의 처리한다. A와 B를 각각 우선으로 선택하고, 한쪽만 일치하면 일치하는 쪽,
둘 다 불일치하면 중단, 복구 후 다시 원래 쪽을 선택하는지 검사한다.

stage.py는 임시 디렉터리 안에서만 144 A를 유지하며 146 루트를 후보 B에 쓴다.
64MiB 쓰기 후 중단, 이어쓰기와 전체 해시 확인, 모의 부팅 우선순위 교체,
중간 1바이트 변경 거부와 A 보존을 확인한다. 이 실험용 조합은 정식 이미지나
실제 부트로더에 설치하지 않는다. 기존 부팅 코드가 새 B를 자동으로 신뢰하지 않으므로
공용판의 실제 온라인 OTA에서는 슬롯 파일과 그에 맞는 부팅 검증 정보가 함께 필요하다.

## 재현

이전 독립 빌드 폴더와 개인용 원본 캐시가 필요하다. K는 이 폴더의 절대 경로다.
기존 이미지와 같은 이름의 파일이 있으면 이미지 생성 단계를 건너뛴다.

```bash
bash "$K/test.sh"
work=$(mktemp -d /dev/shm/release145.XXXXXXXX)
bash "$K/build.sh" "$work"
unshare -m --propagation private bash "$K/lite.sh"
unshare -m --propagation private bash "$K/shared.sh"
bash "$K/lite-check.sh"
bash "$K/evdev.sh" "$work"
unshare -m --propagation private bash "$K/shared-compare.sh"
TMPDIR=/dev/shm bash "$K/shared-check.sh"
python3 -B "$K/installed.py"
bash "$K/recovery.sh"
python3 -B "$K/stage.py"
bash "$K/../../../duolite/front-ota/transport130/ota.sh" --installed-143
```

145 설치 루트 13,796개 항목 중 143 대비 UI와 버전 정보 네 파일만 변경했다.
146 설치 루트 9,094개 항목 중 144 대비 UI만 변경했다.
Lite 메뉴 진입은 BTN_MODE와 KEY_F1, HAT·버튼·왼쪽 스틱, 한글·영문을 조합한
12개 가상 입력 시험 모두 게임별 해상도 1.5배를 기록했다. 두 공용 모델은 한글과
영어로 PS2 홈 메뉴 이동, 설정 저장과 재시작을 확인했다. 실기 SD 부팅이나
공용판 GitHub OTA 성공을 뜻하지 않는다.

## 개인 시험 이미지 SHA-256

```text
f692de82455f89fdadc80b1f261f2acae9835209a48cab1fdace3e58c5fc8a8c  DuoLite-Front-Release145-PRIVATE-UNTESTED.img
40bd1191a577a35a144817dc89c87653d512af52aff6fc977d2330020a7a999b  DuoLite-Front-Release145-PRIVATE-UNTESTED.img.gz
c2e2acd530b413c070aafd040b0c2a724b04d61bc0ab2364a09a95da7e45bafd  Duo-DuoLitePlus-Lab146-PRIVATE-UNTESTED.img
5ee8a4549146d878a9099f82b37e7f95d4fade5e1491d6578f456fbd6803890a  Duo-DuoLitePlus-Lab146-PRIVATE-UNTESTED.img.gz
```

Lite 143의 설치 클라이언트와 145 실제 루트를 사용한 로컬 모의 OTA는 두 차례 다운로드 중단 후
자동 재개, 서명 오류와 재전송 거부, 쓰기 재시도 및 읽기 비교와 A → B → A 복귀를 통과했다.
실제 사용 중인 기기나 공개 업데이트 채널에는 적용하지 않았다.
