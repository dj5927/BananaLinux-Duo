# BananaOS Duo

**한국어** · [English](README.en.md)

[정식 업데이트 0.8.0.51](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.51) · [설치용 전체 SD 이미지 0.8.0.50](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.0.50/banana-duolite-rgds-0.8.0.50.img.gz) · [업데이트 SHA-256](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.0.51/SHA256SUMS-duolite-rgds.txt) · [문제 제보](https://github.com/dj5927/BananaLinux-Duo/issues)

BananaOS Duo는 **Retroid Pocket Duo 시리즈**를 위한 커뮤니티 리눅스 커스텀 펌웨어입니다. [BananaOS RG DS 한국어판](https://github.com/dj5927/BananaLinux)의 메뉴, 게임 라이브러리, 설정 및 실행기 구조를 바탕으로, Qualcomm 기반 듀얼 화면 기기에 맞춰 이식하고 있습니다. Retroid의 공식 펌웨어는 아닙니다.

## 지원 기기

| 기기 | 개발 상태 | 설치 및 업데이트 |
| --- | --- | --- |
| **Retroid Pocket Duo Lite** (SM6125) | 🟢 정식 0.8.0.51 | 0.8.0.50 전체 이미지로 설치 후 OTA 1회 |
| **Retroid Pocket Duo** (SM7750) | 🟡 개발 중 | 공개 설치판 준비 중 |
| **Retroid Pocket Duo Lite Plus** (SM7750, Plus) | 🟡 개발 중 | 공개 설치판 준비 중 |

Duo Lite용 펌웨어를 Duo 또는 Plus에 설치하지 마세요. 기기마다 화면, 터치, 입력, 부트 및 전원 관리 설정이 다르므로 각 기종에 맞는 검증과 배포가 필요합니다. [기기별 개발 계획](docs/DUO-FAMILY.md)을 참고하세요.

## 듀오 라이트 정식 업데이트 0.8.0.51

**처음 설치한다면 [0.8.0.50 전체 SD 이미지](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.50)로 부팅한 뒤 시스템 업데이트를 한 번 실행하세요.** 이미 0.8.0.50을 사용 중이라면 바로 업데이트하세요.

- 피넛 네이티브에서 NUP를 처음 준비할 때 하단 화면에 단계별 진행 상황과 온도, 충전 상태를 표시합니다. 전체 작업량을 알 수 없는 단계는 경과 시간을 표시합니다.
- CPU 온도가 65°C를 넘으면 팬 속도를 점차 높여 80°C부터 최대로 구동합니다. 진동 파형은 약 165Hz로 조정했습니다.
- 내장 부팅 시 게임용 SD에 `banana-ui.log`와 `game.log`의 최근 기록을 파일당 최대 512KiB까지 복사합니다. `/run/sd2/banana/logs/`에서 사본을 삭제해도 다시 생성됩니다. 로그를 공유하기 전에 게임 이름과 파일 경로를 확인하세요.

## 듀오 라이트 첫 정식판

**2027년 1월 1일 · Duo Lite 0.8.0.50**

- **Tube-AIO**에서 하단 화면으로 목록을 탐색하고 상단 화면으로 영상을 재생할 수 있습니다. 한국어 음성이 제공되면 우선 선택합니다.
- **3DS**에서 반복되는 그래픽 명령 처리와 셰이더 준비를 개선했습니다. Peanuts Native에는 레조넌스 한국어판 최적화가 포함됩니다.
- **Mega Drive**에서 Genesis Plus GX를 선택했을 때 일부 BIN·SMD·압축 ROM의 실행을 막던 검사를 고쳤습니다. 코어별 세이브 분리는 유지합니다.
- **WinSCP·SFTP**에서 `/Internal`과 `/SD`로 저장소를 구분합니다. `/roms2`, `/bios2`, `/saves2`, `/states2`는 SD의 해당 폴더로 연결됩니다.

SD에서 부팅하면 `/SD`가 현재 카드로 연결됩니다. 내장 부팅 상태에서 외장 SD가 없으면 `/SD`에 안내만 표시됩니다. 기존 `/data`와 `/roms`의 동작은 유지됩니다.

## 지원 게임기와 에뮬레이터

듀오 라이트에서 사용하는 ROM 폴더와 실행기 안내입니다. 기종과 게임에 따라 지원 범위와 성능이 달라질 수 있습니다.

**코어**는 BananaFront 또는 RetroArch에서 사용하는 Libretro 모듈이며, **SA**는 별도로 실행되는 에뮬레이터나 게임 엔진입니다. **†**는 기기 전용 시험 실행 경로입니다. 표의 포함 여부는 실기에서 모든 게임이 정상 구동된다는 보증이 아닙니다.

### Nintendo

| 기종 | ROM 폴더 | 코어 (Libretro) | 독립 실행 (SA) |
| --- | --- | --- | --- |
| **Nintendo DS** | `roms/nds` | – | BananaDS † · SuperDrastic † |
| **Nintendo 3DS** | `roms/3ds` | – | Peel 3DS |
| **Nintendo 64** | `roms/n64` | Mupen64Plus-Next | – |
| **Super Nintendo / Super Famicom** | `roms/snes` | Snes9x | – |
| **NES / Famicom** | `roms/nes` | BananaNES · FCEUmm | – |
| **Game Boy / Game Boy Color** | `roms/gb` · `roms/gbc` | Gambatte · mGBA | – |
| **Game Boy Advance** | `roms/gba` | gpSP · mGBA | GBA DS † |
| **Game & Watch** | `roms/gameandwatch` | – | MAME (Game & Watch) |

### PlayStation · Sega

| 기종 | ROM 폴더 | 코어 (Libretro) | 독립 실행 (SA) |
| --- | --- | --- | --- |
| **PlayStation (PS1)** | `roms/psx` | PCSX ReARMed · SwanStation | DuckStation † |
| **PlayStation Portable (PSP)** | `roms/psp` | – | PPSSPP 2.0.2 † |
| **PlayStation 2 (PS2)** | `roms/ps2` | – | ARMSX2 † |
| **Mega Drive / Genesis** | `roms/megadrive` | PicoDrive · Genesis Plus GX | – |
| **Sega Saturn** | `roms/saturn` | – | Yaba Sanshiro (Pirry) † |
| **Dreamcast** | `roms/dreamcast` | – | Flycast † |

### 아케이드 · 기타 콘솔

| 기종 | ROM 폴더 | 코어 (Libretro) | 독립 실행 (SA) |
| --- | --- | --- | --- |
| **PC Engine / PC Engine CD** | `roms/pcengine` · `roms/pcenginecd` | Beetle PCE Fast | – |
| **WonderSwan / WonderSwan Color** | `roms/wonderswan` · `roms/wonderswancolor` | Beetle WonderSwan | – |
| **Neo Geo Pocket / Neo Geo Pocket Color** | `roms/ngp` · `roms/ngpc` | Beetle NeoPop | – |
| **아케이드 (Neo Geo·CPS 포함)** | `roms/fbneo` | FinalBurn Neo (FBNeo) | – |

### 컴퓨터 · 게임 엔진

| 기종 | ROM 폴더 | 코어 (Libretro) | 독립 실행 (SA) |
| --- | --- | --- | --- |
| **MS-DOS** | `roms/dos` | DOSBox Pure | – |
| **NEC PC-98** | `roms/pc98` | Kairo98 | Kyuhachi X † |
| **MSX** | `roms/msx` | blueMSX | – |
| **Commodore 64** | `roms/c64` | VICE x64sc | – |
| **ZX Spectrum** | `roms/zxspectrum` | Fuse | – |
| **PICO-8** | `roms/pico-8` | Fake-08 | – |
| **RPG Maker 2000 / 2003** | `roms/easyrpg` | – | EasyRPG Player |
| **RPG Maker XP / VX / VX Ace** | `roms/mkxp` | – | mkxp-z |
| **ScummVM 어드벤처** | `roms/scummvm` | – | ScummVM |
| **Peanuts Native** | `roms/peanuts` | – | Peanuts Native |

**사용 팁**

- 에뮬레이터가 여러 개면 **설정 → 기타 게임기 → 에뮬레이터** 또는 게임 목록의 **X** 메뉴에서 해당 기종에 제공되는 옵션을 선택할 수 있습니다.
- **DS:** 현재 표는 일반 DS 게임의 실행 경로 기준입니다. DSi 전용 게임·NAND 및 NanoDS는 지원 목록에 포함하지 않습니다.
- **3DS**는 Peel로 실행합니다. Peel의 OpenGL·Vulkan 모듈은 내부용입니다.
- **PSP:** PPSSPP는 SA 전용입니다. **PC-98:** Kairo98 코어와 Kyuhachi X SA가 포함되며 NP2kai는 기본 포함 목록에 없습니다.
- 일부 시스템은 사용자가 준비한 BIOS 등이 필요합니다. **Ports** (`roms/ports`)의 PortMaster는 별도 설치·실행 환경이며, 모든 포트의 구동을 보장하지 않습니다.
- Duo/Plus는 개발 중이므로 이 목록을 해당 기기의 지원 목록으로 사용하지 마세요.

## 시작하기 (Duo Lite 전용)

**부팅 전제 조건:** 외장 microSD로 BananaOS Duo를 부팅하려면 기종에 맞는 ABL 작업이 사전에 완료되어 있어야 합니다. 이 문서에서는 ABL 작업 방법은 다루지 않습니다.

### 신규 설치

1. [전체 SD 이미지](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.0.50/banana-duolite-rgds-0.8.0.50.img.gz)와 [SHA-256 목록](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.0.50/SHA256SUMS.txt)을 받으세요.
2. 자료를 백업하고 SHA-256을 확인하세요. 압축을 풀어 `.img`를 여분의 microSD에 이미지 기록 도구로 기록하세요. **선택한 카드의 기존 데이터가 지워집니다.**
3. 정확한 기종의 외장 SD 부팅 환경에서 부팅하고 최초 초기화가 끝날 때까지 기다리세요. 내부 Android 저장소나 부트로더를 덮어쓰지 마세요.
4. 첫 설치 시 A와 B 모두 0.8.0.50입니다. 이전 버전으로 복원하려면 서로 다른 버전의 슬롯이 필요합니다.
5. Wi-Fi와 전원을 연결하고 **시스템 업데이트**에서 **0.8.0.51**을 설치하세요. 재부팅한 뒤 버전이 0.8.0.51인지 확인하세요.

### 기존 설치 업데이트

- **0.8.0.50** 또는 **0.8.0.42 베타75~89** 사용자는 자료를 백업하고 전원을 연결한 뒤 시스템 업데이트에서 **0.8.0.51**을 선택하세요. 시험판 표시를 꺼도 됩니다. 카드를 다시 기록할 필요가 없습니다.
- 베타74에서는 [0.8.0.50 업데이트 파일 3개](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.50)로 먼저 수동 업데이트한 뒤 0.8.0.51로 올리세요. 더 오래된 버전은 직접 업데이트 대상에서 제외됩니다.
- [서명된 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.51)를 수동으로 준비할 때는 `.update.tar`와 이름이 같은 `.release-manifest.json` 및 `.release-manifest.sig`를 함께 `/data/banana/updates/`에 두세요. TAR는 압축을 풀지 마세요.
- 0.8.0.51은 서명 검사, ARM64 모의 시험, 임시 디스크의 A/B 업데이트 및 복원 시험을 통과했습니다. 이 버전의 실기 OTA와 재부팅은 아직 확인하지 못했습니다.

## 개발·소스 코드

기본 브랜치 `main`은 검토된 공개 **소스 미리보기**로, 릴리즈 태그의 배포 시스템과 동일한 완성 이미지가 아닙니다. 이 브랜치에는 14개 Libretro 코어 후보가 설정돼 있지만 실제 배포·구동 여부를 보장하는 목록은 아닙니다. 독립 실행 에뮬레이터 또한 작업 상태가 서로 다릅니다. 배포판의 정확한 변경 소스, 구성과 라이선스는 해당 릴리즈 및 첨부 안내를 확인하세요.

- [Duo Lite 이식 설계](docs/DUOLITE-PORTING.md)
- [Duo 시리즈 개발 계획](docs/DUO-FAMILY.md)
- [공개 소스 빌드 범위 및 조건](docs/DUOLITE-PUBLIC-SOURCE-CANDIDATE.md)
- [구성 요소별 원본·버전·라이선스](docs/PUBLIC-PREVIEW-COMPONENTS.md)
- [기여 방법](CONTRIBUTING.md)

현재 공개 소스 빌드 프로필은 불완전하며 그 자체로 부팅 가능 이미지를 만들 수 없습니다. 기존 검증 절차와 빌드 제한을 유지합니다.

## 문의 및 버그 제보

[Issues](https://github.com/dj5927/BananaLinux-Duo/issues)에 기기명, 펌웨어 버전, 에뮬레이터, 재현 순서와 필요한 로그를 남겨주세요. 개인 정보, 계정 정보, 저장 파일 및 게임 원본은 공개 이슈에 첨부하지 마세요.

## 출처 및 라이선스

- [BananaLinux](https://github.com/Bananalinux/BananaLinux) — JorreFog 및 BananaOS 커뮤니티의 원본 프로젝트.
- [BananaOS RG DS 한국어판](https://github.com/dj5927/BananaLinux) — 공통 UI, 한글화 및 기능 이식의 기반.
- [ROCKNIX](https://github.com/ROCKNIX/distribution) / [ROCKNIXDS](https://github.com/JorreFog/ROCKNIXDS) — 기기 지원과 관련 소스·UI의 출처.
- [Armada](https://github.com/armada-os/armada) — SM7750 기종 지원 연구의 참고 프로젝트.
- [Peel 3DS](https://github.com/ievy3/Peel) 및 관련 에뮬레이터 프로젝트 — 각각의 원본 개발자와 기여자에게 감사드립니다.

BananaOS의 자체 MIT 적용 코드에는 원본 [MIT 라이선스](LICENSE)가 유지됩니다. Linux 커널, 에뮬레이터, 외부 라이브러리, 글꼴 및 이미지 등의 별도 라이선스와 저작권 표기는 [THIRD_PARTY.md](THIRD_PARTY.md)와 구성 요소별 원본 고지를 따릅니다. 일부 구성 요소에는 비상업적 이용 조건 등이 적용되며 모든 배포 파일에 일괄 MIT가 적용되는 것은 아닙니다. 게임 ROM, BIOS 등의 권리는 이 프로젝트가 부여하지 않습니다.
