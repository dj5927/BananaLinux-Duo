# Lab111 공용 SD 부팅 시 오디오 상태 기록

Lab104의 A 슬롯을 읽기 전용으로 두고 새 일회용 오버레이에서 stage.py ROOT를 실행한다. 설치된 부팅 스크립트 해시가 다르면 중지한다. 루트 압축 뒤 양쪽 루트 해시와 부팅용 init을 다시 생성해야 한다. 이전 B 슬롯의 내용은 그대로 유지한다.

## 동작

공용 모델과 외부 데이터 마운트 검사를 통과한 뒤 일반 사용자 메뉴 실행 직전에 한 번 확인한다. SD 데이터 파티션의 banana/logs/sm7750-audio-boot.json에 최근 결과를 기록한다. 기록이 실패하면 오류 종류를 표준 오류로 남기고 메뉴 실행을 계속한다. 이전 파일이 남을 수 있으므로 기록 시점을 확인한다.

| stage | 해석 |
|---|---|
| registration | 기기 트리 또는 sysfs에서 ELIZA 카드와 재생 장치를 확인하지 못했다. |
| visibility | 카드가 등록됐지만 세션의 /dev/snd에서 해당 장치를 확인하지 못했다. |
| nodes-matched | 장치 번호와 노드가 일치했다. control, speaker, headphones의 읽기와 쓰기 권한을 별도로 확인한다. |

gpu_only는 해당 모델의 preload.json 설정을 나타낸다. playback은 muted 상태이며 실제 ALSA 스트림이나 믹서를 열지 않는다. 카드 등록 상태는 부팅 직후 한 시점의 결과다. 늦게 등록되는 장치는 반영되지 않을 수 있다.

## 재현

압축된 두 루트를 각각 OLD와 NEW로 읽기 전용 마운트한 뒤 실행한다. 두 번째 명령은 UID 1000에서 실행한다.

~~~sh
python3 -B compare.py "$OLD" "$NEW"
PYTHONHOME="$NEW/usr" qemu-aarch64 -L "$NEW" "$NEW/usr/bin/python3.14" -B test-boot.py "$NEW"
~~~

A 슬롯 8,993개 항목 검사에서 실행 스크립트와 진단 코드만 변경됐다. 두 모델 모두 합성 sysfs의 등록 실패, 미노출, 기록 교체와 심볼릭 링크 거부 검사가 통과했다. 원본 커널, 두 DTB, 부팅 아카이브, 외부 데이터 영역과 압축 이미지의 원본 해시를 확인했다. ARM64 모의 부팅 선택 검사는 실기 부팅, 온라인 OTA 및 실제 출력 확인을 대신하지 않는다. 실기 미검증 비공개 이미지다.

~~~text
2245cdeace1ec61afc8b8c85817cc1428f1e0ec78d3f09ef4c51957bfba19016  Duo-DuoLitePlus-Lab111-PRIVATE-UNTESTED.img.gz
5d2c665444fdf924d9fc01965eff8d9179501b1f8c57af1ea5bb5833f3d112ad  Duo-DuoLitePlus-Lab111-PRIVATE-UNTESTED.img
~~~
