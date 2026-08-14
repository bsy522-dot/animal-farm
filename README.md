# 🚜 동물농장 타이쿤

PRIME Holdings 기조실 사이드 프로젝트. 단일 HTML 파일 농장 경영 게임.

## 🎮 플레이

- **온라인**: https://bsy522-dot.github.io/animal-farm/
- **로컬**: `동물농장.bat` 더블클릭

## ✨ 기능

- 🐔 **12종 동물** 사육 (닭/소/돼지/양/오리/염소/강아지/고양이/꿀벌/토끼/말/물고기)
- 🌾 **10종 작물** 4단계 성장 (감자/딸기/상추/수박/옥수수/토마토/사과/배/고구마/시금치)
- 🏠 **6종 건물** (헛간/사일로/온실/연못/직판장/풍차)
- 🌸 **4계절 + 날씨** 시스템
- 🤖 **AI 농장 컨설턴트** (Ollama gemma4 — 로컬에서만)
- 👥 **P2P 멀티플레이어** 친구 농장 방문 (PeerJS)
- 🔊 **4계절 BGM** + 동물 울음 + UI 사운드 (절차생성)
- 📱 **PWA** 홈 화면 설치 + 오프라인 지원

## 🛠 기술 스택

- 단일 HTML + Canvas 2D + JavaScript
- WebAudio API (BGM/SFX 절차생성)
- Service Worker (오프라인 캐시)
- PeerJS WebRTC (P2P 멀티)
- Ollama HTTP API (AI 컨설턴트)

## 📦 자산 생성 도구

```bash
build_assets.bat          # 모든 자산 1클릭 생성
```

자세한 내용: [BUILD.md](BUILD.md), [DEPLOY.md](DEPLOY.md)

## 📜 라이선스

© 2026 PRIME Holdings. All rights reserved.
