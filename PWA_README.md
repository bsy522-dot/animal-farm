# 동물농장 타이쿤 — PWA 가이드

브라우저 게임을 **홈 화면 설치 + 오프라인 실행** 가능한 PWA(Progressive Web App)로 변환했습니다.
ROI 분석: PWA = 1~2시간 (Plan 권고 채택, Godot 마이그레이션 45h 대비 압도적).

## 📁 추가/수정된 파일

| 파일 | 역할 |
| --- | --- |
| `manifest.json` | PWA 메타데이터 (이름, 색상, 아이콘, fullscreen/portrait) |
| `sw.js` | 서비스 워커 — cache-first, `animal-farm-v1` 캐시명, skipWaiting + clients.claim |
| `animal-farm.html` | `<head>` 매니페스트/메타태그 + `</body>` 직전 SW 등록 + `beforeinstallprompt` 핸들러 |
| `_assets/icons/ICON_README.md` | 192/512 아이콘 생성 가이드 + ComfyUI 프롬프트 |

원본 `animal-farm.html`의 게임 로직(canvas, 게임루프, 저장)은 **변경 없음**. 백업은 `animal-farm.html.backup`.

---

## 🚀 로컬 테스트

서비스 워커는 `file://`에서 동작 안 함 → HTTP 서버가 필요.

### 옵션 A: Node http-server (권장)

```bash
cd "D:\AI\04_게임\동물농장"
npx http-server -p 8080 -c-1
```

브라우저로 열기: http://localhost:8080/animal-farm.html

`-c-1` 은 캐시 비활성화 (개발 중 SW 업데이트가 즉시 반영되도록).

### 옵션 B: Python 표준 서버

```bash
cd "D:\AI\04_게임\동물농장"
python -m http.server 8080
```

→ http://localhost:8080/animal-farm.html

### 옵션 C: VSCode Live Server 확장

오른쪽 클릭 → "Open with Live Server".

### PWA 동작 확인

1. Chrome DevTools (F12) → **Application** 탭
2. **Manifest**: 이름/아이콘/색상 모두 표시되는지 (아이콘 없으면 빨간 경고)
3. **Service Workers**: `sw.js` activated and running
4. **Storage** → Cache Storage → `animal-farm-v1`: precache 항목 확인
5. 주소창 우측 ⊕ "설치" 버튼 / 모바일에서 "홈 화면에 추가" 메뉴 표시
6. 오프라인 테스트: DevTools → Network → **Offline** 체크 후 새로고침 → 정상 로드되면 성공

---

## 🌐 GitHub Pages 배포

가장 간단한 무료 호스팅. HTTPS 자동 (PWA 필수).

### 1회 셋업

```bash
cd "D:\AI\04_게임\동물농장"
git init
git add manifest.json sw.js animal-farm.html PWA_README.md _assets/icons/ICON_README.md _assets/sprites _assets/README.md
git commit -m "Init: 동물농장 PWA 변환"
git branch -M main
git remote add origin https://github.com/bsy522-dot/animal-farm-pwa.git
git push -u origin main
```

GitHub 웹 → **Settings → Pages** → Source: `main` / `/ (root)` → Save.
약 30초 후 접속: `https://bsy522-dot.github.io/animal-farm-pwa/animal-farm.html`

### 업데이트 시

```bash
git add . && git commit -m "Update game" && git push
```

### 캐시 갱신

서비스 워커는 새 버전 배포 시 사용자 브라우저에 즉시 반영되지 않습니다 (cache-first 특성).
새 버전을 강제 적용하려면:

1. `sw.js`의 `CACHE_NAME = 'animal-farm-v1'` → `'animal-farm-v2'` 로 증가
2. push → activate 시 옛 캐시 자동 삭제
3. 사용자는 새로고침 1회로 새 버전 받음

---

## 📲 사용자 설치 방법

### Android (Chrome / Edge / Samsung Internet)

1. 게임 페이지 방문
2. 메뉴(⋮) → **앱 설치** 또는 **홈 화면에 추가**
3. 홈 화면에 아이콘 생성 → 탭하면 fullscreen으로 실행 (브라우저 UI 숨김)

### iOS (Safari)

1. Safari로 게임 페이지 방문 (Chrome iOS는 제한적)
2. 공유 버튼 → **홈 화면에 추가**
3. iOS는 SW 캐시 한도 ~50MB, 일정 기간 미사용 시 정리됨

### Windows / macOS Desktop (Chrome / Edge)

1. 주소창 우측 ⊕ 아이콘 클릭
2. "설치" → 독립 창 앱처럼 실행

---

## 🐛 문제 해결

| 증상 | 원인 / 해결 |
| --- | --- |
| 설치 버튼이 안 뜸 | 아이콘 192/512 누락 → `_assets/icons/ICON_README.md` 따라 생성 |
| 오프라인에서 빈 화면 | SW 등록 실패 — DevTools Console 확인, HTTPS 필요 |
| 새 버전이 반영 안 됨 | `sw.js` 캐시명 v2/v3로 증가 |
| iOS에서 fullscreen 안 됨 | `<meta name="apple-mobile-web-app-capable">` 이미 추가됨, 홈 화면 아이콘으로 실행해야 함 (Safari 직접 실행 X) |
| Android에서 portrait 잠금 안 됨 | manifest `display: fullscreen` 사용 시 OS가 강제, 일부 기기 지원 제한 |

---

## 📊 다음 단계 (선택)

- [ ] 아이콘 생성 (필수 — `_assets/icons/ICON_README.md` 참고)
- [ ] Lighthouse PWA 감사 90점+ 달성
- [ ] 게임 내 "📲 설치" 버튼 추가 → `window.PWA_install()` 호출 (이미 등록됨)
- [ ] iOS 스플래시 이미지 (`apple-touch-startup-image`) 추가
- [ ] `screenshots` 매니페스트 필드 추가하여 Play Store TWA 변환 준비

---

**작성일**: 2026-05-01
**작성**: PRIME Holdings 기조실 비서 — 웹팀
