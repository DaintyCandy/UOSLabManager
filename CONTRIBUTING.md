# UOSLabManager 개발 가이드

## 작업 시작

[설치 안내](README.md#설치-및-실행)에 따라 저장소마다 Python 3.12 가상환경을 만듭니다. Windows에서 VS Code를 사용할 때는 **Python: Select Interpreter**에서 프로젝트의 `.venv\Scripts\python.exe`를 선택합니다.

먼저 `git status --short --branch`로 기존 작업을 확인합니다. 작업 트리가 깨끗하면 최신 `origin/main`에서 작업별 브랜치를 만듭니다.

```powershell
git fetch origin
git switch --no-track -c feat/measurement-export origin/main
```

진행 중인 변경이 있다면 별도 작업 폴더를 사용할 수 있습니다. 예를 들어 `git worktree add --no-track -b fix/camera-preview ../UOSLabManager-camera origin/main`은 기존 파일과 브랜치를 그대로 유지합니다. 새 폴더에는 기존 가상환경과 Git이 무시한 플러그인이 복사되지 않습니다.

## 장비 없이 검증

저장소 루트에서 실행합니다. 아래 환경 변수 변경은 현재 PowerShell 세션에만 적용됩니다. 앱을 실행할 때는 새 터미널을 사용하세요.

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
$env:PYTHONUTF8 = "1"
$env:UOSLAB_PLUGIN_DIR = $null
$env:UOSLAB_USER_PLUGIN_DIR = $null
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import main"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

- 공통 테스트는 저장소의 Lake Shore 331, GPD-3303S, Line Profile 예제로 실행됩니다.
- CTvideo, ZUP, Keithley, MBE1, Heating Control 등 로컬 플러그인 폴더가 있으면 관련 검사도 실행됩니다. 해당 폴더가 없으면 전용 테스트는 `skipped`로 표시되고 공통 테스트는 계속 실행됩니다. 폴더가 있는데 모듈을 불러오지 못하면 오류로 처리합니다.
- 특정 테스트만 확인하려면 `.\.venv\Scripts\python.exe -m unittest tests.test_sequence_engine -v`를 사용합니다.
- `scripts/probe_gpd3303s.py`와 `scripts/verify_gpd3303s_output.py`는 실제 장비용이므로 자동 검사에서 직접 실행하지 않습니다.

## 변경 검토와 PR

1. `git status --short`와 `git diff`로 변경 목록을 확인합니다. 실험 데이터, 녹화 파일, 인증 정보, 연구실 전용 플러그인은 제외합니다.
2. `git add -p`로 관련 변경만 고르고 새 파일은 `git add -- 경로`로 명시합니다. `git diff --cached --check`와 `git diff --cached`로 커밋 내용을 확인합니다.
3. 작업 단위로 커밋하고 `git push -u origin HEAD` 후 `main`을 대상으로 PR을 만듭니다. 변경 목적, 실행한 테스트, 실제 장비 확인 여부를 적습니다.

[Windows tests](.github/workflows/tests.yml)는 PR과 `main` 푸시에서 실행되며 수동 실행도 지원합니다. GitHub에서는 저장소에 포함된 파일만 검증하므로 로컬 장비별 테스트 결과는 별도로 남깁니다.

## 의존성 갱신

`requirements.txt`는 직접 의존성 목록이고 `requirements-win.lock`은 Windows x64, Python 3.12에서 확인한 하위 의존성까지 포함합니다. 패키지를 바꿀 때는 두 파일을 함께 검토합니다. 고정 버전 갱신에만 `uv`가 필요합니다.

```powershell
uv pip compile requirements.txt --python .venv/Scripts/python.exe --python-version 3.12 --no-header --no-annotate --output-file requirements-win.lock
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-win.lock -r requirements.txt
```

갱신 후 위의 검증 절차를 다시 실행합니다. Qt DLL 오류가 나면 `.\.venv\Scripts\python.exe -c "import sys; print(sys.executable); import main"`으로 실제 인터프리터와 Qt 로딩을 먼저 확인합니다.
