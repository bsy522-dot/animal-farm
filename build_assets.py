"""
동물농장 자산 빌드 오케스트레이터
====================================
모든 자산 생성 파이프라인을 1클릭으로 실행하는 마스터 스크립트.

단계:
    1) placeholder PNG 생성        (_assets/make_placeholder_sprites.py)
    2) ComfyUI 픽셀 스프라이트     (_assets/generate_sprites.py)        — 서버 ping 필요
    3) Blender 헤드리스 렌더       (_assets/run_blender_render.bat)     — 옵션
    4) 비디오 생성                 (_assets/make_intro.bat 등)          — 입력 이미지 있을 때만

사용법:
    python build_assets.py                    # 전체 실행 (기본)
    python build_assets.py --only placeholder # placeholder 단계만
    python build_assets.py --only comfyui     # ComfyUI 단계만
    python build_assets.py --only blender     # Blender 단계만
    python build_assets.py --only video       # 비디오 단계만
    python build_assets.py --skip-comfyui     # ComfyUI 건너뛰기
    python build_assets.py --skip-blender     # Blender 건너뛰기
    python build_assets.py --skip-video       # 비디오 건너뛰기
    python build_assets.py --skip-placeholder # placeholder 건너뛰기
    python build_assets.py --comfyui-host 127.0.0.1:8188

출력 코드:
    0 = 모든 단계 성공 또는 의도적 skip
    1 = 한 개 이상 실패
"""
from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable

# ────────────────────────────────────────────────────────────────────────────
# 컬러 출력 (ANSI). Windows 10+ 터미널은 기본 지원.
# ────────────────────────────────────────────────────────────────────────────
if os.name == "nt":
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
    except Exception:
        pass

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
GRAY = "\033[90m"
BOLD = "\033[1m"
RESET = "\033[0m"

CHECK = "✓"
CROSS = "✗"
SKIP = "⊘"
ARROW = "→"

# ────────────────────────────────────────────────────────────────────────────
# 경로
# ────────────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "_assets"

PLACEHOLDER_PY = ASSETS / "make_placeholder_sprites.py"
GENERATE_SPRITES_PY = ASSETS / "generate_sprites.py"
RUN_BLENDER_BAT = ASSETS / "run_blender_render.bat"
MAKE_INTRO_BAT = ASSETS / "make_intro.bat"
SEASONS_PY = ASSETS / "make_season_transitions.py"

INTRO_BG = ASSETS / "intro_bg.png"
INTRO_BGM = ASSETS / "intro_bgm.mp3"
SEASONS_DIR = ASSETS / "seasons"

# ────────────────────────────────────────────────────────────────────────────
# 결과 누적
# ────────────────────────────────────────────────────────────────────────────
STATUS_OK = "ok"
STATUS_FAIL = "fail"
STATUS_SKIP = "skip"

results: list[tuple[str, str, str]] = []  # (단계명, 상태, 비고)


def log_section(title: str) -> None:
    print()
    print(f"{BOLD}{CYAN}{'═' * 68}{RESET}")
    print(f"{BOLD}{CYAN} {title}{RESET}")
    print(f"{BOLD}{CYAN}{'═' * 68}{RESET}")


def log_ok(msg: str) -> None:
    print(f"{GREEN}{CHECK} {msg}{RESET}")


def log_fail(msg: str) -> None:
    print(f"{RED}{CROSS} {msg}{RESET}")


def log_skip(msg: str) -> None:
    print(f"{YELLOW}{SKIP} {msg}{RESET}")


def log_info(msg: str) -> None:
    print(f"{GRAY}{ARROW} {msg}{RESET}")


def record(stage: str, status: str, note: str = "") -> None:
    results.append((stage, status, note))


