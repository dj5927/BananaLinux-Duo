# Lite 148 · GBADS 하단 화면 실행 오류

## 원인과 수정

하단 화면을 준비하는 gbads_owner_create는 0을 제외한 uint32_t 번호를 만들고
gbads_owner_child_environment는 %u로 전달한다. 소비자인 gbads_parse_uint는
최대 4294967295를 받는다. 중간의 run-gbads-lite는 파일 디스크립터와
세션 번호에 동일한 2147483647 제한을 걸었다. 부모가 정상적으로 번호를 만들어도
상위 절반에 들어가면 Missing exact parent owner session으로 실행이 거부됐다.

이번 수정은 세션 번호만 1~4294967295로 받는다. 두 파일 디스크립터는 부호 있는
정수 범위를 유지한다. 0, 부호, 공백, 앞에 붙은 0, 비 ASCII 숫자와 누락값은 거부한다.
장치 유형과 상속 검사, 하단 화면 메모리 봉인, 패널 방향, ROM과 저장 경로 검사를 유지한다.
부모가 실제로 세션을 전달하지 않은 경우에는 여전히 실행을 거부한다.

## 시험

- 설치된 Python 실행기의 숫자 검사 부분을 분리해 147과 148을 비교했다.
- 1, 2147483647, 2147483648, 4294967295를 각각 적용한 ARM64 QEMU 시험에서
  SDL2 하단 화면 전송과 터치, 일시정지, 잘못된 응답 거부를 확인했다.
- 부모와 자식 프로세스의 실제 하단 화면 전달 함수를 32회 실행했다.
  첫 시험에서는 20회가 기존 실행기 상한을 초과했다. 무작위 표본이며 실기 실패율은 아니다.
- 147과 148 루트의 13,796개 항목을 대조했다. 실행기와 버전 정보 네 파일만 변경됐다.
  147의 시간 복구와 145의 PS2 수정은 유지했다.
- 실제 DRM 패널, ROM 실행과 저장, 물리 버튼은 기기 확인이 필요하다.

## 재현

G는 이 폴더의 절대 경로다. 기존 147 캐시와 985 계열 ARM64 SDL2 빌드가 필요하다.
전체 이미지 생성은 새 출력 폴더에서만 실행한다.

```bash
bash "$G/test.sh"
unshare -m --propagation private bash "$G/image.sh"
unshare -m --propagation private bash "$G/compare.sh"
python3 -B "$G/routes.py"
bash "$G/../front-ota/transport130/ota.sh" --installed-147
bash "$G/../front-ota/transport130/ota.sh" --installed-145-to-148
```

## 개인 시험 이미지 SHA-256

```text
e4e7cc8cfbfb0e4ccbfcd85bf001d3b96d6276eec23bf017751c0947234051ba  DuoLite-Front-Gba148-PRIVATE-UNTESTED.img
6cb44889306a4f099080ef1ab83eaeb7a6815901c4508500473f7b112f794134  DuoLite-Front-Gba148-PRIVATE-UNTESTED.img.gz
```

147 → 148과 145 → 148을 각각 기존 이미지에 설치된 클라이언트로 모의 시험했다.
두 경로에서 자동 재개, 서명 오류와 재전송 거부, 쓰기 중단 후 재시도와 전체 읽기,
기존 커널과 DTB 보존 및 A → B → A 전환이 통과했다. 버전 건너뛰기 선택은
로컬 시험 도구에만 추가했다. 실기 부팅과 공개 GitHub 채널은 이 검증에 포함되지 않는다.
