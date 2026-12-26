# PS2 화면 복사와 Lite Peel3DS 비공개 시험 123

## 적용 범위

- 라이트와 공용판 PS2에서 다운로드한 프레임의 행 방향 처리와 알파 보정을 공유 버퍼로 쓰는 한 번의 루프로 합쳤다. 프레임 게시 순서와 완료 검사를 유지한다. PS2 프레젠터와 BananaFront는 이전 파일 그대로다.
- 라이트의 Peel3DS는 [개발자 제공 소스와 설명](https://github.com/dj5927/BananaLinux-Duo/issues/1)에 기반한 v0.3.1-duolite.4를 유지한다. 로컬 Alpha 04 두 번째 첨부 파일에서 소스를 다시 추출하고 디스플레이 변경을 적용해 후보의 네 소스 파일과 대조했다. GLES에서 두 화면의 그리기 전후 상태 저장과 복원을 묶는다. 게임 코어, 라이브러리 선택 화면, Vulkan 경로와 설정 파일은 교체하지 않았다.
- Peel3DS의 정상적인 동작에는 두 화면이 필요하다. 공용판에 Lite 전용 이진 파일을 복사하지 않는다.
- 라이트는 0.8.0.123-beta7, 공용판은 A123과 복구용 B122다. 이미지와 원본 바이너리는 개인 시험용이다. 공용판 스피커는 아직 꺼져 있다. 온라인 업데이트 목록을 변경하지 않는다.

## 재현

개인 빌더에서 저장소 경로 P와 작업 경로 D를 지정한다. 두 SDK, 기존 122차 입력, peel4, perf-pair, 별도 개발 중인 duo-peel/batch.patch와 duo-sa/ps2/output/fused.patch 및 해당 검사 스크립트가 필요하다. 이 폴더는 외부 작업자의 소스와 빌드 산출물을 변경하지 않는다. 새 출력 경로와 격리된 Linux 마운트 공간에서 실행한다.

~~~bash
set -euo pipefail
export P D Y="$P/tools/duo-sa/pair123" E="$D/perf-pair" C=/mnt/g/Duo-Front-raw-cache18
cd "$D"
bash "$Y/check-source.sh"
bash "$Y/test-source.sh"
bash "$Y/prepare.sh"
for f in lite sm;do
    (cd "${f}123" && unshare -m --propagation private bash "$Y/build.sh" "$f")
done
(cd lite123 && bash ../lite113/ota-check.sh)
(cd sm123 && unshare -m --propagation private bash qa98.sh)
unshare -m --propagation private bash "$Y/test-root.sh" lite "$C/root-Pair123.squashfs" "$C/root-Perf122.squashfs"
unshare -m --propagation private bash "$Y/test-root.sh" sm sm123/A.sqfs sm122/A.sqfs
unshare -m --propagation private bash "$P/tools/duo-sa/ps2/reconnect121/installed-profiles.sh" "$C/root-Pair123.squashfs" sm123/A.sqfs
L=/mnt/g/Duo-Front-Pair123-PRIVATE-1226
S=/mnt/g/Duo-Front-SM7750-Lab123-PRIVATE-1226
for o in "$L" "$S"; do (cd "$o" && sha256sum -c SHA256SUMS.txt); done
python3 -B "$Y/archive.py" lite "$L"/*.img.gz "$C/root-Pair123.squashfs" lite123/source.json
python3 -B "$Y/archive.py" sm "$S"/*.img.gz
~~~

## 검사 범위

- Lite 13,794개 항목 중 8개가 변경됐다. 공용판은 9,092개 중 PS2 엔진과 해당 해시 목록 두 개만 바뀌었다. 두 루트에서 파일 소유자와 권한을 대조했다.
- 두 PS2 빌드 각각 모의 일시정지·복귀 100회, 640×360 및 960×540 픽셀 대조, 뒤집기와 오래된 프레임 거부, 잘못된 공유 버퍼 거부를 검사했다. 최종 루트의 기본값 144개, 게임별 조합 288개와 한영 설정 적용을 검사했다.
- Lite의 설치된 Peel3DS 실행 어댑터에는 기존 PipeWire 설정이 추가돼 있다. 이를 포함한 파일을 기준으로 테스트했다. 실제 게임 대신 임시 경로와 대체 프로세스를 사용해 한글 파일명, 화면 필터, GLES와 Vulkan 선택 및 오디오 환경 전달을 확인했다. ARM64 메뉴와 소프트웨어 GLES의 화면 교환, 여백, 회전과 상태 복원을 별도로 검사했다.
- 실제 SD 부팅, 상용 게임, 이니셜D 음악과 프레임 속도, 실물 패드 인계, 물리 스피커와 GitHub OTA 복구는 미검증이다. 이 이미지의 공개 등록과 자동 업데이트 전환은 보류한다.
- 두 압축 이미지의 체크섬과 슬롯 내용을 다시 읽었다. 공용 모의 부팅 전환 24건, Lite의 모의 A → B → A와 오프라인 업데이트 검사를 통과했다.

## 로컬 이미지 SHA-256

~~~text
669e4ee48a62de12bb2fcde37c6fda4e67365ce10e075c9ecb191659ea4ff87d  DuoLite-Front-Pair123-PRIVATE-UNTESTED.img.gz
75d73ffd2768485f227eb1de52a903afc068ea782fa085b11330637f31188797  DuoLite-Front-Pair123-PRIVATE-UNTESTED.img
46be8796e04e6030c6820744059b06ca78a8709b9d52fd91acc5a685a9f51b88  Duo-DuoLitePlus-Lab123-PRIVATE-UNTESTED.img.gz
a156440f0b9814fa4f0e4aaa18545a621494a8698e2bb2585fbded08f0ab61ca  Duo-DuoLitePlus-Lab123-PRIVATE-UNTESTED.img
~~~
