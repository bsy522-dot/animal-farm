@echo off
REM ============================================================
REM 동물농장 자산 빌드 마스터 (1클릭 실행)
REM ------------------------------------------------------------
REM build_assets.py 호출. 인자는 그대로 전달.
REM
REM 사용:
REM   build_assets.bat                       전체 단계 실행
REM   build_assets.bat --only comfyui        ComfyUI 단계만
REM   build_assets.bat --skip-blender        Blender 건너뛰기
REM   build_assets.bat --comfyui-host 127.0.0.1:8188
REM ============================================================
chcp 65001 > nul
setlocal

set "SCRIPT_DIR=%~dp0"
set "BUILD_PY=%SCRIPT_DIR%build_assets.py"

if not exist "%BUILD_PY%" (
    echo [ERROR] build_assets.py 없음: %BUILD_PY%
    pause
    exit /b 1
)

REM Python 존재 확인 (py 런처 우선, 없으면 python)
where py >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set "PY=py -3"
) else (
    where python >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Python을 PATH에서 찾을 수 없음.
        echo         https://www.python.org/downloads/ 에서 설치 후 재시도.
        pause
        exit /b 2
    )
    set "PY=python"
)

echo ============================================================
echo  동물농장 자산 빌드
echo ============================================================
echo.

%PY% "%BUILD_PY%" %*
set "RC=%ERRORLEVEL%"

echo.
if %RC% EQU 0 (
    echo [DONE] 빌드 종료. 종료 코드 0
) else (
    echo [FAIL] 빌드 실패. 종료 코드 %RC%
)

REM 더블클릭으로 실행 시 창이 즉시 닫히지 않게 pause.
REM 인자 있는 호출은 자동화 가능성이 높으므로 pause 생략.
if "%~1"=="" pause

endlocal & exit /b %RC%