# ────────────────────────────────────────────────────────────────────────────
# 단계 1: placeholder PNG
# ────────────────────────────────────────────────────────────────────────────
def step_placeholder() -> bool:
    log_section("단계 1: placeholder 스프라이트")
    if not PLACEHOLDER_PY.exists():
        log_skip(f"스크립트 없음: {PLACEHOLDER_PY}")
        record("placeholder", STATUS_SKIP, "스크립트 없음")
        return True  # 없으면 빌드 자체는 깨지지 않음

    log_info(f"실행: python {PLACEHOLDER_PY.name}")
    try:
        proc = subprocess.run(
            [sys.executable, str(PLACEHOLDER_PY)],
            cwd=str(ASSETS),
            text=True,
            capture_output=True,
        )
    except Exception as exc:
        log_fail(f"실행 예외: {exc}")
        record("placeholder", STATUS_FAIL, str(exc))
        return False

    if proc.returncode == 0:
        log_ok("placeholder 생성 완료")
        record("placeholder", STATUS_OK)
        return True
    log_fail(f"실패 (rc={proc.returncode})")
    if proc.stderr:
        print(f"{GRAY}{proc.stderr.strip()[:600]}{RESET}")
    record("placeholder", STATUS_FAIL, f"rc={proc.returncode}")
    return False


