# 133차 Lite 성능 모드 적용 확인

131차 Lite 실행기는 게임을 시작할 때 SA별로 저장된 모드를 읽는다.
설정이 없으면 고성능을 요청한다. 기존 banana-perf는 CPU 정책 디렉터리가
없거나 GPU에 performance가 없거나 쓰기를 실패해도 0으로 종료했다.
이때 UI가 성공으로 판단하고 선택을 저장할 수 있었다. 실제 프레임 저하 원인인지는
별도의 실기 기록이 필요하다.

133차는 모든 CPU 정책과 *.gpu 장치의 governor 변경 뒤 값을 다시 읽는다.
지원하지 않는 CPU 정책에서 기존 schedutil 대체 동작은 유지하되 오류를 반환한다.
지원하지 않는 GPU 정책과 장치 미발견, 읽기나 쓰기 실패도 오류로 반환한다.
이미 적용한 다른 도메인은 되돌리지 않는다. 모든 장치에서 요청을 시도한다.
최소 클럭은 커널 반올림 가능성이 있어 실제 값을 기록한다.
최대 클럭, 온도 보호, 전압, 코어 활성 상태는 쓰지 않는다.
RGDS용 분기는 원본과 동일하다.

## 실기 한 번에 기록하기

Lite의 /data/banana/logs/banana-ui.log에서 banana-perf 행을 확인한다.
이 값은 프로필 전환 순간의 값이다. 게임 중 표본은 별도 도구 sample.py로
수집한다. 이 도구는 이미지에 상주하지 않는다. 기기의 Python 3에서 실행하며,
인증된 연결을 통해 표준 출력을 빌드 PC에 보관한다. 파일명과 게임 이름은 읽지 않는다.

```bash
python3 -B sample.py --seconds 180 > clocks.jsonl
python3 -B summary.py < clocks.jsonl
```

초당 두 번, 최장 900초다. 화면 전환, 게임 구동, 종료를 한 번에 기록한다.
게임별 시작과 종료 시각은 별도 기존 로그와 대조한다. governor, 클럭 상한,
온라인 코어, CPU 최저 클럭 등이 바뀌거나 표본이 1초 넘게 비면 새 구간으로 나눈다.
policy_khz는 scaling_cur_freq이고 measured_khz는 cpuinfo_cur_freq다.
GPU의 current_hz, limit_hz, table_max_hz는 각각 현재 값, 제한 값, 주파수 표 최댓값이다.
한도와 표 최댓값을 비교할 수 없으면 null이다. 상한이 낮다는 것만으로
발열이 원인이라고 단정할 수 없다. 고성능 모드도 고정 클럭을 보장하지 않는다.

## 빌드와 검사

독립 WSL 빌드 폴더와 131차 개인용 입력을 사용한다.
P는 소스 체크아웃이며 이미지는 새 출력 경로에 한 번만 생성한다.

```bash
set -eu
T="$P/tools/duo-audio/clock133"
for step in check image compare; do
    unshare -m --propagation private bash "$T/$step.sh"
done
bash "$P/tools/duolite/front-ota/transport130/ota.sh" --installed-131
```

공용 131차는 /sys가 읽기 전용이고 banana-perf가 없다.
공용판의 메뉴가 실제 클럭 변경을 지원한다는 의미는 아니다.

## 확인 결과

- 131차 개인용 Lite 이미지에서 꺼낸 원본은 CPU·GPU 경로가 전혀 없는 경우,
  지원하지 않는 고성능 모드, GPU 쓰기 실패에도 성공을 반환했다.
  임시 sysfs 모형을 사용했고 실제 장치에 쓰지 않았다.
- 수정한 파일을 호스트와 133차 ARM64 BusyBox에서 검사했다.
  여섯 모드, 서로 다른 두 CPU 정책 상한, 지원 누락, 쓰기와 재조회 실패를 확인했다.
  센서 미제공, 코어 변경, 주파수 표 순서와 표본 누락에 대한 검사도 통과했다.
- Lite 131차 대비 13,794개 항목 중 banana-perf와 버전·식별 파일 4개만 달랐다.
  131차 설치 클라이언트와 임시 키로 133차 전송 중단 두 번, 자동 재개,
  서명·재설치 오류 거부, 쓰기 중단과 복구 후 682,438,656바이트 대조 및
  모의 A → B → A 부팅 항목 변경을 확인했다.
- python3 -B "$T/board.py" /mnt/g/Duo-Front-raw-cache18/DuoLite-Front-Clock133-PRIVATE-UNTESTED.img
  로 부팅 파티션에서 원래 DTB를 읽는다. 활성 Adreno 610이 참조하는 표에는
  320·465·600·745·820·900·950 MHz가 있다. CPU는 SM6125 하드웨어
  주파수 제어기에 4개씩 두 그룹으로 연결돼 있다. DTB로 실기 코어의 온라인
  여부, 부하 중 클럭이나 실제 프레임을 판정하지 않는다.

### 실기 미확인 이미지 SHA-256

```
c95412f3005207d51d5c11fca96395788bb94bc6a3f5762814d5102c56a6377d  DuoLite-Front-Clock133-PRIVATE-UNTESTED.img
8e5834e2e40732baac46281e91e527d0d516fa814bd251c9eb94d62e6f6d00e2  DuoLite-Front-Clock133-PRIVATE-UNTESTED.img.gz
```
