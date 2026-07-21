# Rover kinematic model 프로젝트 관리 기준

- 기준일: 2026-07-21
- 기능 단위: `rover_kinematic_model`
- 회사 배포 대상: `gole_rover`, `gole_plant`
- 실험 기록 대상: `rover_test_harness`

## 하나의 프로젝트로 보는 저장소

`rover_kinematic_model`은 아래 세 Git 저장소에 걸친 하나의 기능이다. 저장소는 서로 독립적이므로 커밋이나 브랜치를 직접 합치지는 않지만, 같은 브랜치 이름과 문서로 함께 추적한다.

| 역할 | 저장소 | 작업 브랜치 | 회사 `develop` 병합 |
| --- | --- | --- | --- |
| 운동학 모델 및 모드별 submodel | `/home/soojik/gole_ws/src/gole_rover` | `feature/rover_kinematic_model` | 검증 통과한 제품 코드만 병합 |
| MPC/local planner 연동 | `/home/soojik/gole_ws/src/gole_plant` | `feature/rover_kinematic_model` | 검증 통과한 제품 코드만 병합 |
| Isaac/Isaac Lab 검증 하네스와 결과 | `/home/soojik/isaacsim/rover_test_harness` | `feature/rover_kinematic_model` | 회사 저장소에는 병합하지 않음 |

## 브랜치 운영 원칙

- 직진, 정지, 회전, S자 등 검증 시나리오별로 feature 브랜치를 새로 만들지 않는다.
- 현재 모델을 검증하고 조정하는 동안 세 저장소 모두 `feature/rover_kinematic_model`을 사용한다.
- 모델과 무관한 독립 기능이 생기거나 별도 검토·배포가 필요할 때만 새 feature 브랜치를 만든다.
- 일시적인 위험 실험은 필요할 때만 `experiment/<주제>`로 분리하고, 결과를 현재 프로젝트 문서에 남긴 뒤 폐기 또는 보관한다.
- 저장소별 커밋은 독립적으로 유지하되, 커밋 메시지와 검증 문서에서 관련 저장소와 후보 profile을 명시한다.

## 회사 `develop` 병합 경계

회사 `develop`은 동료가 함께 유지하는 검증 완료 제품 코드의 기준선이다.

포함 대상:

- 검증을 통과한 rover model 구현
- 제품 실행에 필요한 public header, build/export 설정
- 검증을 통과한 MPC/local planner 연동과 운영 설정
- 제품 코드의 회귀 방지를 위한 작고 안정적인 단위·통합 테스트
- 유지보수에 필요한 최소한의 설계 및 사용 문서

제외 대상:

- Isaac/Isaac Lab 대량 실행 하네스
- 일회성 sweep, probe, debug, 시각화 스크립트
- 원시 run 결과, GPU 로그, 중간 후보 설정
- 실패한 실험과 개인 분석 노트
- 실제 제품 실행에 필요하지 않은 실험용 asset

검증이 끝났다고 feature 브랜치를 그대로 기계적으로 병합하지 않는다. `develop` 반영 전 각 회사 저장소에서 diff를 검토해 제품에 필요한 커밋만 정리한다. 필요하면 검증된 커밋을 새 통합 브랜치에 cherry-pick하거나 feature 브랜치를 interactive rebase/squash한 뒤 PR을 만든다. 이 정리 작업은 원격 공유 여부와 동료 작업 상태를 확인한 다음 수행한다.

## 검증 및 병합 순서

1. `gole_rover`에서 후보 model 구현을 고정한다.
2. `gole_plant`에서 같은 후보를 MPC/local planner에 연결한다.
3. `rover_test_harness`에서 Isaac Lab screening과 Isaac Sim full-stack 검증을 수행한다.
4. 실패하면 해당 제품 저장소에서 수정하고 후보 버전과 재검증 결과를 문서에 기록한다.
5. 시뮬레이션 게이트를 통과하면 실제 로봇 안전 단계 검증을 수행한다.
6. 최종 통과한 제품 코드만 `gole_rover`와 `gole_plant`의 회사 `develop` PR 대상으로 정리한다.
7. 하네스와 전체 실험 이력은 개인 GitHub 저장소에 별도로 보존한다.

## 개인 GitHub 보존 정책

`rover_test_harness`는 개인 저장소 `git@github.com:soojikwon/rover_modeling.git`을 `origin`으로 사용한다. HTTPS 인증정보는 서버에 없으므로 기존 개인 GitHub SSH 키를 사용한다.

- 원격 `develop`: 하네스의 안정 기준선
- 원격 `feature/rover_kinematic_model`: 현재 모델 검증 및 실험 기록
- 회사 `gole_rover`/`gole_plant` remote와 개인 하네스 remote는 서로 독립적으로 유지

개인 GitHub에 보존할 대상:

- 재현 가능한 harness source와 config
- 검증 계획, 진행상황, 최종 판정 문서
- 결과를 다시 만들 수 있는 명령과 환경 정보
- 용량이 작은 요약 JSON/Markdown 및 대표 그래프

기본적으로 올리지 않을 대상:

- 대용량 원시 `runs/` 전체
- Isaac cache, build/install/log 디렉터리
- 회사 비밀정보, 인증정보, 개인 경로에 종속된 파일
- 회사 코드 자체를 복제한 파일 또는 재배포 권한이 불명확한 asset

개인 원격을 연결하기 전 `.gitignore`, 라이선스, 회사 코드·asset 포함 여부와 저장소 공개 범위를 반드시 검토한다. 공개 가능 여부가 불명확하면 private 저장소를 기본값으로 사용한다.

## 현재 연결 상태

- `gole_rover`: `feature/rover_kinematic_model`, 로컬 작업 존재
- `gole_plant`: `feature/rover_kinematic_model`, 로컬 작업 및 미커밋 수정 존재
- `rover_test_harness`: `feature/rover_kinematic_model`, 개인 `origin`을 추적하며 Isaac 검증 진행 중
- 회사 제품 저장소와 개인 하네스 저장소의 Git history는 독립적으로 유지한다.

## 검증 장치 운영

- 이 프로젝트의 Isaac/Isaac Lab 검증은 GPU 0을 기본 장치로 사용한다.
- 실행 명령에 `CUDA_VISIBLE_DEVICES=0`을 명시한다.
- 실행 전 `nvidia-smi`로 다른 사용자의 프로세스와 여유 메모리를 확인한다.
- 다른 사용자의 프로세스를 종료하거나 변경하지 않고, 별도 ROS domain과 run directory를 사용한다.
