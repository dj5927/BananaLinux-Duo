# 라이트용 GitHub OTA 목록 사전 검사

index96.py는 이미 내려받은 GitHub 릴리스 정보와 첨부 파일을 읽어 새 목록 후보를 만든다.
공개 피드에 직접 쓰거나 저장 장치에 설치하지 않는다. 현재 라이트 전용이다.

- policy는 검증한 라이트의 usr/libexec/banana 사본이다. 그 안의 파이썬 모듈을 실행한다.
- previous는 기존 ota/duolite/releases.json이다. api는 이번 GitHub 릴리스 객체 한 개가 든 JSON 배열이다.
- assets는 같은 릴리스에서 받은 업데이트 tar, SHA256SUMS-duolite-rgds.txt, tar 이름에 .release-manifest.json과 .release-manifest.sig를 각각 붙인 파일을 담은 경로다.
- key는 공개키 파일이다. pin과 firmware-policy는 설치된 시스템에 고정한 공개키 지문과 펌웨어 정책 해시다. current는 설치된 버전이다.
- output은 존재하지 않는 임시 파일 경로로 지정한다.

각 항목은 같은 이름의 --옵션으로 넘긴다. 예를 들어 previous는 --previous로 지정한다.
검증할 목록은 새 버전이 기존 항목보다 높아야 한다. 서명, 설치 가능 출발 버전, 보드, 정책, 체크섬, 내부 파일과 tar 검사를 통과한 뒤에만 새 파일을 생성한다.
동일 기기의 GitHub 전체 자산 정보와 RGDS 간략 목록이 같은 선택을 반환하는지도 확인한다.
기존 항목의 원격 파일까지 다시 내려받아 검증하는 기능은 없다.

검증 명령은 python3 -B test-index96.py QA경로 이다. 기존 direct 시험 묶음과 임시 키, 합성 루트를 사용한다.
이 시험 결과로 공개 채널을 활성화하거나 전원 차단 복구를 보장할 수 없다.
