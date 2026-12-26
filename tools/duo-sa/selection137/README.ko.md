# 137차 SA 하단 메뉴 선택 유지

## 재현한 문제

기존 Lite 131 UI와 SM7750 134 UI에서 PS2 하단 메뉴를 열고 성능 설정을
선택한 뒤 아직 비활성인 저장 슬롯을 터치했다. 두 ARM64 시험본 모두
선택이 2번 줄에서 1번 줄로 이동했다. 그리기 코드는 비활성 줄을 강조하지
않으므로 선택 표시가 사라지고 A를 눌러도 반응이 없었다.
사용자가 겪은 패드 무응답의 원인이 이 경우와 일치하는지는 실기에서 확인해야 한다.

## 변경점

- 터치 시작과 종료, 패드 이동, 강조 표시가 동일한 행별 활성 조건을 사용한다.
- 실행기가 지원하는 기능이 달라지면 진행 중인 메인 메뉴 터치를 취소한다.
  현재 항목이 사라질 경우 첫 줄을 선택한다. 이때 게임 재개 명령은 보내지 않는다.
- 기존 일시정지 확인, F키 조합, 입력 장치 소유권과 권한, 성능 설정은 유지한다.
- 시험용 코드에서만 현재 선택 번호를 읽는다. 이미지용 UI에는 시험용 접근자나
  selection-check 명령을 넣지 않는다.

## 독립 빌드 환경

기존 Lite 136과 공용 134의 개인 빌드 캐시 및 134 시험용 오브젝트가 필요하다.
P는 소스 루트이며 작업 디렉터리는 독립 빌드 폴더다. 출력 경로가 비어 있어야 한다.
공용 복구 슬롯은 131을 유지한다.

```bash
set -e
export P
W="$P/tools/duo-sa/selection137"
for mode in old fixed;do bash "$W/build.sh" "$mode";done
bash "$W/verify.sh"
bash "$W/build.sh" release
for stage in lite-image shared-image dashboard compare;do
    unshare -m --propagation private bash "$W/$stage.sh"
done
bash "$W/installed.sh"
```

## 확인 범위

기존 두 시험본에서 같은 실패를 확인한 뒤 수정본에서 세 기종, 한국어·영어,
PS2·PSP·드림캐스트·새턴·DuckStation·Game & Watch 조합 36건을 통과했다.
PS2와 DuckStation은 저장 버튼에 손을 댄 동안 저장 기능이 활성화되는 경우와
선택한 슬롯이 비활성화되는 경우도 검사했다. ARM64 QEMU에 모의 이벤트를 넣었다.

- 시험용과 이미지용 settings_gamepanel.o가 기종별로 동일했다. 이미지용 UI에서
  시험 명령 문자열이 없는 것을 확인했다.
- 공용 134 대비 9,092개 항목에서 banana-ui만 변경됐다. Lite 136 대비
  13,794개 항목에서 banana-ui와 버전·식별 정보 네 개만 변경됐다.
- 공용판 두 모델에서 한국어·영어 PS2 홈 메뉴 탐색과 기본 설정 저장·재시작을 확인했다.
  두 슬롯의 한글 경로 처리와 가상 오디오 장치 전환 검사를 통과했다.
- Lite 한국어·영어 각각 35장의 하단 화면을 비교했다. 각각 31장은 기존 기준과
  같았고 네 장은 131차의 터치 선택 위치 변경만 있었다.
- Lite 원본 GPT와 복구 영역, 공용 MBR과 exFAT 주·보조 영역을 검사했다.
  커널·DTB 불일치와 손상 슬롯은 의도한 거부 시험이다.

## 실기에서 한 번에 확인할 항목

실기 시험 전용이며 공개 채널에서 받는 펌웨어가 아니다. 별도 시험용 카드와
기존 게임 저장 자료 백업을 준비한다. 온라인 업데이트는 별도로 승인된 시험
채널이 없는 상태에서 실행하지 않는다.

1. 홈 메뉴에서 절전 전후 각각 첫 입력부터 첫 효과음과 화면 전환까지 기록한다.
2. PS2에서 F를 짧게 누른 뒤 일시정지 확인 전후의 방향키 반응을 비교한다.
   비활성 항목을 터치해도 기존 강조가 남는지, 게임도 같이 움직이는지 확인한다.
3. 내부 해상도를 1.5배로 바꾸고 다른 줄을 터치한 뒤 좌우·A·B로 조작한다.
   화면 설정의 전송 해상도와 내부 해상도가 각각 다음 실행에 반영되는지 본다.
   게임으로 복귀할 때 마지막 패드 입력이 게임에 전달되는지도 확인한다.
4. 같은 장면에서 새턴·드림캐스트의 기본 출력과 136차 선택형 GPU 출력을 비교한다.
   PPSSPP 2배, 3DS, PS2에서 소리 끊김과 프레임 시간, 종료 후 첫 효과음을 기록한다.
   GPU 실험용 표시 파일은 시험이 끝나면 제거한다.

## 137차 비공개 시험 이미지 SHA-256

```
17985f88afaa4ab361e3c44e32bfec3bb5c75fea4fe979f91049df7bc5fe0bfe  DuoLite-Front-Select137-PRIVATE-UNTESTED.img
fe7bad1c12ef67934a57db092ee34e3384f38cf4fe710ae45d9e9ea5f22ad90e  DuoLite-Front-Select137-PRIVATE-UNTESTED.img.gz
5f90249e5c9b88011a11c7ee9d6766a810790e1e85aad772bf810879f6cd33cd  Duo-DuoLitePlus-Lab137-PRIVATE-UNTESTED.img
d69d1dec2791f7e5c4458f58325f7d87b3eff7f5790dcca5f2d792f15742e242  Duo-DuoLitePlus-Lab137-PRIVATE-UNTESTED.img.gz
```

## Lite OTA 오프라인 시험

기존 136차 클라이언트에서 137차로 전송하던 중 두 번 끊긴 뒤 자동으로
재개했다. 서명 오류와 재설치를 거부했고 쓰기 중단 후 재시도하여
682,647,552바이트를 대조했다. 임시 슬롯 UUID A → B → A 전환을 확인했다.
로컬 응답과 임시 시험 키를 썼다. 실제 GitHub 전송과 기기 부팅은 미검증이다.

```bash
bash "$P/tools/duolite/front-ota/transport130/ota.sh" --installed-136
```
