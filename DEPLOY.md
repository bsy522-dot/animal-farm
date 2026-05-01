# 동물농장 - GitHub Pages 배포 가이드

## 개요

`main` 브랜치에 push만 하면 GitHub Actions(`.github/workflows/deploy.yml`)가
자동으로 `gh-pages` 브랜치에 정적 사이트를 publish 한다.

- 배포 URL: **https://bsy522-dot.github.io/animal-farm/**
- 배포 진입점: `https://bsy522-dot.github.io/animal-farm/animal-farm.html`
- PWA manifest: `manifest.json` (기존 파일 그대로 사용)

---

## 1. 사전 준비 (1회)

```bash
# GitHub CLI 로그인 (브라우저 열림)
gh auth login

# 정상 인증 확인
gh auth status
```

---

## 2. 저장소 생성 (1회)

```bash
cd "D:/AI/04_게임/동물농장"

# public 저장소 생성 (이미 있으면 skip)
gh repo create bsy522-dot/animal-farm --public --source . --remote origin --push=false
```

`gh repo create` 가 실패하면 (이미 존재 등) 수동으로 remote만 추가:

```bash
git remote add origin https://github.com/bsy522-dot/animal-farm.git
```

---

## 3. 첫 push

```bash
cd "D:/AI/04_게임/동물농장"

git init
git branch -M main

# 빌드 산출물/백업 제외
cat > .gitignore <<'EOF'
__pycache__/
*.pyc
*.backup
*.backup2
*.backup3
_site/
node_modules/
twa/.bubblewrap/
twa/app-release-signed.aab
twa/app-release-signed.apk
*.keystore
*.jks
EOF

git add .
git commit -m "chore: initial commit (animal-farm tycoon)"
git push -u origin main
```

push되면 GitHub Actions가 자동 실행된다 → `Actions` 탭에서 진행 확인.

---

## 4. GitHub Pages 활성화 (1회)

브라우저에서:

1. https://github.com/bsy522-dot/animal-farm/settings/pages 접속
2. **Build and deployment**
   - Source: `Deploy from a branch`
   - Branch: `gh-pages` / `/(root)`
3. **Save**

또는 CLI로:

```bash
gh api -X PUT "repos/bsy522-dot/animal-farm/pages" \
  -f "source[branch]=gh-pages" \
  -f "source[path]=/"
```

배포는 `gh-pages` 브랜치가 처음 생성된 직후(Actions 1회 성공 후)부터 가능하다.

---

## 5. 배포 확인

- Actions 그린 체크 후 1~3분 대기
- https://bsy522-dot.github.io/animal-farm/ 접속
- 모바일에서 "홈 화면에 추가" → PWA 설치 동작 확인

---

## 6. 문제 해결

| 증상 | 원인 / 조치 |
|------|------|
| 404 on root | `index.html` 존재 확인 (이미 있음). gh-pages 브랜치에 publish 됐는지 Actions 로그 확인 |
| 한글 파일명 깨짐 | git에 `core.quotepath false` 설정: `git config --global core.quotepath false` |
| Actions 실패 (build_assets) | 가벼운 모드(`--skip-blender --skip-video`)에도 Pillow 부재로 실패할 수 있음 → workflow `|| true` 처리되어 있어 자산 없이도 배포는 계속됨 |
| Pages가 README.md만 보여줌 | Source가 `main /docs` 로 잘못 설정. `gh-pages /(root)` 로 변경 |

---

## 7. 로컬 확인

```bash
# 정적 파일 서버
cd "D:/AI/04_게임/동물농장"
python -m http.server 8000
# 브라우저: http://localhost:8000/animal-farm.html
```
