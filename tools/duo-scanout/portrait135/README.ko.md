# Lite 136차 새턴·드림캐스트 상단 화면 GPU 회전 시험

실기 미검증 비공개 이미지다. 135차 조립은 중단됐다. 경로와 환경 변수의
135는 기능 이름이며 136차에서 버퍼 크기와 중복 검사까지 포함한다.
공용판에는 이 SDL 변경을 적용하지 않는다.

## 동작 범위

기본은 기존 출력이다. 실험실에서 /data/banana/portrait135-test 일반 파일이
있을 때만 두 실행기가 BANANA_PORTRAIT135=1을 설정한다. 심볼릭 링크는 거부한다.
파일을 제거하고 게임을 다시 실행하면 원래 경로로 돌아간다.

기존 상단 단독 소유권과 270도 회전, 1080×1920 패널, GLES 3 이상,
기본 읽기 프레임버퍼, 960×540 또는 1920×1080 입력, 비다중표본 구성을 요구한다.
HUD 등 기존 합성이 필요한 경우에는 원래 경로를 유지한다.
DRM 상단 버퍼 두 개를 EGL로 가져와 별도 컨텍스트에서 원본을 GPU 텍스처로
복사하고 셰이더로 회전한다. CPU 픽셀 읽기와 회전을 건너뛰지만 GPU 복사와
glFinish 대기는 남는다. 실제 프레임 시간과 지연 개선 여부는 미측정이다.

가져오기 실패 시 기존 출력으로 복귀한다. 그리기나 컨텍스트 복구,
화면 전환 또는 완료 확인 실패 시 새 프레임 제출을 중단한다.
실기에서는 imported both upper buffers 로그와 실제 flip 성공을 함께 확인한다.
로그만으로 속도를 판정할 수 없다. 동일 게임·장면에서 기본값과 시험 설정의
프레임 시간, 입력 응답, 음 끊김과 하단 F 메뉴 복귀를 함께 비교한다.

## 재현

독립 빌드 작업 디렉터리에서 실행한다. P는 독립 소스 루트다.
Lite 133과 기존 perf-satdc 두 소스 트리 및 빌드 캐시, 두 ARM64 툴체인,
QEMU, Mesa, 기존 화면 기준 자료가 필요하다. 이미지 생성은 빈 출력 경로만 허용한다.

```bash
set -e
G="$P/tools/duo-scanout/portrait135"
bash "$G/check.sh"
bash "$G/build.sh"
for s in verify overlay image compare dashboard; do
    unshare -m --propagation private bash "$G/$s.sh"
done
bash "$P/tools/duolite/front-ota/transport130/ota.sh" --installed-133
```

## 오프라인 검증

- 소프트웨어 EGL에서 알파 0비트와 8비트, 두 해상도 각각 4프레임씩 총
  33,177,600개 출력 픽셀과 원래 GL 상태를 검사했다. 실제 DMA 가져오기는 모의 처리했다.
- 별도 시험에서 파이프, 짧은 버퍼, 중복 파일을 거부했다. 두 ARM64 SDL에서
  소유권, 버퍼 선택, 내보내기 실패, flip 실패와 완료 신호 누락을 모의 시험했다.
- Lite 133 대비 13,794개 항목에서 SDL 두 개, 실행기 두 개, 감독 프로세스 하나와
  식별 정보 네 개만 달라졌다. 양쪽 SDL을 136 루트에서 ARM64 QEMU로 로드했다.
- 설치된 UI의 한글·영어 각 35장 중 각 31장은 기준과 동일하고 4장씩은
  터치 선택 표시만 이동했다. PS2 입력 조합과 새턴 설정 읽기 97건을 검사했다.
- 133차 기존 클라이언트, 임시 키와 모의 전송을 사용했다. 두 번 중단 후 자동 재개,
  서명 오류와 재설치 거부, 임시 슬롯 쓰기 중단과 재개, 682,647,552바이트
  대조, 잘못된 커널·DTB 거부, 임시 부팅 UUID A → B → A 전환을 확인했다.
  실제 GitHub OTA나 SD 부팅은 시험하지 않았다.

## 압축 단계 재시도

실제 136차 생성 중 원본 이미지 검증 이후 WSL gzip에서 메모리 할당 오류가 발생했다.
이 경우에만 기존 검증 로그의 원본 SHA-256과 RAW-SHA256.txt를 확인하고
Windows에서 아래 명령을 실행한다. 미완성 .gz.partial은 배포 대상에서 제외한다.
원본과 압축 해제 결과의 해시가 다르면 완성 파일을 생성하지 않는다.

```powershell
python -B tools/duo-scanout/portrait135/repack.py G:\Duo-Front-raw-cache18 G:\Duo-Front-Gpu136-PRIVATE-1226
```

압축 해제 대조 통과. 실기 미검증 파일의 SHA-256은 다음과 같다.

```
8331479cc3f6a8d01737d332d7d7ef8fd1168aa787fd3e0e95a00493a76caf58  DuoLite-Front-Gpu136-PRIVATE-UNTESTED.img
86554cb23a53cb04789486df39d5f8ea3872e0280a4b6a817a4389e7d2cda083  DuoLite-Front-Gpu136-PRIVATE-UNTESTED.img.gz
```
