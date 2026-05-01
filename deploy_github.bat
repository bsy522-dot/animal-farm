@echo off
chcp 65001 >nul
cd /d "D:\AI\04_게임\동물농장"
echo ========================================
echo  동물농장 GitHub Pages 자동 배포
echo ========================================
echo.

REM 1. gh CLI 인증 확인
gh auth status >nul 2>&1
if errorlevel 1 (
  echo [1/5] GitHub 인증이 필요합니다.
  echo      브라우저가 열리면 로그인 후 다시 이 .bat을 실행하세요.
  gh auth login -h github.com -p https -w
  if errorlevel 1 (
    echo 인증 실패. 종료.
    pause
    exit /b 1
  )
)
echo [1/5] GitHub 인증 OK

REM 2. repo 생성 (이미 있으면 skip)
echo [2/5] 저장소 생성 또는 확인...
gh repo view bsy522-dot/animal-farm >nul 2>&1
if errorlevel 1 (
  gh repo create bsy522-dot/animal-farm --public --source=. --remote=origin --description "동물농장 타이쿤 - PWA 게임"
) else (
  echo      이미 존재함. remote 추가 시도...
  git remote add origin https://github.com/bsy522-dot/animal-farm.git 2>nul
)

REM 3. push
echo [3/5] main 브랜치 push...
git branch -M main
git push -u origin main --force

REM 4. Pages 활성화
echo [4/5] GitHub Pages 활성화...
gh api -X POST repos/bsy522-dot/animal-farm/pages -f "source[branch]=main" -f "source[path]=/" 2>nul || gh api -X PUT repos/bsy522-dot/animal-farm/pages -f "source[branch]=main" -f "source[path]=/"

REM 5. URL 출력
echo.
echo [5/5] 배포 완료!
echo.
echo ========================================
echo  사이트 주소: https://bsy522-dot.github.io/animal-farm/
echo  (1~2분 후 활성화됨)
echo ========================================
echo.
pause
