# 동물농장 자산 빌드 가이드

`build_assets.bat` / `build_assets.py` 한 번 실행으로 모든 자산 파이프라인을 돌리는 마스터 스크립트의 사용법.

## 빠른 시작

```bat
:: Windows 더블클릭 또는 cmd
build_assets.bat
```

```bash
# 또는 직접
python build_assets.py
```

## 단계 개요

| 단계 | 이름 | 호출 대상 | 의존 |
|------|------|-----------|------|
| 1 | placeholder | `_assets/make_placeholder_sprites.py` | Python (Pillow) |
| 2 | comfyui | `_assets/generate_sprites.py` | ComfyUI 서버 실행 (localhost:8188) |
| 3 | blender | `_assets/blender_render.py` (헤드리스) | `D:\AI\06_도구\Blender\blender-4.5.9-windows-x64\blender.exe` |
| 4 | video | `_assets/make_intro.bat`, `_assets/make_season_transitions.py` | ffmpeg PATH + 입력 이미지 |

### 단계별 의존성

- **단계 1 placeholder** — 항상 실행됨. 다른 단계 결과가 없을 때 게임이 동작하도록 빈 칸 채움.
- **단계 2 comfyui** — ComfyUI 서버를 ping해서 응답 없으면 자동 skip. placeholder를 덮어씀(해당 키만).
- **단계 3 blender** — `blender.exe` 없으면 skip. 단계 2와 독립.
- **단계 4 video** — 입력 이미지(`intro_bg.png`, `seasons/*.png`)가 있을 때만 실행. ffmpeg 미설치면 전체 skip.

각 단계는 서로 독립이며, 한 단계가 실패해도 다음 단계는 계속 진행한다.

## 사용 예시

### 전체 실행

```bat
build_assets.bat
```

### 특정 단계만

```bat
build_assets.bat --only placeholder
build_assets.bat --only comfyui
build_assets.bat --only blender
build_assets.bat --only video
```

### 일부 건너뛰기

```bat
build_assets.bat --skip-blender
build_assets.bat --skip-comfyui --skip-video
```

### ComfyUI 서버 위치 변경

```bat
build_assets.bat --comfyui-host 192.168.0.10:8188
```

## 출력 위치

| 산출물 | 경로 |
|--------|------|
| placeholder 스프라이트 | `_assets/sprites/<category>/<key>.png` |
| ComfyUI 스프라이트 | 동일 (placeholder 덮어쓰기) |
| Blender 렌더 | `_assets/blender_sprites/` |
| 인트로 비디오 | `_assets/videos/intro.mp4` |
| 계절 전환 비디오 | `_assets/videos/season_*.mp4` |
| Blender 로그 | `_assets/blender_render.log` |

## 진행 표시

각 단계는 컬러 마커로 표시:

- `✓` 녹색 — 성공
- `✗` 빨강 — 실패
- `⊘` 노랑 — 스킵 (의존 미충족 / `--skip` 플래그)

마지막에 결과 요약 표를 출력한다.

## 트러블슈팅

### `Python을 PATH에서 찾을 수 없음`

Python 3.10+ 설치 후 PATH 등록. 또는 `py` 런처 설치:
```
winget install Python.Python.3.12
```

### ComfyUI가 항상 skip됨

1. 서버 직접 실행: `D:\AI\06_도구\ComfyUI\run_nvidia_gpu.bat`
2. 부팅 후 30초 대기 (모델 로딩).
3. 브라우저로 `http://127.0.0.1:8188` 접속해서 UI 뜨는지 확인.
4. 다른 포트면 `--comfyui-host 127.0.0.1:<포트>` 지정.

### `blender.exe를 찾을 수 없음`

경로 하드코딩됨: `D:\AI\06_도구\Blender\blender-4.5.9-windows-x64\blender.exe`. 다른 버전이라면
`build_assets.py` 안의 `step_blender()`에서 `blender_exe` 경로를 수정.

### `ffmpeg를 PATH에서 찾을 수 없음`

```
winget install Gyan.FFmpeg
```
설치 후 새 cmd 창을 열고 `ffmpeg -version`으로 확인.

### 비디오 단계가 항상 skip

입력 이미지가 없어서일 가능성이 높음.

- 인트로: `_assets/intro_bg.png` 필요 (선택: `_assets/intro_bgm.mp3`)
- 계절 전환: `_assets/seasons/spring.png|summer.png|autumn.png|winter.png` 필요

### ComfyUI 단계는 잘 돌지만 결과 PNG가 안 나옴

`_assets/comfyui_pixel_workflow.json`의 모델/체크포인트 노드가 로컬 ComfyUI에 설치된 것과 일치하는지 확인.
ComfyUI 콘솔 로그에서 prompt 처리 결과 확인.

### `pause`로 인해 자동화에서 멈춤

`build_assets.bat`은 인자 없이 호출했을 때만 마지막에 `pause`를 건다. 자동화에서는 인자 한 개라도 넣어
호출하거나 `python build_assets.py`로 직접 호출.

## 종료 코드

| 코드 | 의미 |
|------|------|
| 0 | 모든 단계 성공 또는 의도적 skip |
| 1 | 한 개 이상 실패 |
| 2 | Python 미설치 (배치에서) |

## 추가 단계 더하기

`build_assets.py` 끝의 `stages` 리스트에 `(이름, 함수)` 한 줄을 추가하면 새 단계가 동일한 패턴으로 합류한다.
함수는 `bool`을 반환하고 `record(이름, STATUS_OK|FAIL|SKIP, 비고)`로 결과를 남기면 요약 표에 자동 합산된다.
