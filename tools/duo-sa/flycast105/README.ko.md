# Duo Lite DC105 비공개 검증판

Sat104의 Flycast는 게임 경로 하나만 허용해 BananaFront가 게임별 설정을 붙이면 시작 전에 종료됐다. DC105는 기존 경로와 함께 `-config <profile> <rom>` 형식을 허용한다. 해상도, 프레임 건너뛰기, 수직 동기화, FPS 표시만 허용하며 중복과 잘못된 값은 거부한다. 기기 및 세션 확인은 유지한다.

기존 Lite 전용 빌드 트리를 LITESRC로 지정하고 빈 작업 디렉터리에서 이 폴더의 build.py에 해당 경로를 전달한다. stage.py는 0.8.0.105-beta7 임시 루트에만 적용한다.

~~~sh
python3 -B "$V/build.py" "$LITESRC"
python3 -B "$V/test.py" "$NEWROOT/usr/libexec/banana/lite_profile.py" "$LITESRC/source/core/cfg/cl.cpp" "$CXX"
bash "$V/test-entry.sh" "$OLDROOT" argument
bash "$V/test-entry.sh" "$NEWROOT"
~~~

V는 이 폴더, OLDROOT와 NEWROOT는 각각 Sat104와 DC105의 마운트된 루트, CXX는 ARM64 크로스 컴파일러다. ARM64 QEMU에서 기본값과 설정 143종, 잘못된 설정 12종 및 인자 수 검사를 통과했다. 새 실행 파일은 정상 설정으로 세션 검사까지 도달하고 기기 밖에서 실행을 거부했다.

SD 이미지 검사에서 원본 커널 및 DTB 보존과 모의 B 슬롯 전환 및 복귀를 확인했다. 한글 및 영어 메뉴 테스트에서 PS2 키 조합과 SA 6종 대시보드 검사가 통과했다. 실기 부팅, 패드 이동, 실제 게임 속도 및 온라인 OTA는 미검증이다. 공개 배포용으로 사용하지 않는다.

~~~text
800fd00d5b03f7bfc66c7e740284e13385835e984f3d9e8233902d80a16148c4  DuoLite-Front-DC105-PRIVATE-UNTESTED.img.gz
aa5f3c73afde3591befff93ac8b6d81beeddb4317b23e8e367cfdd3eea86b59f  DuoLite-Front-DC105-PRIVATE-UNTESTED.img
~~~
