# 동물농장 - TWA(Trusted Web Activity) APK 빌드 가이드

GitHub Pages에 배포된 PWA를 **Play Store 업로드 가능 AAB/APK**로
패키징한다. Bubblewrap CLI(Google 공식 TWA 도구) 사용.

전제: `DEPLOY.md` 의 1~5단계가 끝나서 https://bsy522-dot.github.io/animal-farm/ 가
정상 응답하고 있어야 한다.

---

## 1. 사전 요구사항

| 항목 | 버전 | 비고 |
|------|------|------|
| Node.js | LTS 20+ | bubblewrap-cli 설치용 |
| JDK | 17 | 하츄핑과 동일 (`D:/AI/06_도구/Android` 환경 재사용 가능) |
| Android SDK | API 33+ | `D:/AI/06_도구/Android` |
| Gradle | 8.5 | bubblewrap이 자체로 다운로드 |

```bash
# Bubblewrap CLI 전역 설치
npm i -g @bubblewrap/cli

# 버전 확인
bubblewrap --version
```

---

## 2. TWA 프로젝트 초기화

```bash
cd "D:/AI/04_게임/동물농장/twa"

# 첨부된 manifest로 안드로이드 프로젝트 생성
bubblewrap init --manifest=./twa-manifest.json
```

처음 실행 시 JDK / Android SDK 경로를 묻는다 — 하츄핑과 동일 경로 입력:

- JDK: `D:\AI\06_도구\Android\jdk-17`  (또는 본인 설치 경로)
- Android SDK: `D:\AI\06_도구\Android`

`twa/` 안에 `app/`, `gradle/`, `build.gradle` 등이 생성된다.

---

## 3. Signing Keystore 생성 (1회)

Play Store에 올리려면 release 서명이 필수.

```bash
cd "D:/AI/04_게임/동물농장/twa"

keytool -genkeypair -v \
  -keystore android.keystore \
  -alias android \
  -keyalg RSA -keysize 2048 \
  -validity 10000 \
  -storepass <본인이정한비밀번호> \
  -keypass <본인이정한비밀번호> \
  -dname "CN=Byungseok Yoo, OU=Prime, O=Prime Holdings, L=Seoul, ST=Seoul, C=KR"
```

**중요**:
- `android.keystore`, 비밀번호는 절대 커밋하지 말 것 (`.gitignore` 에 이미 등록됨).
- 분실 시 같은 packageId로 재업로드 불가 → USB/암호관리자에 백업.

---

## 4. SHA-256 지문 추출 + assetlinks.json 갱신

```bash
keytool -list -v -keystore android.keystore -alias android \
  | grep "SHA256:"
```

출력 예시:

```
SHA256: AB:CD:12:34:....:EF
```

이 값을 `:` 제거 없이 그대로 복사해서
`D:/AI/04_게임/동물농장/.well-known/assetlinks.json` 의
`sha256_cert_fingerprints` 배열에 채운다 (placeholder 위치).

그리고 `main` 브랜치에 push → GitHub Pages 재배포.

검증:

```bash
curl https://bsy522-dot.github.io/.well-known/assetlinks.json
# 또는
curl https://bsy522-dot.github.io/animal-farm/.well-known/assetlinks.json
```

> Digital Asset Links 는 **도메인 루트**(`bsy522-dot.github.io/.well-known/...`)에
> 올라가야 한다. GitHub Pages user site(`bsy522-dot.github.io`)와
> project site(`/animal-farm/`)가 다른 저장소이므로,
> 별도의 `bsy522-dot.github.io` 저장소를 만들고 그 루트에
> `.well-known/assetlinks.json`을 두는 것이 정석.
> 임시로는 `https://bsy522-dot.github.io/animal-farm/.well-known/assetlinks.json`
> 도 Bubblewrap이 인식하지만, Play Store 검증은 도메인 루트만 본다.

---

## 5. 빌드

```bash
cd "D:/AI/04_게임/동물농장/twa"

# AAB(Play Store 업로드 형식) + APK 동시 생성
bubblewrap build
```

성공 시 산출물:

- `app-release-signed.aab` ← Play Console 업로드용
- `app-release-signed.apk` ← 사이드로드/테스트용

실기기 설치 테스트:

```bash
adb install -r app-release-signed.apk
```

---

## 6. Play Console 업로드

1. https://play.google.com/console 접속 (개발자 계정 $25 1회)
2. **앱 만들기**
   - 앱 이름: 동물농장 타이쿤
   - 기본 언어: 한국어
   - 앱 / 게임: 게임
   - 무료 / 유료: 무료
3. **프로덕션 → 새 버전 만들기**
   - `app-release-signed.aab` 업로드
   - Release notes 작성
4. 스토어 등록정보 작성:
   - 짧은 설명: "한국 사계절 농장 경영 시뮬레이션"
   - 자세한 설명: 게임 소개 (만 8세 이상 권장)
   - 그래픽 자산: 아이콘 512x512, 피처 그래픽 1024x500, 스크린샷 2장 이상
5. **콘텐츠 등급 설문지** 작성 (교육/시뮬레이션 → 보통 Everyone)
6. **데이터 보안 양식**:
   - 데이터 수집: 없음 (오프라인 게임)
   - SDK 사용: 없음
7. **검토 제출** → 보통 2~7일 내 승인

---

## 7. 업데이트 시

게임 코드만 바뀌었으면 (HTML/JS):
- `git push` → GitHub Pages 자동 재배포로 끝. APK 재빌드 불필요.
- TWA는 웹뷰로 항상 최신 URL을 로드하기 때문.

native 설정(아이콘 / 권한 / 스플래시) 변경 시:
- `twa/twa-manifest.json` 수정 → `bubblewrap update` → `bubblewrap build`
- `appVersion` 정수 +1, `appVersionName` 문자열 갱신
- 새 AAB 업로드

---

## 8. 문제 해결

| 증상 | 조치 |
|------|------|
| `bubblewrap init` 에서 SDK 못 찾음 | `--directory` 옵션 또는 `ANDROID_HOME` 환경변수 설정 |
| Digital Asset Links 검증 실패 (앱이 chrome 주소창과 함께 열림) | assetlinks.json의 SHA256과 keystore SHA256 불일치, 또는 도메인 루트가 아닌 경로에 호스팅 |
| `bubblewrap build` 가 gradle 다운로드에서 멈춤 | 회사 프록시 / 방화벽. `~/.gradle/gradle.properties` 에 프록시 설정 |
| Play Console "App Bundle 미서명" | release keystore가 아니라 debug로 서명됨. `signingKey` 경로 재확인 |
