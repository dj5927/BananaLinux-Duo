# Lite 147 · 재부팅 후 시각 복원

145에서는 rcS가 데이터 마운트 후 duolite-clock restore를 호출하지만,
Wi-Fi의 두 시간 동기화 경로와 rcK는 hwclock -w만 호출했다.
RTC 기록이 불가능한 경우 /data/banana/clock-offset.json을 갱신할 수 없었다.
실기에서 발생한 모든 TLS 실패의 원인이 이 문제로 확인된 것은 아니다.

Wi-Fi 연결과 네트워크 진단에서 ntpd의 성공 직후 보정값을 기록한다.
해당 부팅에서 동기화한 경우에만 종료 때 다시 기록한다.
공용 시스템 파일과 RGDS는 수정하지 않고 Lite 오버레이에서만 적용한다.
RTC를 직접 덮어쓰지 않으며 기존 TLS 인증서 검증, 업데이트 서명과 버전 검사는 유지한다.

RTC 카운터가 유지되면 경과 초를 더해 복원하고 카운터가 없어지거나 초기화됐으면
마지막 저장 시각을 하한으로 쓴다. 현재 시각이 더 최신이면 뒤로 돌리지 않는다.
기존 JSON은 그대로 읽는다. 임시 파일에 쓰고 동기화한 후 교체해 쓰기 도중 오류 시
기존 값을 보존한다. RTC가 멈춘 동안의 실제 시간과 첫 동기화 이전의 정확한 시각은
오프라인으로 알 수 없다. 정확한 시각 복구에는 정상적인 네트워크 동기화가 필요하다.

## 검증

N은 이 폴더, CACHE는 비공개 루트 캐시의 절대 경로다. 기존 독립 빌드 작업 폴더와
145 자료가 필요하며 이미지 생성은 신규 출력에 한 번만 실행한다.

```bash
bash "$N/preflight.sh"
unshare -m --propagation private bash "$N/image.sh"
unshare -m --propagation private bash "$N/compare.sh"
python3 -B "$N/hooks.py" "$CACHE/root-Clock147.squashfs"
bash "$N/../front-ota/transport130/ota.sh" --installed-145
```

호스트 및 설치본 ARM64 Python에서 RTC 경과·누락·초기화, 손상된 JSON과
쓰기 중단을 모의 시험했다. 설치된 셸의 NTP 성공·실패 및 종료 조건도 모의 시험했다.
실제 시스템 시각은 변경하지 않았다. Lite 145 → 147 로컬 OTA에서 자동 재개, 서명 거부,
쓰기 중단과 재시도, 커널과 DTB 보존, A → B → A 복귀를 확인했다.

## 시험 이미지 SHA-256

```text
868dc4d08469f9f2365a1907c1d380e9cdc5db216d01636da7db76560863c5a9  DuoLite-Front-Clock147-PRIVATE-UNTESTED.img
6e67f68923a89292d93b1a7a965f99991464afbd5ecc933957582e9f991d88a1  DuoLite-Front-Clock147-PRIVATE-UNTESTED.img.gz
```
