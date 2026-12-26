# Sat104 및 Lab104 새턴 하단 메뉴 복귀

기존 Pirry는 하단 메뉴가 열리면 10ms 간격으로 일시정지 파일을 확인하면서
YabauseExec 호출을 보류했다. 프레임 제한기는 그동안 흐른 단조 시계 시간을
복귀한 프레임의 지연으로 계산했다. 자동 건너뛰기 설정이 켜져 있으면 메뉴에서
돌아온 직후 불필요한 건너뛰기를 요청할 수 있었다.

복귀한 메인 루프에서 한 번만 신호를 보낸다. VDP2 제한기는 다음 호출에서
신호를 소비해 시간 기준과 대기 중인 건너뛰기를 초기화한다. 메뉴 스레드에서
렌더러의 카운터를 직접 변경하지 않는다. 실제 처리 지연에 대한 자동 건너뛰기,
PAL과 NTSC 구분, 2배속 모드는 유지한다.

## 재현

기존 FPS61의 기종별 main.cpp 및 헤더와 CPU63의 threads.o,
Audio62의 sndsdl.o를 사용한다. SOURCE는 banana-build와 yabause를 포함하는
해당 기종의 빌드 트리다. 각 빌드는 비어 있는 별도 디렉터리에서 실행한다.
V는 이 도구의 절대 경로다.

~~~sh
python3 -B "$V/test.py" "$SOURCE/yabause/src/vdp2.cpp" "$CXX"
python3 -B "$V/build.py" "$SOURCE" "$FPS61" "$AUDIO_OBJ" "$THREADS_OBJ" "$STRIP"
python3 -B "$V/stage.py" "$PRIVATE_OVERLAY" engine
~~~

stage.py는 Lite Wake103 또는 공용 Lab101의 일회용 루트 복사본에서 사용한다.
기존 엔진, 감독 프로그램 및 후보의 SHA-256을 대조하며 라이트 실행기 해시도 갱신한다.
다른 도구 체인으로 생성한 후보의 해시가 다르면 설치를 거부한다.
루트와 이미지 조립 후 다음 검사로 엔진과 SDL 로그 형식을 확인한다.

~~~sh
python3 -B "$V/check-images.py" "$LITE_ROOT" "$SHARED_ROOT"
~~~

## 결과

- 두 기종별 소스에서 기존 제한기와 수정 제한기를 각각 ARM64 코드로 컴파일했다.
  가상 시계와 3초 일시정지를 사용해 각 660개 조건을 검사했다.
  자동 건너뛰기 활성 330건 중 기존 326건, 수정 0건에서 복귀 직후 건너뛰기를 요청했다.
  기존 코드도 초 경계 4건에서는 새 기준을 설정했다. 이는 요청 수이며 실제 누락된 화면 수와 다르다.
- 두 엔진에서 FPS 표시 전환과 설정 조합 48건씩을 검사했다. 두 루트의 UI는
  Wake103과 Lab101의 UI와 각각 동일했다. 등록 시스템과 코어 목록도 inventory103.json과 같았다.
- 두 SDL2 바이너리에서 직접 읽은 출력 형식의 단계별 소요 시간은 소수점 세 자리다.
  기존 분석기는 두 자리만 읽었다. 수정 후 양쪽 형식을 모두 처리한다.
  시험용 5, 50, 60fps 기록은 실기 측정값이 아니다.
- Lite의 설치 버전을 사용해 가상 후속 버전 0.8.0.105-beta7의 목록 선택 검사를
  11건 통과했다. 공용판 A/B 전환과 복구 모의 시험은 24건 통과했다.
  GitHub 공개 피드는 변경하지 않았다.

게임을 계속 플레이할 때의 저속 원인과 실제 출력 속도는 미확인이다.
공용판의 기본 오디오 출력은 계속 음소거 상태다.

## 비공개 SD 이미지 SHA-256

~~~text
61401eca3dc778f92f8c5e368606743dd9d42f14d35784fd6ec8ef6f17cbd7ff  DuoLite-Front-Sat104-PRIVATE-UNTESTED.img.gz
eaba29bfaf1acc481a2f384048b04a3fe5c6cd4a9a5551e6234beb6829686c90  DuoLite-Front-Sat104-PRIVATE-UNTESTED.img
1cb2f8fa1d4b00d792c1bca6d7b7cfd3cbffb5f03cb83af4493d5c6124e21bf6  Duo-DuoLitePlus-Lab104-PRIVATE-UNTESTED.img.gz
d4c1ef200ae2540f0958edd7188500220046fc4562dea57d90ea87e497b3f54f  Duo-DuoLitePlus-Lab104-PRIVATE-UNTESTED.img
~~~

## 하단 메뉴와 프레임 측정 112

기존 SDL2는 첫 GL 읽기부터 구간을 시작하고, 다음 구간의 시작은 직전 구간의 마지막 표시 확인 시점으로 잡는다. 하단 메뉴에서 YabauseExec을 멈추면 그 시간이 다음 표시 구간에 포함된다. 메뉴를 열어 둔 한 구간의 낮은 수치만으로 게임의 지속 속도를 판단할 수 없다.

build.py와 stage.py 양쪽 명령의 첫 인자로 --pause-markers를 추가하면 두 기종용 후보 빌드가 하단 일시정지 진입과 복귀 시 표식을 한 번씩 남긴다. 옵션이 없으면 종전 104판을 유지한다. 기존 이미지에 포함된 바이너리에는 이 표식이 없다.

frames.py는 일시정지 중과 복귀 직후 첫 측정 구간을 전체 통계에서 제외하고 excluded_menu_windows에 개수를 기록한다. 표식이 없는 과거 로그에서는 메뉴 시간을 분리할 수 없다. 시간 제한이나 렌더러는 변경하지 않았다. 실제 게임에서 계속 5fps가 나오는 현상은 별도 실기 분석이 필요하다.

두 ARM64 실행 파일을 개별 빌드하고 임시 오버레이에서 버전, FPS 전환과 게임별 설정 48건을 확인했다. 기존 main.cpp와 비교한 변경은 표식 출력 두 줄이며 vdp2.cpp는 일치했다. 두 이미지의 ARM64 Python에서 합성 로그를 검사했다.
