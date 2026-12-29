# BananaOS Duo

**한국어** · [English](README.en.md)

[설치 이미지](https://github.com/dj5927/BananaLinux-Duo/releases/tag/duolite-sd-0.8.0.42-beta25) · [최신 베타 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta59) · [전체 릴리즈](https://github.com/dj5927/BananaLinux-Duo/releases) · [문제 제보](https://github.com/dj5927/BananaLinux-Duo/issues)

BananaOS Duo는 **Retroid Pocket Duo 시리즈**를 위한 커뮤니티 리눅스 커스텀 펌웨어입니다. [BananaOS RG DS 한국어판](https://github.com/dj5927/BananaLinux)의 메뉴, 게임 라이브러리, 설정 및 실행기 구조를 바탕으로, Qualcomm 기반 듀얼 화면 기기에 맞춰 이식하고 있습니다. Retroid의 공식 펌웨어는 아닙니다.

## 지원 기기

| 기기 | 개발 상태 | 설치 및 업데이트 |
| --- | --- | --- |
| **Retroid Pocket Duo Lite** (SM6125) | 🟢 베타 지원 | 외장 microSD 풀 이미지 및 전용 베타 OTA 제공 |
| **Retroid Pocket Duo** (SM7750) | 🟡 개발 중 | 공개 설치판 준비 중 |
| **Retroid Pocket Duo Lite Plus** (SM7750, Plus) | 🟡 개발 중 | 공개 설치판 준비 중 |

Duo Lite용 펌웨어를 Duo 또는 Plus에 설치하지 마세요. 기기마다 화면, 터치, 입력, 부트 및 전원 관리 설정이 다르므로 각 기종에 맞는 검증과 배포가 필요합니다. [기기별 개발 계획](docs/DUO-FAMILY.md)을 참고하세요.

## 현재 개발 상태

**2026년 12월 29일 기준 · Duo Lite 0.8.0.42 Beta 59**

- **듀얼 화면:** 상·하단 독립 출력, 화면 전환, 게임별 화면 및 설정 메뉴 개선을 진행하고 있습니다.
- **게임 및 에뮬레이터:** BananaFront·RetroArch 기반 코어와 독립 실행 에뮬레이터를 기기에 맞게 이식하고 있습니다. 베타 릴리즈에는 GBA DS, PPSSPP, Flycast, 새턴, PS2, EasyRPG, 3DS 관련 변경이 포함되어 있습니다. [Beta 25](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta25) · [Beta 37](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta37)
- **3DS 최적화:** 최근 베타에서는 시스템 OpenGL과 게임별 처리 경로를 개선했습니다. Beta 59는 Duo Lite 실기 일부 구간에서 처리량을 비교했지만 모든 게임의 정상 속도나 전체 설치·재부팅까지 검증한 것은 아닙니다. [측정 결과 및 한계](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta59)
- **한국어 및 공통 기능:** RG DS판의 한국어 인터페이스와 공통 메뉴·세이브 관리 방식을 유지하고, 기종별 호환성과 성능을 검증하면서 확장하는 것이 목표입니다.

아직 **시험판**입니다. 에뮬레이터별 성능, 그래픽, 소리, 절전·복귀 및 장시간 안정성은 계속 검증 중이며 지원 목록은 릴리즈마다 달라질 수 있습니다. 모든 기종·게임의 완전한 호환을 보장하지 않습니다.

## 지원 게임기와 에뮬레이터

[Duo Lite 0.8.0.42 Beta 59](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta59) 기준입니다. 공개 OTA의 실제 시스템 목록, 설치된 모듈과 실행 경로를 확인했습니다. **31개 ROM 폴더 경로, 21개 일반 Libretro 코어 및 14개 SA/게임 엔진**이 확인되었습니다. 코어와 SA 실행 파일은 모두 ARM64 ELF 형식입니다.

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

**사용 팁**

- 에뮬레이터가 여러 개면 **설정 → 기타 게임기 → 에뮬레이터** 또는 게임 목록의 **X** 메뉴에서 해당 기종에 제공되는 옵션을 선택할 수 있습니다.
- **DS:** 현재 표는 일반 DS 게임의 실행 경로 기준입니다. DSi 전용 게임·NAND 및 NanoDS는 지원 목록에 포함하지 않습니다.
- **3DS:** Peel은 독립 실행 경로로 연결되며 OpenGL·Vulkan용 내부 코어는 일반 RetroArch 코어 21개 집계에 포함하지 않았습니다.
- **PSP:** PPSSPP는 SA 전용입니다. **PC-98:** Kairo98 코어와 Kyuhachi X SA가 포함되며 NP2kai는 기본 포함 목록에 없습니다.
- 일부 시스템은 사용자가 준비한 BIOS 등이 필요합니다. **Ports** (`roms/ports`)의 PortMaster는 별도 설치·실행 환경이며, 모든 포트의 구동을 보장하지 않습니다.
- Duo/Plus는 개발 중이므로 이 목록을 해당 기기의 지원 목록으로 사용하지 마세요.

## 시작하기 (Duo Lite 전용)

**부팅 전제 조건:** 외장 microSD로 BananaOS Duo를 부팅하려면 기종에 맞는 ABL 작업이 사전에 완료되어 있어야 합니다. 이 문서에서는 ABL 작업 방법은 다루지 않습니다.

### 신규 설치

1. [Beta 25 풀 SD 이미지](https://github.com/dj5927/BananaLinux-Duo/releases/tag/duolite-sd-0.8.0.42-beta25)의 Assets에서 `banana-duolite-rgds-0.8.0.42-beta25.img.gz`와 체크섬 파일을 받으세요.
2. 기존 파일과 세이브를 백업하고 여분의 microSD를 사용하세요. **이미지를 기록하면 선택한 카드의 데이터가 지워집니다.** SHA-256 확인 후 릴리즈에 안내된 방식으로 외장 카드에 기록하세요.
3. 정확한 기종의 외장 SD 부팅 환경에서 부팅하고 최초 초기화가 끝날 때까지 기다리세요. 내부 Android 저장소나 부트로더를 덮어쓰지 마세요.
4. Beta 25 풀 이미지 자체의 실기 신규 부팅·후속 OTA 검증은 해당 릴리즈 설명에 명시된 범위까지만 완료됐습니다.

### 기존 설치 업데이트

- 현재 버전과 기종을 확인하고 시스템 업데이트 메뉴에서 베타 채널을 선택하세요.
- Beta 25에서 시작한다면 [Beta 37](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta37) 이후 [Beta 59](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.42-beta59)로 이어지는 지원 경로를 각 릴리즈 설명에서 확인하세요. Beta 59의 안내 대상은 Beta 37~52입니다.
- `.img.gz`는 신규 설치용, `.update.tar`는 기존 설치 업데이트용입니다. 소스 코드 ZIP은 펌웨어 이미지가 아닙니다. RG DS, 기존 Duo 포크 및 다른 Duo 기종의 업데이트 파일과 섞지 마세요.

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
