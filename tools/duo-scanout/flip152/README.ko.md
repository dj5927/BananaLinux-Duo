# Lite 152 · 드림캐스트와 새턴 표시 간격 측정

150 이미지에 151의 시험용 출력 경로와 두 SDL의 DRM 완료 이벤트 계측을 추가한다.
기존의 동기식 대기가 기본이다. 151은 이미지로 배포하지 않은 시험 코드다.
기존 portrait135-test가 없고 /data/banana/overlap151-test 일반 파일이 있으면
첫 화면을 확인한 뒤 다음 프레임 준비와 표시 대기를 겹친다. 이때 새턴의 동기식
duo-frame 집계는 사용하지 않는다. 실기에서 효과를 확인하기 전에는 기본 경로를 유지한다.

## 실기 일괄 시험

같은 게임과 저장 위치, 해상도, 성능 설정을 유지한다. 기본 경로와 시험 경로를
각각 60초 이상 실행한다. 첫 소리, 스크롤 구간, 효과가 많은 구간, F 메뉴 진입과
복귀, 게임 종료를 함께 확인한다. 각 실행이 끝나면 다음 게임을 열기 전에 로그를 보존한다.

- 드림캐스트는 BananaFront 데이터 폴더의 logs/game.log를 사용한다.
- 새턴은 /data/banana/owner-sa-test/pirry/logs/pirry-test.log를 사용한다.
- PC에서 python3 report.py baseline.log overlap.log 명령으로 실행 순서대로 비교한다.

완료 이벤트의 크기, 유형, 제출 번호와 화면 번호가 일치할 때만 시간과 개수를 기록한다.
제출 실패는 제출 수에 포함하지 않고, 미확인 화면은 완료 수에 포함하지 않는다.
120개 간격마다 DRM 시간으로 계산한 표시 빈도와 최장 간격을 기록한다.
시간 역행, 시각 0, 500ms 초과 간격은 집계를 새로 시작한다. 마지막 미완성 구간은 포함하지 않는다.
새턴의 일시정지 표시가 있는 로그에서는 메뉴와 복귀 직후 한 구간을 제외한다.
이 값은 패널에 제출한 프레임의 표시 빈도다. 같은 게임 화면이 반복되거나
코어 자체가 30fps인지는 별도 확인이 필요하다. 전력, 입력 지연, 소리 동기도 따로 확인한다.

## 로컬 재현

전용 WSL 빌드 디렉터리와 원본 portrait135 소스, 150 이미지, 비어 있는 출력 경로가 필요하다.
E는 이 디렉터리, C는 /mnt/g/Duo-Front-raw-cache18이다.

~~~bash
export TMPDIR=/dev/shm
bash "$E/build.sh"
python3 -B "$E/overlay.py" "$C/flip152/stage"
unshare -m --propagation private bash "$E/image.sh"
bash "$E/regression.sh" >reg152.log 2>&1
python3 -B "$E/test-report.py" reg152.log
bash "$E/../../duolite/front-ota/transport130/ota.sh" --installed-150
~~~

두 라이브러리에서 600회씩 수행한 검사는 ARM64 QEMU와 모의 DRM 이벤트를 사용했다.
시험용 30Hz와 60Hz는 입력값이다. 실기 속도, SD 부팅과 실제 GitHub OTA는 미검증이다.

## 152 이미지 SHA-256

~~~
e218f5d601fd8622389264ad049b73c2556314b5ee4b553752e0bbadc8ce858b  DuoLite-Front-Flip152-PRIVATE-UNTESTED.img
3ac253506bf0ebc02011b2ab30a48cd7983338a7c05368610ac2df89fa5a48e7  DuoLite-Front-Flip152-PRIVATE-UNTESTED.img.gz
~~~

150과 비교한 13,796개 항목에서 버전 정보 4개와 files.sha256의 5개 항목만 변경됐다.
한글과 영어 대시보드 각 35장 검사와 150→152 로컬 OTA 시험을 통과했다.
중단 두 차례 후 재개, 서명 오류와 이전 패키지 거부, 쓰기 중단 후 재시도, 읽기 대조,
원본 커널과 기기 트리 보존, 가상 A→B→A 복귀까지 확인했다.
