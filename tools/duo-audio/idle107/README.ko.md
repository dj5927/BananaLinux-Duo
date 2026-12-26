# Idle107 라이트 비공개 SD 검증판

DC105의 전용 PipeWire 출력은 마지막 클라이언트가 떠나면 180초 뒤에 유휴 중단될 수 있다. 메뉴와 게임이 번갈아 사용할 때 출력을 다시 여는 경로를 줄이기 위해 전용 출력의 session.suspend-timeout-seconds를 0으로 설정했다. 시스템 전체 절전 설정, 믹서 볼륨, 게스트의 직접 출력 요청과 종료 처리는 유지한다. node.always-process를 추가하지 않는다.

## 빌드와 검사

DC105의 Flycast 스테이징 이후 일회용 라이트 루트에 stage.py를 실행한다. 그 뒤 원래의 이미지 조립 과정으로 front-variant와 OTA 소스 영수증을 새로 생성해야 한다. 실제 SD 카드나 사용 중인 시스템에는 적용하지 않는다. 기존 DC105와 Idle107의 읽기 전용 루트를 OLD와 NEW로 지정한다. V는 이 폴더, GRAPH는 tools/sm7750/audio/graph이며 모두 절대 경로를 쓴다. 작업용 Linux 환경에서 Lite ARM64 크로스 컴파일러를 CC로 지정한다.

~~~bash
python3 -B "$V/test-stage.py" "$OLD/usr/share/pipewire/front.conf"
python3 -B "$V/readback.py" "$OLD" "$NEW"
"$CC" -Wall -Werror -O2 "$GRAPH/probe.c" -lasound -o probe
for mode in control keep original candidate; do
  r=$NEW
  if [ "$mode" = original ]; then r=$OLD; fi
  python3 -Bu "$GRAPH/graph.py" "$r" "$r" "$r/usr/share/pipewire" --prime --idle-check "$mode" --require-clean
done
~~~

control은 임시 설정의 유휴 시간을 1초로 단축하고 keep은 0으로 유지한다. 각각 16비트와 32비트에서 세 클라이언트가 종료된 뒤 매번 3초 기다린다. original과 candidate는 16비트에서 첫 클라이언트 종료 후 185초 대기한다. PipeWire 프로세스가 시험용 ALSA 출력 파일을 계속 열고 있는지 확인한다. 기존 설정에서 파일을 다시 열면 앞의 데이터가 잘리므로 대조군의 파일 길이로 실제 소리 누락을 추정할 수 없다.

물리 앰프의 기동 시간, OS 절전 복귀, 배터리 소모와 전력 상태는 실기에서 별도로 확인해야 한다. 유휴 중에도 출력 장치를 유지하면 소비 전력이 증가할 수 있다. SM7750 공용 이미지에는 적용하지 않았다.

## 측정 결과

- Lite ARM64 QEMU와 파일 출력에서 실제 185초를 기다린 결과 DC105는 파일을 닫았고 Idle107은 열어 두었다. 수정판의 스테레오 표식 12,960프레임이 모두 일치했다. 단축 시험에서도 두 출력 형식 모두 같은 결과였다.
- 원래 메뉴의 sound-a1.o로 만든 시험 프로그램에서 BananaNES와 FCEUmm 코어를 합성 음원으로 실행했다. 16비트와 32비트 모두 메뉴 복귀 전후 scroll.wav 1,679프레임과 select.wav 6,720프레임이 원본과 일치했다. 게임 파형은 각각 43,196프레임을 대조했고 최대 오차는 16비트 단위 3이었다. 해당 실행에서 PipeWire 그래프와 클라이언트의 xrun 경고는 없었다.
- 두 SquashFS의 13,794개 항목을 비교했다. 전용 출력 설정과 버전 및 이미지 식별 정보만 바뀌었다. 원본 커널과 DTB는 유지했으며 모의 B 전환과 복귀를 검사했다. 실기 SD 부팅과 온라인 OTA 시험은 남아 있다.

## 실기 일괄 시험

라이트에서 첫 부팅 직후와 185초 무입력 뒤, 절전 복귀 직후 첫 메뉴음을 각각 녹음한다. 스피커와 이어폰 전환 및 직접 출력 게임 진입과 종료 후 소리 복귀를 확인한다. 기존판과 같은 밝기와 무선 설정에서 유휴 전력과 절전 중 배터리 소모도 비교한다. PS2 메뉴 권한, 새턴 지속 속도 및 홈 화면 전환 시간은 별도 기록한다.

~~~text
beb7a78b770a4a174486e7b46d54d733756eb3b92a21ac45c1c24ee1bc85b87a  DuoLite-Front-Idle107-PRIVATE-UNTESTED.img.gz
afc05becf138f2083ca0d1e2edac675bee14abfad58e2568577ce79be2eb5f83  DuoLite-Front-Idle107-PRIVATE-UNTESTED.img
~~~
