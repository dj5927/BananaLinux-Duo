# BananaOS Duo 기여 방법 / Contributing to BananaOS Duo

**한국어 · English** · [프로젝트 소개 / Project overview](README.md)

## 한국어

### 문제 제보 및 개선 제안

[Duo 저장소 Issues](https://github.com/dj5927/BananaLinux-Duo/issues)에 다음 내용을 남겨주세요.

- 기기: Duo Lite, Duo 또는 Duo Lite Plus
- 설치 버전과 업데이트 경로, 문제가 발생한 에뮬레이터와 게임 종류
- 재현 순서, 기대 동작과 실제 동작, 관련 로그
- 실제 기기에서 확인한 범위와 PC 또는 에뮬레이션 환경에서 확인한 범위를 구분

공개 이슈에는 개인 정보, 인증 정보, ROM·BIOS, 세이브, 비공개 기기 로그 전체를 올리지 마세요. 가능한 경우 내용이 정리된 최소 로그만 첨부해주세요.

### 개발

- [Duo Lite 이식 설계](docs/DUOLITE-PORTING.md)와 [기기별 지원 계획](docs/DUO-FAMILY.md)을 먼저 확인하세요.
- 현재 `main`은 공개용 소스 미리보기입니다. [공개 소스 빌드 문서](docs/DUOLITE-PUBLIC-SOURCE-CANDIDATE.md)에 정의된 범위만 해당합니다. 이 브랜치에서 일반 이미지·OTA 빌드가 가능하다고 가정하지 마세요.
- 공통 메뉴·세이브·런처 논리는 공유하고 하드웨어별 변경은 기종 조건으로 분리하세요. 원본 소스의 커밋, 경로 및 라이선스를 기록하고 기존 고지를 보존하세요.
- 작은 범위의 변경 단위로 커밋 및 PR을 작성하고, 변경 이유와 재현을 막는 시험 결과를 포함하세요. 실제 기기 검증 한계도 적어주세요.
- 번역은 `ui/assets/lang/<code>.tsv`의 기존 영문과 자리표시자를 유지해 수정합니다. 기존 코드 형식은 `.editorconfig`를 참고하세요.
- 외장 SD만 대상으로 작업하고, 내부 Android/eMMC/부트로더/EFS를 변경하는 작업이나 기종을 교차하는 OTA는 포함하지 마세요. 빌드·배포 검증 절차는 유지합니다.

공통 BananaOS의 개발 방식은 [원본 프로젝트 기여 문서](https://github.com/Bananalinux/BananaLinux/blob/main/CONTRIBUTING.md)를 참고하되, RG DS 이미지 빌드 명령을 Duo 공개 소스에 그대로 적용하지 마세요.

## English

### Reports and proposals

Open an [issue in the Duo repository](https://github.com/dj5927/BananaLinux-Duo/issues) with the model (Duo Lite, Duo or Duo Lite Plus), firmware version and update path, relevant emulator, steps to reproduce, expected/observed behavior and minimal relevant logs. Distinguish physical device testing from host or emulated testing. Do not post private data, credentials, ROMs, BIOS files, saves or full private device logs.

### Development

- Read the [Duo Lite port design](docs/DUOLITE-PORTING.md) and [device support plan](docs/DUO-FAMILY.md).
- The current `main` is a public source preview, limited to the [documented source build profile](docs/DUOLITE-PUBLIC-SOURCE-CANDIDATE.md). It is not an ordinary flashable-image or OTA build entry point.
- Share common menu, save and launcher logic; isolate hardware-specific changes behind appropriate board conditions. Record donor commit, path and license and preserve the original notices.
- Keep commits and pull requests focused. Explain the change, provide a regression check and state physical test limitations.
- For translation changes in `ui/assets/lang/<code>.tsv`, preserve the English keys and placeholders. Follow `.editorconfig`.
- Work on external SD only. Do not introduce internal Android/eMMC/bootloader/EFS changes or cross-model OTA updates. Preserve existing build and release validation.

For general BananaOS conventions, refer to [upstream contribution guidelines](https://github.com/Bananalinux/BananaLinux/blob/main/CONTRIBUTING.md), but do not assume its RG DS image build commands apply to this Duo source preview.

## 라이선스 / License

Contributions must retain the applicable existing license and original attribution. The project's [MIT license](LICENSE) does not override other components' licenses; see [THIRD_PARTY.md](THIRD_PARTY.md).
