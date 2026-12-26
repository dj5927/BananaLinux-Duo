# Lab118 공용판 EasyRPG 비공개 시험

retroid-duo와 retroid-duo-lite-plus 전용이다. Lite Sat113은 입력 자료로만 사용했다.
Lite의 root 소유 일시정지 파일 검사를 그대로 쓰면 UID 1000으로 동작하는 공용판의 요청을 거부한다.
공용판 Player와 BananaFront의 세션 이름과 소유자 검사를 맞췄다. 상단 화면 임대와 부모 메뉴가 필요하다.

## 제작 및 재검사

- Lab116 UI 복사본에 ui.py를 적용하고 변경된 파일을 ARM64로 다시 컴파일해 direct를 만든다.
- Lite EasyRPG 빌드 트리를 player.py에 전달해 engine에서 SDL 코드를 다시 빌드한다. guard.cpp는 공용판 pirry의 display.h와 함께 빌드한다.
- Lab116 A의 폐기 가능한 오버레이에서 stage.py ROOT LITE ENGINE UI BUILD 순서로 실행한다. 실제 SD에는 사용하지 않는다.
- sm118 작업 폴더에서 이 디렉터리의 절대 경로를 v로 지정한다. 아래 검사는 Linux 전용이다.

```bash
bash "$v/test-parent.sh" "$EASYRPG_SOURCE"
bash "$v/home.sh" A.sqfs direct
unshare -m --propagation private bash "$v/readback.sh"
```

호스트 모의 일시정지 100회, 두 모델의 한영 홈 설정 재실행, ARM64 Player 버전 조회와 공유 라이브러리 검사가 통과했다.
실행기 후반부는 대체 프로그램으로 CP949 전달, 게임별 배율 우선순위, 압축 파일별 저장 경로 분리 및 재사용을 확인했다.
PS2 캡처 18건, 모의 슬롯 전환 24건, 가상 PCM 검사와 이미지 파티션 및 압축 무결성 검사도 통과했다.
실기 부팅, 게임, 패드, 스피커, 무선망과 GitHub OTA 복구는 미검증이다. 물리 오디오는 비활성 상태다. 배포 금지.

## SHA-256

```text
ba098f9ae681f92a628acb2dc1cefefa03dd8b415a888247646caf03dc3048b5  Duo-DuoLitePlus-Lab118-PRIVATE-UNTESTED.img.gz
30fca030855f1ad49d8f5515d136f67bde88eadfe8a402c2db1016d9eb795273  Duo-DuoLitePlus-Lab118-PRIVATE-UNTESTED.img
```
