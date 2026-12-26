# 142 · Lite PS2 성능 설정의 첫 선택

141까지 Lite에서는 F → 성능 설정에 들어가면 전원 모드 첫 줄이 선택됐다.
좌우 입력은 게임별 옵션 함수에 행 번호에서 3을 뺀 값을 넘겼다.
처음 세 줄은 음수라서 이 함수가 바로 반환했다. 이 현상은 입력 장치를
독점하지 않아도 재현된다. 실제 기기에서 패드 전체가 무응답이 되는 원인은 아직 확정하지 않았다.

142는 PS2에서 패드 A나 터치로 성능 설정을 열 때 내부 해상도를 먼저 선택한다.
전원 모드 세 줄은 위쪽에 그대로 있다. 클럭이나 냉각 설정은 바꾸지 않는다.
공용 139는 이미 해상도가 첫 줄이라 이 패치를 적용하지 않는다.

- F → 성능 설정 → 좌우로 내부 해상도 변경. 자동, 1배, 1.5배, 2배.
- 아래로 이동하면 EE 사이클 속도, EE 사이클 건너뛰기, 빨리 감기 속도를 변경할 수 있다.
- F → 화면 설정에서 전송 해상도 640×360 또는 960×540을 따로 고른다.
- 게임별 설정은 다음 실행부터 적용된다. 일시정지 확인 전에 설정을 쓰지 않는다.

## 재현 절차

독립 WSL 빌드 폴더의 ui140, lite141, 개인 시험 캐시, 공용 sm139와 기준 화면이 필요하다.
O는 이 소스 폴더의 절대 경로다. 새 작업 폴더와 새 이미지 이름만 사용한다.

```bash
bash "$O/build.sh"
unshare -m --propagation private bash "$O/test.sh" old
# 위 명령만 종료 코드 5와 FAIL performance focus ps2 row=0을 예상한다.
unshare -m --propagation private bash "$O/test.sh" fixed
bash "$O/release.sh"
unshare -m --propagation private bash "$O/dashboard.sh"
unshare -m --propagation private bash "$O/image.sh"
unshare -m --propagation private bash "$O/compare.sh"
bash "$O/edges.sh"
bash "$O/installed.sh"
bash "$O/../../duolite/front-ota/transport130/ota.sh" --installed-141
```

## 시험 범위

기존 행 0 실패를 확인한 후 수정판에서 패드와 터치 진입, 전원 모드로 위 이동과 복귀,
B로 이전 화면 복귀를 검사했다. PS2 외 다섯 시스템의 첫 선택은 바뀌지 않았다.
시험용 ARM64 UI에만 파이프 입력을 추가했다. BTN_MODE 또는 KEY_F1,
HAT·방향 버튼·왼쪽 스틱, 한글·영문 12개 조합 모두 Input::read를 거쳐
두 번의 오른쪽 입력으로 게임별 1.5배를 기록했다. 일시정지 완료를 가정한 시험이다.
실제 패드 점유, 음향, 프레임과 SD 부팅을 보증하지 않는다.

141과 142의 루트 13,796개 항목에서 네 버전 정보 파일과 banana-ui만 달랐다.
설치된 실행 파일과 시험용 코드가 빠진 빌드 결과를 바이트 단위로 비교했다.

설치본에서 한글·영문 각각 35개 화면을 비교했다. 106 기준과 같은 30개 외에 기존 네 화면의 선택 표시 이동과 PS2 성능 설정의 0 → 3 이동을 확인했다. Lite와 공용판에서 한글 경로와 같은 파일명 분리 시험도 통과했다.

## 개인 시험 이미지 SHA-256

```text
9a0f3bd6458eeae7b967291767e1b3de05c5440a92e7dd5af7cf7946f1e50865  DuoLite-Front-Entry142-PRIVATE-UNTESTED.img
49e78d80b0abe5c9fef19066657e0f1b0552fd0b21c27ac7ce8b7ac8af77bff4  DuoLite-Front-Entry142-PRIVATE-UNTESTED.img.gz
```

141 설치 클라이언트와 142 루트를 사용한 모의 OTA에서 두 차례 전송 중단 후 자동 재개,
서명 오류와 재전송 거부, 쓰기 중단 후 재시도와 전체 읽기, 커널과 DTB 보존,
A → B → A UUID 전환을 확인했다. 실제 GitHub 배포와 실기 부팅은 별도다.
