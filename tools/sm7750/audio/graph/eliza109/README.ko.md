# SM7750 ELIZA 재생 경로 109

공용 Lab104 A 슬롯용 비공개 시험 코드다. 일반 부팅에는 연결하지 않았다.

## 서비스 연결 조건

- 서비스가 보유한 읽기 전용 controlC 디스크립터를 playback-plan.py의 jack_reader에 전달한다. 일반 게임이나 메뉴에는 전달하지 않는다. jack.c는 카드의 Headphone Jack 항목만 조회한다. 제어 장치가 바뀌거나 이름, 형식, 개수, 값이 예상과 다르면 출력을 선택하지 않는다.
- session에는 기존 playback-plan 모듈과 보드 ID, jack_function으로 불러온 읽기 함수, 재생 전용 UCM 관리자, 음소거 상태의 서버 시작 함수, 요청 경로를 전달한다. UCM 콜백은 같은 카드의 같은 관리자에서 처리하고 실패하면 예외를 발생시켜야 한다. 시작 함수는 guarded.open_level을 이용하고 실패 시 자체적으로 자식 프로세스를 정리해야 한다.
- HiFi 선택과 장치 활성화 전후에 잭 및 출력 장치를 확인한다. 음소거 상태에서만 세션을 넘긴다. 종료 시 음소거, 서버 종료, 장치 해제, Inactive 순으로 정리한다. 새 세션은 이전 음량을 상속하지 않는다.
- 잭 상태는 각 검사 시점에만 유효하다. 서비스에서 잭 변경 알림과 정기 상태 확인 때 level.command('get')을 호출해야 한다. 장치가 달라지면 기존 세션을 버린다. 이 코드만으로 실시간 감시나 스피커 자동 전환이 실행되지는 않는다.

## 재현 방법

이 디렉터리에서 ROOT를 읽기 전용 공용 루트, CC를 SM7750 SDK의 크로스 컴파일러로 지정한다. OUT은 별도의 빈 빌드 디렉터리다.

~~~bash
set -eu
"$CC" -O2 -Wall -Werror -fPIC -shared jack.c -o "$OUT/arm.so"
"$CC" -O2 -Wall -Werror test-jack.c -o "$OUT/arm-test"
qemu-aarch64 -L "$ROOT" "$OUT/arm-test"
for test in test-route.py ../../test-playback-plan.py; do
    JACK_LIBRARY="$OUT/arm.so" PYTHONHOME="$ROOT/usr" qemu-aarch64 -L "$ROOT" "$ROOT/usr/bin/python3.14" -B "$test"
done
bash test-virtual.sh "$ROOT"
~~~

호스트 및 ARM64에서 잭 조회 모의 시험과 재생 경로 7건, 장치 식별 17건이 통과했다. 가상 UCM 시험은 원본 해시를 확인한 뒤 임시 복사본의 믹서 쓰기 11개를 제거한다. 실물 카드가 없다는 진단은 가상 환경에서 발생했다. 두 출력의 활성화 및 해제 목록을 별도로 확인했다. 실제 잭 이름과 신호, 믹서 적용, 출력 음량과 전환 지연은 실기 검증이 남아 있다.
