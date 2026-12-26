# Lite 141 실험판 · FBNeo 첫 실행

140에서 게임별 설정이 없어도 준비 중에 별도 Python을 실행해 코어의 옵션 목록을 만들었다.
Lite의 읽기 전용 기본 FBNeo 경로에서 BananaFront 개인 시험 실행 조건이 맞고
공통값과 게임별 변경값이 모두 비어 있으면 이 작업을 건너뛴다.
실행기의 전체 해시 확인과 일회성 승인 검사는 유지한다.
기존 RetroArch 설정, 리맵, 저장 경로와 분리된 실행 환경을 그대로 만든다.
변경값이 있으면 전체 옵션을 읽어 검증한다. 설정 메뉴도 전체 목록을 읽는다.

## 재현

독립 WSL 빌드 폴더에서 140 작업물과 캐시를 보존한 채 실행한다.
V는 이 폴더의 절대 경로다. 새 이미지 생성은 같은 출력 폴더가 없을 때만 가능하다.

```bash
unshare -m --propagation private bash "$V/probe.sh"
unshare -m --propagation private bash "$V/image.sh"
unshare -m --propagation private bash "$V/compare.sh"
bash "$V/regression.sh"
bash "$V/../front-ota/transport130/ota.sh" --installed-140
```

140과 141 루트 13,796개 항목을 비교했다. 변경은 버전 정보 네 파일과
ra-settings.py에 한정됐고 소유자와 모드는 유지됐다.
ARM64 QEMU에서 설치된 코드를 이용한 최초 비교는 sf2, 1942, 한글 폴더/galaga
세 경로의 설정 준비 중앙값이 1,762.4ms에서 48.5ms로 줄었다.
옵션 캐시만 지운 시험이다. 실제 ROM 로딩, 저장장치 콜드 부팅, 실기 FPS와
첫 소리 시간은 측정하지 않았다. 전체 파일 검사는 별도라 여전히 시간이 든다.

임시 경로를 정규화한 뒤 생성 파일을 비교했다. 공통값과 게임별 코어 설정,
버튼 설정이 있는 경우와 승인 정보가 빠진 경우도 확인했다.
한글과 영어 하단 대시보드 각 35장, 프레임 전달과 응답, 한글 경로 9개에서
PS2 게임별 설정과 기본값 복원 시험을 통과했다. 실기 패드 인계는 별도 확인 대상이다.

## 비공개 시험 이미지 SHA-256

```text
68d3b15c2a4665438a21e9ae8611b003e8ec1659890de57551355293e1fb5d76  DuoLite-Front-Start141-PRIVATE-UNTESTED.img
c02e0367d9481f0120cbe4564aca10895b157d6ea8efd42898fa02c95e00aedc  DuoLite-Front-Start141-PRIVATE-UNTESTED.img.gz
```

140 설치 클라이언트와 141 루트를 사용한 로컬 모의 OTA에서 다운로드 두 번 중단 후 자동 재개,
잘못된 서명과 재전송 거부, 쓰기 중단 후 재시도와 전체 읽기 비교, 원래 커널과 DTB 보존,
A → B → A UUID 전환을 확인했다. 공개 GitHub 채널과 실기 부팅은 검증 전이다.
