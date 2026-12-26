# Lite 138차 PPSSPP·PS2 버튼 배열 전달

137차에서 두 실행기가 모두 gamecontrollerdb-duolite.txt를 고정 지정했다.
홈에서 Xbox를 선택한 다음에도 실행기에서 별도 파일을 선택하지 않았다.
홈 실행 시 내보낸 BANANA_FACE_LAYOUT은 설정을 바꾼 직후 이전 값일 수 있다.

게임 실행 때 /data/banana/settings.conf의 마지막 face_layout을 읽는다.
닌텐도와 Xbox는 기존 Lite 전용 파일을 선택하고 동일한 한 줄을 SDL3 사용자
매핑에도 등록한다. PPSSPP가 자체 DB를 나중에 등록하는 경우를 고려했다.
다른 GUID의 매핑은 유지한다. 개별 설정이면 환경을 변경하지 않는다.
PS2에서는 엔진 프로세스에만 적용한다. 하단 메뉴와 F 단축키는 기존대로 유지한다.

| 게임용 SDL 버튼 | 닌텐도 | Xbox |
| --- | --- | --- |
| A | b1 | b0 |
| B | b0 | b1 |
| X | b2 | b3 |
| Y | b3 | b2 |

기존 게임별 PPSSPP controls.ini 및 PS2 자체 설정 파일은 덮어쓰지 않는다.
사용자 지정 매핑이 최종 동작에 주는 영향과 실제 버튼 입력은 실기에서 확인해야 한다.
공용판의 패드 ID와 트리거 구성이 다르므로 Lite 전용 DB를 복사하지 않는다.
듀오의 트리거는 축 2·5, 플러스는 버튼 6·7이다.

## 재현

137차 Lite 개인 빌드 캐시와 독립 WSL 작업 폴더가 필요하다. P는 소스 루트다.
출력 경로가 비어 있을 때만 image 단계를 수행한다.

```bash
set -e
B="$P/tools/duo-sa/layout138"
for stage in check image installed;do
    unshare -m --propagation private bash "$B/$stage.sh"
done
```

## 검증

- 두 실행기의 실제 호출문을 추출해 설정 없음, Xbox, 개별, 중복 키, 잘못된 값의
  다섯 경우씩 확인했다. 오래된 환경값과 다른 GUID의 매핑도 함께 넣었다.
- 137차 기반 시험과 138차 설치본에서 ARM64 Python과 SDL3를 QEMU로 실행했다.
  반대 배열을 나중에 등록한 뒤에도 지정 배열이 유지됐다. 방향키, 트리거,
  스틱 및 가이드 버튼 필드도 대조했다. 물리 버튼 이벤트 시험은 포함하지 않는다.
- 138차 13,795개 항목을 비교했다. 두 실행기, 새 파이썬 모듈, 버전 및 식별 정보
  네 개만 변경됐다. PS2 하단 메뉴와 BananaFront 실행 파일은 137차와 같다.

## 실기 미검증 이미지 SHA-256

```
94d70bac1c89cdfeea6b7ab899003c2db52f61918d9d455052cff6af69b353dc  DuoLite-Front-Face138-PRIVATE-UNTESTED.img
2f8912a2f723649d77ba55289cdfa2ef042ecc71369f613c74e2776e7e0a3c38  DuoLite-Front-Face138-PRIVATE-UNTESTED.img.gz
```

## 오프라인 업데이트 검증

137차에 설치된 클라이언트로 138차 전송을 두 차례 중단한 뒤 자동 재개했다.
잘못된 서명과 재설치 거부, 임시 슬롯 쓰기 중단 및 재시도, 682,647,552바이트 대조,
부팅 UUID A → B → A를 확인했다. 임시 키와 모의 응답을 사용했다.
실제 GitHub OTA 배포와 SD 부팅은 수행하지 않았다.

```bash
bash "$P/tools/duolite/front-ota/transport130/ota.sh" --installed-137
```
