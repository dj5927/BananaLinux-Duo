# Lite 150 · 하단 표시 확인 대기 실험

149에서 상단 플립 후 하단 표시 확인이 오기 전에 다음 코어 프레임을 준비하면
fbneo_split_draw가 -1을 반환하고 main.c가 한 주기를 통째로 쉬었다.
Lite 세로 확장 경로에서만 마지막 상단 이벤트를 처리한 시점부터 12ms까지
250µs 간격으로 확인한다. 최대 48회이고 실제 스케줄링에 따라 더 늦게 깨어날 수 있다.
실패 후 대기에서는 이미 기다린 시간을 뺀다. 50ms 오류 처리와 동일 세대 확인은 유지한다.

기존 front-family-independent-1225 작업 디렉터리에서 이 폴더의 test.sh를 bash로 실행한다.
실제 kms.c 함수와 가상 플립 이벤트를 사용한다. 상단 요청 2ms, 하단 확인 8ms 조건에서
149 cadence.c는 30/60을 수락했고 150은 호스트 및 ARM64 QEMU에서 60회 연속 성공했다.
호스트에서 시간 초과와 대기 도중 메뉴 진입도 확인했다. 실제 전력, 오디오, 게임 FPS는 측정 전이다.
하단이 한 주기 이상 늦는 경우와 상단 렌더링 시간 부족은 해결되지 않았다.

build.sh는 rows149의 픽셀 패치와 이번 변경을 적용해 별도 캐시에 ARM64 프런트엔드를 만든다.
기존 캐시를 덮어쓰지 않는다. 149 이미지에는 포함되지 않는다.

SHA-256 · bananafront
~~~
ad66f997665a0879c34a639383f2db8cb4edb4541644f75f5f6d6cf238ddbf85
~~~

## 비공개 SD 이미지와 PS2 회귀 시험

기존 149 빌드 디렉터리와 전용 캐시가 필요하다. X는 이 문서의 디렉터리다.
이미 생성한 경로를 재사용하지 않는다. SD 장치를 열거나 실제 슬롯을 전환하지 않는다.

~~~bash
export TMPDIR=/dev/shm
bash "$X/test.sh"
bash "$X/build.sh"
unshare -m --propagation private bash "$X/image.sh"
bash "$X/regression.sh"
bash "$X/pad.sh"
bash "$X/../front-ota/transport130/ota.sh" --installed-149
bash "$X/../front-ota/transport130/ota.sh" --installed-145-to-150
~~~

PS2 입력 시험은 150의 UI 소스에 시험 전용 입력 파이프를 추가하고 ARM64로 빌드해
150 루트의 라이브러리와 리소스로 실행한다. 배포 바이너리에 시험 입력 코드를 넣지 않는다.
한국어·영어, MODE·F1, 방향축·버튼·스틱을 조합한 12회 모두 성능 설정 진입과
3~6행 이동, 좌우 변경, 터치 재진입, 메뉴 닫기를 확인했다. 각 회차에서 설정 파일의
내부 해상도 1.5배와 좌우 왕복 후 EE 속도·건너뛰기·빨리 감기 자동값을 확인했다.
실제 게임과 UI가 패드를 동시에 여는 상황 및 실제 게임 속도는 별도 실기 확인 대상이다.

## SD 이미지 SHA-256

~~~
bc35566300f6a5bf496c63cee43ac623888246263eefdce56b04c8610cf020dc  DuoLite-Front-Cadence150-PRIVATE-UNTESTED.img
742a408122b3ada29219c25ebaeeb1e74cca1df2942a994bdf04c5f5257f04d5  DuoLite-Front-Cadence150-PRIVATE-UNTESTED.img.gz
~~~

149에서 150, 145에서 150으로 각각 오프라인 모의 시험을 통과했다.
다운로드 두 차례 중단 후 재개, 서명 오류와 재전송 거부, 쓰기 중단 후 재시도,
다시 읽기와 A→B→A 전환을 포함한다. 실제 GitHub 채널이나 기기의 슬롯은 변경하지 않았다.
149와 150의 13,796개 항목 중 버전 정보 4개와 bananafront, 검증 목록만 변경됐다.
