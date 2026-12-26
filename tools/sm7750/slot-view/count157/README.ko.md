# 공용판 157 · OpenABL 부팅 횟수와 복귀 순서

기존 146 ESP 복사본과 trial156의 146 A·155 B 조합을 사용한다.
OpenABL [ae7dad0](https://github.com/OpenHandheldCollective/OpenABL/tree/ae7dad0eec1cbd568f270e95b6ce401527e868c9)의
Core/Bls.c, Core/BootEntry.c, Base 및 Host 메모리 처리 코드를 호스트와 ARM64로 빌드한다.
실기 펌웨어 버전은 확인하지 않았다. 기존 SD와 부팅 파일에는 쓰지 않는다.

## 확인한 순서

기본 항목을 banana-trial156-b.conf로 지정하고 FAT에 +1-0.conf를 두면
원본 파서가 횟수를 분리하고 +0-1.conf를 다음 이름으로 계산한다.
정상 기록을 모의하려고 mren으로 이름을 바꾼 후 다시 스캔했다.
기존 구성에서는 복구 항목이 먼저 선택됐다. 기존 A를 그대로 가리키는
banana-stable-a.conf에 sort-key를 주면 소진 후 이 항목이 선택됐다.
호스트와 QEMU에서 정방향·역방향 파일 목록을 비교했다.

[Booter.c](https://github.com/OpenHandheldCollective/OpenABL/blob/ae7dad0eec1cbd568f270e95b6ce401527e868c9/Boot/Booter.c#L541-L583)는 이름 변경에 실패해도 부팅한다.
파일명이 그대로면 다음 스캔에서 B가 다시 선택된다. 이 시험은 자동 복귀 보장이 아니다.
실제 펌웨어의 파일 쓰기, 전원 중단, BLI 변수, 부팅 완료 인증과 온라인 OTA는 미검증이다.
evidence.py는 모의 기록 비교 전용이다. 이전 부팅 ID, 잘못된 모델과 슬롯,
이름 변경 기록 누락, 메뉴·데이터 준비 누락, 이미지 해시 불일치를 구분한다.
실기에서 성공을 확정하거나 업데이트를 허용하는 기능은 없다.

## 재현

기존 WSL 빌드 작업 폴더에서 R은 이 폴더의 절대 경로다.
아래 압축 파일은 상류 원본 그대로 사용하며 SHA-256을 대조한다.

~~~bash
curl -fsSL https://codeload.github.com/OpenHandheldCollective/OpenABL/tar.gz/ae7dad0eec1cbd568f270e95b6ce401527e868c9 -o openabl.tar.gz
bash "$R/check.sh" openabl.tar.gz
~~~
