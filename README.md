# BananaOS Duo

**한국어** · [English](README.en.md) · [설치와 업데이트](#설치와-업데이트) · [에뮬레이터](#에뮬레이터) · [RPG Maker와 게임 엔진](#rpg-maker와-게임-엔진) · [저장소와 로그](#저장소와-로그) · [문제 제보](https://github.com/dj5927/BananaLinux-Duo/issues)

BananaOS Duo는 [BananaOS RG DS 한국어판](https://github.com/dj5927/BananaLinux)을 기반으로 만든 듀얼 화면 휴대용 게임기용 커뮤니티 리눅스 펌웨어입니다. 상단에서 게임을 실행하고 하단에서 게임별 설정과 메뉴를 조작할 수 있습니다. Retroid 공식 펌웨어가 아닙니다.

> [!IMPORTANT]
> **현재 정식판은 Retroid Pocket Duo Lite (SM6125) 전용입니다.** Duo 기본형과 Duo Lite Plus (SM7750)는 개발 중입니다. 두 기종과 RG DS에는 이 파일을 설치하지 마세요.

| 현재 상태 | 필요한 작업 |
| --- | --- |
| 처음 설치 | [0.8.0.50 전체 SD 이미지](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.0.50/banana-duolite-rgds-0.8.0.50.img.gz)로 부팅한 뒤 **0.8.3.12로 한 번 업데이트** |
| 정식 0.8.0.50~0.8.0.53, 0.8.3.1~0.8.3.11 또는 0.8.0.42 베타 89 | **시스템 업데이트**에서 [정식 0.8.3.12](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.12) 설치 |
| 0.8.0.42 베타 74~88 | [0.8.0.50 수동 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.50) 후 0.8.3.12로 업데이트 |

## 설치와 업데이트

### 처음 설치하는 경우

외장 microSD 부팅을 지원하는 **듀오 라이트용 ABL**이 먼저 준비돼 있어야 합니다. [첫 정식판 설치 안내](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.50)에서 이미지와 검증값을 함께 받을 수 있습니다.

1. ROM, BIOS, 세이브를 백업하고 여분의 microSD를 준비하세요. **이미지를 기록하면 선택한 카드의 기존 데이터가 지워집니다.**
2. `.img.gz` 파일을 [SHA-256 목록](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.0.50/SHA256SUMS.txt)과 대조하고 한 번 압축을 푸세요. 이미지 기록 도구에서 대상이 외장 microSD인지 확인한 뒤 `.img`를 기록하세요.
3. SD로 부팅하고 초기화가 끝날 때까지 전원을 유지하세요. 첫 설치 시 A와 B 슬롯 모두 0.8.0.50입니다.
4. Wi-Fi와 전원을 연결하고 **설정 → 시스템 → 시스템 업데이트**에서 **0.8.3.12**을 설치하세요. 재부팅한 뒤 버전을 확인하세요.

### 이미 사용 중인 경우

자료를 백업하고 전원을 연결한 뒤 시스템 업데이트를 실행하세요. 시험판 표시를 꺼도 정식판을 받을 수 있습니다. 업데이트에는 SD 재기록이나 내장 재설치가 필요 없습니다. 다른 슬롯에 이전 버전이 남아 있으면 그 버전으로 복원할 수 있습니다.

<details>
<summary>수동 업데이트와 내장 설치 주의사항</summary>

- [정식 0.8.3.12](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.12)에서 `.update.tar`와 같은 이름 뒤에 `.release-manifest.json`, `.release-manifest.sig`가 붙은 파일까지 세 개를 받으세요. [TAR 검증값](https://github.com/dj5927/BananaLinux-Duo/releases/download/v0.8.3.12/SHA256SUMS-duolite-rgds.txt)을 확인하세요.
- 세 파일을 이름과 압축 상태 그대로 `/data/banana/updates/`에 넣고 시스템 업데이트에서 선택하세요. 베타 74~88에서는 먼저 0.8.0.50의 세 파일을 사용하세요. 그보다 오래된 버전은 직접 업데이트할 수 없습니다.
- 내장 설치는 SD 부팅 후 설정에서 선택할 수 있습니다. 내장 파티션이 변경되며 **내장 재설치는 Android와 내장 BananaOS 데이터를 지울 수 있습니다.** 업데이트할 때는 시스템 업데이트를 사용하세요.

</details>

## 에뮬레이터

게임용 SD의 루트를 기준으로 한 경로입니다. 선택지가 여러 개면 **굵은 글씨**가 초기 기본값입니다. Libretro 코어는 BananaFront 또는 RetroArch에서 실행하며, 독립 실행형(SA)은 별도 프로그램으로 열립니다. **†** 표시는 라이트 전용 시험 실행기입니다. 확장자는 대표 예시입니다. 일부 기종은 별도 BIOS가 필요하며 호환성과 성능은 게임마다 다릅니다.

- **기종별 기본값**은 설정 → 기타 게임기 → 에뮬레이터에서 변경하세요. **게임별 설정**을 열려면 목록에서 게임을 선택하고 **X**를 누르세요. 게임별 값이 우선하며 다음 실행부터 적용됩니다.
- **PS1**은 PlayStation에서 **X → 구동 → 에뮬레이터**를 열어 **DuckStation SA**를 기본으로 선택할 수 있습니다. 게임별 선택이 우선합니다. 이 버전의 DuckStation SA는 CHD, CUE, PBP를 지원합니다. M3U에는 다른 코어를 선택하세요.
- **PS2**는 ARMSX2로 시작합니다. 2wist를 쓰려면 **PlayStation 2 → 기본 에뮬레이터 및 구동 설정**에서 **2wist**를 선택하세요. 두 실행기는 메모리 카드와 상태 저장을 따로 관리합니다. **화면 → ARMSX2 · FPS 표시**는 2wist와 별도로 설정합니다.
- **DS**에서 SuperDrastic을 선택하려면 호환되는 일반 DS 게임을 압축 해제한 `.nds` 파일로 넣으세요. DSi 전용 게임과 NAND는 이 목록의 지원 범위에 포함되지 않습니다.
- **3DS**는 Peel 3DS로 실행합니다. 목록에서 **X**를 눌러 CIA 콘텐츠와 모드를 관리할 수 있습니다. 그래픽 기본값은 **Vulkan과 Gamma 27**입니다. 게임별 선택이 전역 설정보다 우선하며 저장한 값은 유지됩니다. 게임 중 **F → 그래픽 → 고급 설정**에서 좌우 버튼, A 또는 터치로 값을 바꾸고 게임을 다시 시작하세요. Y로 선택한 항목의 개별 설정을 해제할 수 있습니다. OpenGL ES 드라이버는 Vulkan 드라이버와 별개입니다.
- **그래픽 설정**은 기종 또는 게임에서 **X**를 눌러 엽니다. 백엔드를 고르면 아래에 호환되는 드라이버만 표시됩니다. 게임별 설정이 우선하며 다음 실행부터 적용됩니다. ARMSX2와 피넛 네이티브는 Vulkan 고정으로 드라이버만 바꿀 수 있습니다.
- **Freedreno Gamma 27**은 Peel 3DS, 2wist, PPSSPP, DuckStation, Flycast, Yaba Sanshiro와 OpenGL 포트에서 선택할 수 있습니다. **OpenGL 또는 OpenGL ES → 드라이버 → Freedreno Gamma 27**을 선택한 뒤 게임을 다시 실행하세요. 게임마다 결과가 다를 수 있습니다. 기존 드라이버로 돌아가려면 **Freedreno**를 선택하세요.
- **포트**는 **X → 화면**에서 게임이 사용하는 API에 맞춰 드라이버를 고르세요. OpenGL 게임을 Vulkan으로 실행하려면 **OpenGL (Zink)**를 선택하세요. PortMaster 자체는 Freedreno를 사용합니다.
- **2wist 0.1.9**는 네이티브 Vulkan과 Gamma 610 · 27이 기본입니다. Freedreno는 **화면 → 2wist · 그래픽 백엔드 → OpenGL**에서 선택하세요. 기존 Zink 설정도 유지됩니다. 드라이버를 바꾼 뒤 처음에는 셰이더를 컴파일하면서 잠시 끊길 수 있습니다.
- **FBNeo**는 게임 제목 17,484개를 내장합니다. **직접 지정한 이름 → gamelist.xml의 게임 제목 → 내장 DB → 파일명** 순으로 표시합니다. 롬 파일명은 그대로 두세요.

### Nintendo

| 기종 | 게임 폴더 | Libretro 코어 | 독립 실행형 (SA) | 확장자 예시 |
| --- | --- | --- | --- | --- |
| Nintendo DS | `roms/nds` | — | **BananaDS 0.6.0** † · SuperDrastic † | `.nds` |
| Nintendo 3DS | `roms/3ds` | — | Peel 3DS 0.3.5 | `.3ds` `.cci` `.cxi` |
| Game Boy Advance | `roms/gba` | **gpSP** · mGBA | GBA DS † | `.gba` |
| Game Boy | `roms/gb` | **Gambatte** · mGBA | — | `.gb` |
| Game Boy Color | `roms/gbc` | **Gambatte** · mGBA | — | `.gbc` |
| Nintendo 64 | `roms/n64` | Mupen64Plus-Next | — | `.z64` `.n64` `.v64` |
| SNES / Super Famicom | `roms/snes` | Snes9x | — | `.sfc` `.smc` |
| NES / Famicom | `roms/nes` | **BananaNES** · FCEUmm | — | `.nes` |
| Game & Watch | `roms/gameandwatch` | — | MAME (Game & Watch) | `.zip` |

### PlayStation · SEGA · 아케이드

| 기종 | 게임 폴더 | Libretro 코어 | 독립 실행형 (SA) | 확장자 예시 |
| --- | --- | --- | --- | --- |
| PlayStation 2 | `roms/ps2` | — | **ARMSX2** † · 2wist | `.iso` `.chd` `.cso` |
| PSP | `roms/psp` | — | PPSSPP 2.0.2 † | `.iso` `.cso` `.chd` `.pbp` |
| PlayStation (PS1) | `roms/psx` | **PCSX ReARMed** · SwanStation | DuckStation † | `.chd` `.cue` `.pbp` `.m3u` |
| Dreamcast | `roms/dreamcast` | — | Flycast † | `.chd` `.gdi` `.cdi` `.cue` |
| Sega Saturn | `roms/saturn` | — | Yaba Sanshiro (Pirry) † | `.chd` `.cue` `.iso` `.m3u` |
| Mega Drive / Genesis | `roms/megadrive` | **PicoDrive** · Genesis Plus GX | — | `.md` `.bin` `.smd` `.zip` |
| Arcade (Neo Geo, CPS) | `roms/fbneo` | FinalBurn Neo (FBNeo) | — | `.zip` `.7z` |

### 기타 콘솔 · 휴대용 게임기

| 기종 | 게임 폴더 | Libretro 코어 | 독립 실행형 (SA) | 확장자 예시 |
| --- | --- | --- | --- | --- |
| PC Engine / TG-16 | `roms/pcengine` | Beetle PCE Fast | — | `.pce` |
| PC Engine CD | `roms/pcenginecd` | Beetle PCE Fast | — | `.cue` `.chd` `.m3u` |
| WonderSwan | `roms/wonderswan` | Beetle WonderSwan | — | `.ws` |
| WonderSwan Color | `roms/wonderswancolor` | Beetle WonderSwan | — | `.wsc` |
| Neo Geo Pocket | `roms/ngp` | Beetle NeoPop | — | `.ngp` |
| Neo Geo Pocket Color | `roms/ngpc` | Beetle NeoPop | — | `.ngc` `.ngpc` |

### 컴퓨터 · 판타지 콘솔

| 기종 | 게임 폴더 | Libretro 코어 | 독립 실행형 (SA) | 확장자 예시 |
| --- | --- | --- | --- | --- |
| NEC PC-98 | `roms/pc98` | **Kairo98** | Kyuhachi X † | `.hdi` `.nhd` `.fdi` `.d88` |
| MS-DOS | `roms/dos` | DOSBox Pure | — | `.dosz` `.zip` `.exe` `.conf` |
| MSX | `roms/msx` | blueMSX | — | `.rom` `.dsk` `.cas` |
| Commodore 64 | `roms/c64` | VICE x64sc | — | `.d64` `.tap` `.prg` |
| ZX Spectrum | `roms/zxspectrum` | Fuse | — | `.tap` `.tzx` `.z80` |
| PICO-8 | `roms/pico-8` | Fake-08 | — | `.p8` `.p8.png` |

## RPG Maker와 게임 엔진

RPG Maker 게임은 **게임별 폴더를 통째로** 복사하세요. 예를 들어 `roms/mkxp/게임 이름/Game.ini`처럼 넣으면 목록에서 게임을 찾을 수 있습니다. 실행 파일만 옮기면 그래픽과 음원 등 필요한 자료를 읽을 수 없습니다.

| 종류 | 게임 폴더 | 실행기 | 넣는 방법 |
| --- | --- | --- | --- |
| RPG Maker 2000 / 2003 | `roms/easyrpg` | EasyRPG Player | `RPG_RT.ldb`와 `RPG_RT.lmt`가 있는 폴더 |
| RPG Maker XP / VX / VX Ace | `roms/mkxp` | mkxp-z | `Game.ini` 또는 프로젝트 파일이 있는 폴더 |
| RPG Maker MV / MZ | `roms/mkxp` | PMJS | `index.html`, `data`, `js`를 원래 위치에 유지합니다. `www` 폴더가 있으면 그대로 복사하세요. |
| 어드벤처 게임 | `roms/scummvm` | ScummVM | 게임 데이터와 `.scummvm` 실행 항목 |
| Peanuts Native | `roms/peanuts` | Peanuts Native | 지원되는 게임의 `.nup` 원본 |
| 포트 게임 | `roms/ports` | Ports / PortMaster | `.sh` 실행 스크립트와 해당 게임의 데이터 폴더 |

- **MKXP 목록**에서 XP부터 MZ까지 한 번에 찾을 수 있습니다. 엔진은 폴더 내용을 보고 자동으로 선택합니다. 게임별 스크립트와 플러그인에 따라 호환성이 달라집니다.
- **Peanuts Native**는 게임별 프로필이 필요합니다. 첫 실행에서 변환이 필요하면 하단에 단계별 진행 상황이 표시됩니다. 전원을 연결하고 원본 외에 변환 결과와 임시 파일을 저장할 공간을 확보하세요. 원본 NUP는 자동으로 삭제되지 않습니다.
- **PortMaster**는 별도로 설치해 사용하는 포트 관리 도구입니다. 일부 게임은 사용자가 직접 준비한 데이터가 필요합니다.

## 저장소와 로그

| WinSCP / SFTP 경로 | 용도 |
| --- | --- |
| `/Internal` · `/SD` | 내장 저장소 · 외장 SD. SD 부팅 시 `/SD`는 현재 카드입니다. |
| `/roms2` · `/bios2` | 게임용 SD의 ROM · BIOS 폴더 |
| `/saves2` · `/states2` | 게임용 SD의 게임 내 세이브 · 에뮬레이터 상태 저장 |
| `/data/banana/logs/` | 기본 로그 `banana-ui.log`, `game.log` |
| `/run/sd2/banana/logs/` | 내장 부팅 시 연결된 게임용 SD의 로그 폴더 |

기존 `/data`와 `/roms` 경로는 유지됩니다. 내장 부팅 중 SD가 없으면 `/SD`에 안내만 표시됩니다. 0.8.0.51부터는 내장 부팅 중 SD를 연결하면 두 로그의 최근 기록을 파일당 최대 512 KiB까지 SD에 복사합니다. SD 사본을 지워도 다시 생성됩니다.

[오류를 제보할 때](https://github.com/dj5927/BananaLinux-Duo/issues)는 기기명, 버전, 부팅 방식, 게임과 실행기 이름, 재현 순서를 알려주세요. 관련 로그에서 개인정보와 계정 정보를 가린 뒤 첨부하세요. 게임 원본, BIOS, 세이브 파일은 공개하지 마세요.

## 정식판 변경 사항

- **[0.8.3.12 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.12)** — 슈퍼드라스틱에서 드래곤 퀘스트 IV의 모험의 서를 기록할 때 쓰는 저장 장치를 64KiB EEPROM으로 수정했습니다. 기존 파일 크기가 맞지 않으면 원본은 보존하고 별도 폴더를 사용합니다.
- **[0.8.3.11 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.11)** — BananaDS의 버튼 입력 지연을 줄이고 3배와 4배에서 두 화면을 더 빠르게 표시하도록 개선했습니다.
- **[0.8.3.10 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.10)** — BananaDS가 롬을 읽고 첫 화면을 표시하기 전에 종료되던 문제를 수정했습니다. 기존 배율과 세이브는 유지됩니다.
- **[0.8.3.9 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.9)** — OpenGL 및 OpenGL ES용 Freedreno Gamma 27을 추가했습니다. 전역과 게임별로 선택할 수 있습니다.
- **[0.8.3.8 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.8)** — 그래픽 백엔드와 드라이버 선택을 분리하고 FBNeo에 게임 제목 17,484개를 추가했습니다.
- **[0.8.3.7 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.7)** — 2wist 0.1.9에 네이티브 Vulkan을 추가하고 Gamma 27을 기본값으로 설정했습니다. ARMSX2 렌더링과 대기 처리를 개선하고 Peel 3DS에 Vulkan 4:3 Vert+와 스테이트 불러오기 수정을 반영했습니다.
- **[0.8.3.6 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.6)** — PS1 전역 설정에서 DuckStation SA를 선택하고 3DS 게임 중에 고급 설정을 바꿀 수 있습니다. 3DS 기본값을 Vulkan과 Gamma 27로 변경하고 ARMSX2에 FPS 표시를 추가했습니다. 내장 진동 세기를 약 30% 낮췄습니다.
- **[0.8.3.5 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.5)** — 3DS에서 게임 ID와 파일명에 따라 설정을 강제하던 동작을 제거했습니다. CPU 클럭, 셰이더, 프레임 건너뛰기 등을 게임마다 직접 선택할 수 있습니다.
- **[0.8.3.4 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.4)** — 2wist에서 Zink 드라이버를 선택하면 게임을 불러온 뒤 종료되던 문제를 수정했습니다. 그래픽 캐시도 드라이버별로 분리했습니다.
- **[0.8.3.3 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.3)** — 포트와 2wist에서 Vulkan 드라이버를 고를 수 있습니다. 3DS는 선택한 그래픽 API를 따릅니다. 배터리 종료 원인을 확인할 수 있도록 기기에 진단 기록을 남깁니다.
- **[0.8.3.2 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.2)** — BananaDS를 0.6.0으로 올리고 게임별 Vulkan 드라이버 선택을 추가했습니다. 화면이 어두워져도 로컬 메뉴 음향을 준비해 두며 배터리 잔량 앞의 물결표를 없앴습니다.
- **[0.8.3.1 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.3.1)** — 게임 시작 시 메뉴 메모리를 더 돌려주고, 하단 화면을 깨운 터치가 게임 메뉴를 누르는 문제를 수정했습니다. 3DS·드림캐스트 표지 검색, ZIP 읽기, 다운로드 이어받기, 블루투스 재연결과 SD 업데이트 검증을 개선했습니다.
- **[0.8.0.53 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.53)** — 3DS용 드래곤 퀘스트 XI 던전에서 이동할 때 하단 화면에 나타나던 세로줄을 수정했습니다. 젤다의 전설 신들의 트라이포스 2 한국어판은 대장간 대화와 풍향계 구간에서 끊김을 줄였습니다.
- **[0.8.0.52 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.52)** — 포트 게임에서 F키를 놓은 뒤 볼륨 버튼이 밝기를 바꾸던 문제와 피넛 네이티브에서 레조넌스의 Vulkan 셰이더 변환이 중단되던 문제를 수정했습니다. 같은 버전 오류가 났다면 기존 NUP와 변환 폴더를 유지한 채 업데이트 후 다시 실행하세요.
- **[0.8.0.51 · 업데이트](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.51)** — 피넛 변환 진행률과 배터리 전압 안내, 65°C 초과 시 팬 가속과 80°C부터 최대 속도, 약 165 Hz 진동, 게임용 SD의 기본 로그 사본 복구를 추가했습니다.
- **[0.8.0.50 · 첫 정식판](https://github.com/dj5927/BananaLinux-Duo/releases/tag/v0.8.0.50)** — Tube-AIO에서 하단 목록 탐색과 상단 영상 재생을 지원합니다. 한국어 음성이 있으면 우선 선택합니다. 3DS 셰이더 준비와 피넛 레조넌스 한국어판을 최적화하고, Genesis Plus GX에서 일부 Mega Drive 게임의 실행을 막던 검사를 수정했습니다. 코어별 세이브는 따로 관리합니다.

PC에서 이 업데이트에 포함된 DraStic 실행 파일로 시험용 DS 프로그램의 기록과 재실행 후 읽기를 확인했습니다. SD와 내장 저장소의 업데이트 및 복귀는 가상 환경에서 검증했습니다. 이번 변경은 실기와 한국어판 게임에서 확인하지 않았습니다.

## 개발 자료

`main`은 공개 소스 미리보기입니다. 현재 공개 빌드 설정만으로는 배포 이미지 전체를 재현할 수 없습니다. 위 목록은 듀오 라이트 정식판에 포함된 실행기와 설정을 기준으로 합니다. 변경 소스와 구성 요소별 고지는 각 릴리스 및 펌웨어의 `/usr/share/licenses/`에서 확인하세요.

- [Duo Lite 이식 설계](docs/DUOLITE-PORTING.md) · [기종별 개발 계획](docs/DUO-FAMILY.md)
- [공개 빌드 범위](docs/DUOLITE-PUBLIC-SOURCE-CANDIDATE.md) · [구성 요소와 라이선스](docs/PUBLIC-PREVIEW-COMPONENTS.md) · [기여 방법](CONTRIBUTING.md)

## 출처 및 라이선스

- [BananaLinux](https://github.com/Bananalinux/BananaLinux) — JorreFog 및 BananaOS 커뮤니티의 원본 프로젝트.
- [BananaOS RG DS 한국어판](https://github.com/dj5927/BananaLinux) — 공통 UI, 한글화 및 기능 이식의 기반.
- [ROCKNIX](https://github.com/ROCKNIX/distribution) / [ROCKNIXDS](https://github.com/JorreFog/ROCKNIXDS) — 기기 지원과 관련 소스·UI의 출처.
- [Armada](https://github.com/armada-os/armada) — SM7750 기종 지원 연구의 참고 프로젝트.
- [Peel 3DS](https://github.com/ievy3/Peel) 및 관련 에뮬레이터 프로젝트 — 각각의 원본 개발자와 기여자에게 감사드립니다.

BananaOS의 자체 MIT 적용 코드에는 원본 [MIT 라이선스](LICENSE)가 유지됩니다. Linux 커널, 에뮬레이터, 외부 라이브러리, 글꼴 및 이미지 등의 별도 라이선스와 저작권 표기는 [THIRD_PARTY.md](THIRD_PARTY.md)와 구성 요소별 원본 고지를 따릅니다. 일부 구성 요소에는 비상업적 이용 조건 등이 적용되며 모든 배포 파일에 일괄 MIT가 적용되는 것은 아닙니다. 게임 ROM, BIOS 등의 권리는 이 프로젝트가 부여하지 않습니다.
