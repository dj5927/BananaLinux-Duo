# Duo 카트리지 테마의 실행 시간과 효과음

기본 Pixel 테마는 360ms에 실행을 요청한다. 기존 Carts는 900ms에 요청했고
560ms에 insert만 보냈다. Duo 오디오 처리기는 ready 파일이 있으면 insert를
생략하므로 이 조합에서는 준비음도 삽입음도 들리지 않을 수 있었다.

Duo 전용 UI 사본에만 적용한다. 실행 시작 시 ready를 보내고 기존 두 화면의
움직임은 2.5배로 재생한다. 준비음이 없을 때를 위한 insert 요청은 224ms에
보낸다. 360ms 이후 첫 갱신에 게임을 한 번만 요청한다. 변경한 시간은
메뉴의 애니메이션 시간이다. 오디오 반납, 장치 준비, 게임 로딩 시간은 별도다.

## 재현 방법

라이트와 SM7750용 소스에서 아래 절차를 각각 실행한다.
SRC는 carts.cpp가 있는 폴더다. CXX는 해당 플랫폼의 ARM64 C++ 컴파일러다.

    python3 -B apply.py "$SRC"
    python3 -B test.py "$SRC" >test.cpp
    "$CXX" -static -std=c++17 test.cpp -o check-cart
    qemu-aarch64 ./check-cart

실제 코드에서 시작과 갱신 부분을 추출해 여덟 가지 갱신 간격으로 연속 두 번
시험한다. 중복 갱신과 프레임 건너뛰기도 포함한다. 새 carts.o를 링크한 뒤
읽기 전용 ROOT, 새 UI 바이너리, 존재하지 않는 결과 경로를 지정한다.

    bash probe.sh "$ROOT" "$UI" "$OUT" duolite

공용판은 retroid-duo 및 retroid-duo-lite-plus를 별도 결과 경로에서 시험한다.
빈 NES 파일은 목록과 실행 요청 확인용이다. ROM은 구동하지 않는다.
120ms와 359ms의 상하 화면이 각각 바뀌고, 359ms에는 B 입력이 거부되며
360ms에 입력이 허용되고 실행 요청이 정확히 한 번 기록되는지 확인한다.
