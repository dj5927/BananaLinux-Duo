# 125차 PS2 하단 메뉴의 입력 누락 복구

121차 패드 분리 처리 이후에도 장치가 연결된 상태에서 evdev 큐가 넘치면
F 해제 이벤트가 사라지고 이전 조합 상태가 남을 수 있다. 이전 판의 입력
처리기에 F 누름, SYN_DROPPED, START 누름, SYN_REPORT와 추가 입력을
전달하면 두 대상 모두 100회 중 100회 첫 START가 콜백에 도착했다.
실기에서 발생한 증상의 원인이 이 경로인지 확인하려면 실기 기록이 필요하다.

PS2 패드 스트림에서 SYN_DROPPED를 받으면 해당 읽기를 즉시 중단한다.
다음 poll 묶음 전에 기존 재검색 경로가 장치를 다시 열고 미완료 조합을 해제한다.
누락된 입력은 다시 실행하지 않는다. 페이지와 선택 위치를 유지하며 다음 정상
누름을 기다린다. 기존 read 호출과 터치 처리는 유지한다.

## 오프라인 확인

- Lite와 공용판 소스 각각 가상 입력 누락 100회, inotify 분리·연결 100회.
- Lite ARM64 시험 UI에서 F1과 MODE, 버튼·HAT·스틱, 한국어·영어 12조합.
  조합별 35장과 게임별 설정 파일을 106차와 비교했다. 420장 모두 일치했다.
- 두 실행기 각각 기본값 144조합과 프로필 288개, 재현 기록 12개와 게임별 분리 확인.
- 공용판 두 모델 홈에서 X로 PS2 기본값 진입, 변경과 재실행 후 유지 확인.
- Lite 124 대비 13,794개 항목 중 UI와 식별 정보 4개만 변경.
  공용판 123 대비 9,092개 중 UI만 변경. 공용판의 B는 123이다.

## 빌드 PC 재현 순서

기존 독립 빌드 디렉터리와 캐시가 필요하다. P는 소스 체크아웃 절대 경로다.
새 출력 폴더에서 한 번만 실행한다. replay125는 검사 전용이며 설치하지 않는다.

```bash
set -euo pipefail
export P
j="$P/tools/duo-sa/ps2/drop125"
for src in pad121/src sm121/ui/src; do
    python3 -B "$j/test.py" "$src" --baseline
done
bash "$j/build.sh"
bash "$j/replay.sh"
for step in image shared compare; do
    unshare -m --propagation private bash "$j/$step.sh"
done
(cd sm125 && bash "$P/tools/sm7750/ps2/home93.sh" A.sqfs direct)
```

두 압축 이미지의 SHA-256은 아래와 같다. 실기 검증 전 개인 시험용이다.
공용판 물리 오디오는 계속 비활성 상태다. 배포 채널 변경 없음.

```
03075296dd3698cd7ab5ae2f2d83b20f0cc5db1bdc27da410a4e4cdfb9cb0856  DuoLite-Front-Pad125-PRIVATE-UNTESTED.img.gz
2d62d56e058155a5d4c39d14f9242cc4f1e1116ff2da2af791b34204302dcdd4  Duo-DuoLitePlus-Lab125-PRIVATE-UNTESTED.img.gz
```