# ────────────────────────────────────────────────────────────────────────────
# 단계 2: ComfyUI 픽셀 스프라이트
# ────────────────────────────────────────────────────────────────────────────
def comfyui_alive(host: str, port: int, timeout: float = 1.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def step_comfyui(host_port: str) -> bool:
    log_section("단계 2: ComfyUI 픽셀 스프라이트")
    if not GENERATE_SPRITES_PY.exists():
        log_skip(f"스크립트 없음: {GENERATE_SPRITES_PY}")
        record("comfyui", STATUS_SKIP, "스크립트 없음")
        return True

    host, _, port_str = host_port.partition(":")
    port = int(port_str or "8188")

    log_info(f"ComfyUI 서버 핑: {host}:{port}")
    if not comfyui_alive(host, port):
        log_skip(f"ComfyUI 미실행. 먼저 실행: D:\\AI\\06_도구\\ComfyUI\\run_nvidia_gpu.bat")
        record("comfyui", STATUS_SKIP, "서버 미실행")
        return True

    log_ok("서버 응답함")
    log_info(f"실행: python {GENERATE_SPRITES_PY.name} --server {host}:{port}")
    try:
        proc = subprocess.run(
            [sys.executable, str(GENERATE_SPRITES_PY), "--server", f"{host}:{port}"],
            cwd=str(ASSETS),
            text=True,
        )
    except Exception as exc:
        log_fail(f"실행 예외: {exc}")
        record("comfyui", STATUS_FAIL, str(exc))
        return False

    if proc.returncode == 0:
        log_ok("ComfyUI 스프라이트 생성 완료")
        record("comfyui", STATUS_OK)
        return True
    log_fail(f"실패 (rc={proc.returncode})")
    record("comfyui", STATUS_FAIL, f"rc={proc.returncode}")
    return False


# ────────────────────────────────────────────────────────────────────────────
# 단계 3: Blender 헤드리스 렌더
# ────────────────────────────────────────────────────────────────────────────
def step_blender() -> bool:
    log_section("단계 3: Blender 자산 (옵션)")
    if not RUN_BLENDER_BAT.exists():
        log_skip(f"배치 없음: {RUN_BLENDER_BAT}")
        record("blender", STATUS_SKIP, "배치 없음")
        return True

    blender_exe = Path(r"D:\AI\06_도구\Blender\blender-4.5.9-windows-x64\blender.exe")
    if not blender_exe.exists():
        log_skip(f"blender.exe 없음: {blender_exe}")
        record("blender", STATUS_SKIP, "blender 미설치")
        return True

    log_info(f"실행: {RUN_BLENDER_BAT.name} (헤드리스)")
    try:
        # 자식 배치의 pause를 우회하기 위해 blender를 직접 호출.
        script = ASSETS / "blender_render.py"
        if not script.exists():
            log_skip(f"스크립트 없음: {script}")
            record("blender", STATUS_SKIP, "blender_render.py 없음")
            return True
        log_path = ASSETS / "blender_render.log"
        with open(log_path, "wb") as logf:
            proc = subprocess.run(
                [str(blender_exe), "-b", "-P", str(script)],
                cwd=str(ASSETS),
                stdout=logf,
                stderr=subprocess.STDOUT,
            )
    except Exception as exc:
        log_fail(f"실행 예외: {exc}")
        record("blender", STATUS_FAIL, str(exc))
        return False

    if proc.returncode == 0:
        log_ok(f"Blender 렌더 완료 → {ASSETS / 'blender_sprites'}")
        record("blender", STATUS_OK)
        return True
    log_fail(f"실패 (rc={proc.returncode}). 로그: {log_path}")
    record("blender", STATUS_FAIL, f"rc={proc.returncode}")
    return False


# ────────────────────────────────────────────────────────────────────────────
# 단계 4: 비디오
# ────────────────────────────────────────────────────────────────────────────
def have_ffmpeg() -> bool:
    from shutil import which

    return which("ffmpeg") is not None


def step_video() -> bool:
    log_section("단계 4: 비디오 (인트로/계절 전환)")
    if not have_ffmpeg():
        log_skip("ffmpeg 없음. winget install Gyan.FFmpeg")
        record("video", STATUS_SKIP, "ffmpeg 없음")
        return True

    any_run = False
    overall_ok = True

    # 4a) 인트로
    if MAKE_INTRO_BAT.exists() and INTRO_BG.exists():
        any_run = True
        log_info(f"인트로 생성: {MAKE_INTRO_BAT.name}")
        try:
            proc = subprocess.run(
                ["cmd.exe", "/c", str(MAKE_INTRO_BAT)],
                cwd=str(ASSETS),
                text=True,
            )
        except Exception as exc:
            log_fail(f"인트로 예외: {exc}")
            record("video.intro", STATUS_FAIL, str(exc))
            overall_ok = False
        else:
            if proc.returncode == 0:
                log_ok("인트로 비디오 완료")
                record("video.intro", STATUS_OK)
            else:
                log_fail(f"인트로 실패 (rc={proc.returncode})")
                record("video.intro", STATUS_FAIL, f"rc={proc.returncode}")
                overall_ok = False
    else:
        log_skip(f"인트로 입력 부족: intro_bg.png 필요 ({INTRO_BG})")
        record("video.intro", STATUS_SKIP, "입력 이미지 없음")

    # 4b) 계절 전환
    if SEASONS_PY.exists() and SEASONS_DIR.exists() and any(SEASONS_DIR.glob("*.png")):
        any_run = True
        log_info(f"계절 전환 생성: {SEASONS_PY.name}")
        try:
            proc = subprocess.run(
                [sys.executable, str(SEASONS_PY)],
                cwd=str(ASSETS),
                text=True,
            )
        except Exception as exc:
            log_fail(f"계절 예외: {exc}")
            record("video.seasons", STATUS_FAIL, str(exc))
            overall_ok = False
        else:
            if proc.returncode == 0:
                log_ok("계절 전환 비디오 완료")
                record("video.seasons", STATUS_OK)
            else:
                log_fail(f"계절 실패 (rc={proc.returncode})")
                record("video.seasons", STATUS_FAIL, f"rc={proc.returncode}")
                overall_ok = False
    else:
        log_skip(f"계절 입력 부족: seasons/*.png 필요 ({SEASONS_DIR})")
        record("video.seasons", STATUS_SKIP, "입력 이미지 없음")

    if not any_run:
        # 모두 skip이면 정상 처리
        return True
    return overall_ok


# ────────────────────────────────────────────────────────────────────────────
# 결과 요약 표
# ────────────────────────────────────────────────────────────────────────────
def print_summary() -> int:
    log_section("결과 요약")
    if not results:
        print("기록된 단계 없음")
        return 1

    name_w = max(len(r[0]) for r in results)
    note_w = max((len(r[2]) for r in results), default=0)
    name_w = max(name_w, 12)

    sep = f"{GRAY}┼{'─' * (name_w + 2)}┼{'─' * 9}┼{'─' * (max(note_w, 6) + 2)}┼{RESET}"
    print(f"{GRAY}┬{'─' * (name_w + 2)}┬{'─' * 9}┬{'─' * (max(note_w, 6) + 2)}┬{RESET}")
    print(
        f"{GRAY}│{RESET} {'단계'.ljust(name_w)} {GRAY}│{RESET} 상태    "
        f"{GRAY}│{RESET} {'비고'.ljust(max(note_w, 6))} {GRAY}│{RESET}"
    )
    print(sep)

    n_ok = n_fail = n_skip = 0
    for stage, status, note in results:
        if status == STATUS_OK:
            colored = f"{GREEN}{CHECK} ok   {RESET}"
            n_ok += 1
        elif status == STATUS_FAIL:
            colored = f"{RED}{CROSS} fail {RESET}"
            n_fail += 1
        else:
            colored = f"{YELLOW}{SKIP} skip {RESET}"
            n_skip += 1
        print(
            f"{GRAY}│{RESET} {stage.ljust(name_w)} "
            f"{GRAY}│{RESET} {colored}"
            f"{GRAY}│{RESET} {note.ljust(max(note_w, 6))} {GRAY}│{RESET}"
        )
    print(f"{GRAY}┴{'─' * (name_w + 2)}┴{'─' * 9}┴{'─' * (max(note_w, 6) + 2)}┴{RESET}")
    print()
    print(
        f"{BOLD}성공 {GREEN}{n_ok}{RESET}{BOLD}  "
        f"실패 {RED}{n_fail}{RESET}{BOLD}  "
        f"스킵 {YELLOW}{n_skip}{RESET}"
    )
    return 0 if n_fail == 0 else 1


# ────────────────────────────────────────────────────────────────────────────
# main
# ────────────────────────────────────────────────────────────────────────────
def main() -> int:
    parser = argparse.ArgumentParser(
        description="동물농장 자산 빌드 오케스트레이터",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--only",
        choices=["placeholder", "comfyui", "blender", "video"],
        help="해당 단계만 실행",
    )
    parser.add_argument("--skip-placeholder", action="store_true")
    parser.add_argument("--skip-comfyui", action="store_true")
    parser.add_argument("--skip-blender", action="store_true")
    parser.add_argument("--skip-video", action="store_true")
    parser.add_argument(
        "--comfyui-host",
        default="127.0.0.1:8188",
        help="ComfyUI 서버 host:port (기본 127.0.0.1:8188)",
    )
    args = parser.parse_args()

    print(f"{BOLD}{CYAN}동물농장 자산 빌드 시작{RESET}")
    print(f"{GRAY}루트: {ROOT}{RESET}")
    print(f"{GRAY}자산: {ASSETS}{RESET}")
    started = time.time()

    stages: list[tuple[str, Callable[[], bool]]] = [
        ("placeholder", step_placeholder),
        ("comfyui", lambda: step_comfyui(args.comfyui_host)),
        ("blender", step_blender),
        ("video", step_video),
    ]

    skip_flags = {
        "placeholder": args.skip_placeholder,
        "comfyui": args.skip_comfyui,
        "blender": args.skip_blender,
        "video": args.skip_video,
    }

    for name, fn in stages:
        if args.only and args.only != name:
            continue
        if skip_flags.get(name):
            log_section(f"단계: {name}")
            log_skip("--skip 플래그로 건너뜀")
            record(name, STATUS_SKIP, "--skip 플래그")
            continue
        try:
            fn()
        except KeyboardInterrupt:
            log_fail("사용자 중단")
            record(name, STATUS_FAIL, "Ctrl+C")
            break
        except Exception as exc:
            log_fail(f"미처리 예외: {exc}")
            record(name, STATUS_FAIL, str(exc)[:60])

    rc = print_summary()
    elapsed = time.time() - started
    print(f"{GRAY}경과: {elapsed:.1f}s{RESET}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
