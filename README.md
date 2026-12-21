# Practical Travel Guide — Android app (Google Play 3호)

한국·일본·태국·유럽 철도 실전 여행 가이드를 **100% 오프라인**으로 담은 네이티브 Android(Kotlin, Material 3) 여행자 포켓 앱입니다.
가이드 본문과 도구는 `app/src/main/assets/www/`에 로컬 번들로 들어 있고, 네이티브 셸이 WebView + AdMob(배너·전면·UMP 동의)을 감쌉니다. 비행기 모드에서도 모든 가이드·요금표·계산기·체크리스트·회화 카드가 열립니다.

| 항목 | 값 |
| --- | --- |
| 패키지 | `com.ones4u.practicaltravelguide` |
| 버전 | 1.0.0 (versionCode 1) |
| minSdk / targetSdk / compileSdk | 24 / 35 / 35 |
| 언어 | Kotlin 2.0.21 · AGP 8.7.3 · Gradle 8.9 · JDK 17 |
| 광고 | Google Mobile Ads SDK 23.6.0 + UMP 3.0.0 (현재 **공식 테스트 ID**) |
| 콘텐츠 | 가이드 28편 (한국 3 · 일본 3 · 태국 3 · 유럽 철도 19) + 국가별 요금 비교표 12개 |

## 주요 기능

- **국가별 탭**: Korea · Japan · Thailand · Europe Rail — 국가 히어로, 요금·규정 비교표(오프라인), 가이드 목록
- **가이드 28편**: `gh-pages-sites/{korea,japan,thailand}-practical-guide`와 `eurorailnotes`의 실전 가이드를 렌더링해 번들 (표·인용·링크 포함). 각 글에 확인 날짜·읽는 시간·북마크·공유
- **환율 계산기**: 11개 통화, 오프라인 기준 환율(2026-12-21 시장 중간가) 내장, 환율 직접 수정 가능(기기에만 저장)
- **면세·부가세 환급 계산기**: 한국 10% / 일본 10% / 태국 7% — 포함 세금·세전 가격·최소 구매 금액 충족 여부·원화 환산
- **체크리스트**: 출국 전 10항목 + 국가별 4~8항목, 진행률 표시, 체크 상태 저장, 초기화(2회 탭)
- **긴급 연락처 & 회화 카드**: 4개 지역 긴급 번호(눌러서 전화), 한국어·일본어·태국어·유럽 철도 영어 회화(눌러서 복사)
- **북마크/저장**: 가이드 카드·본문에서 저장, Saved 탭에 모아 보기
- **영어 / 한국어 UI 전환**: 가이드 본문은 영어 원문, 제목·요약·표·도구는 한국어 제공
- **다크 모드** 지원 (시스템 설정을 따름)

## AdMob 구조

- `app/src/main/res/values/admob.xml` **한 곳**에 App ID · 배너 · 전면 광고 단위 ID를 분리 (현재 Google 공식 테스트 ID)
  - App ID: `ca-app-pub-3940256099942544~3347511713`
  - 배너: `ca-app-pub-3940256099942544/6300978111`
  - 전면: `ca-app-pub-3940256099942544/1033173712`
- 배너: 하단 고정, 화면 폭에 맞춘 adaptive anchored banner (`MainActivity.loadBanner`)
- 전면: 가이드를 **4회 열 때마다** 1회, 최소 45초 간격 (`onGuideOpened` → `maybeShowInterstitial`), 로드 실패 시 다음 기회에 재시도
- 동의: 앱 시작 시 UMP `requestConsentInfoUpdate` → `loadAndShowConsentFormIfRequired` → 동의 후 `MobileAds.initialize`. 앱 안 **저장 → 광고 개인정보 설정 (GDPR)** 에서 동의 변경
- 추후 교체: `admob.xml`의 3개 값만 AdMob 콘솔의 실제 ID로 바꾸면 됩니다.

## 오프라인 동작 방식

- `WebViewAssetLoader`로 `https://appassets.androidplatform.net/assets/www/index.html`을 로컬 자산에서 서빙 (`shouldInterceptRequest`) → 네트워크 불필요, `file://` 접근 없음
- `data/index.json`(국가·비교표·도구 데이터) + `data/guides/<slug>.json`(가이드 HTML) — 첫 실행 때 모두 앱 내부에서 로드
- 인터넷 권한은 AdMob 전용. 외부 링크(공식 출처)·`tel:`·`mailto:`는 기본 브라우저/전화/메일 앱으로 넘김
- 뒤로가기: `window.onAndroidBack()`이 열린 가이드 → 가이드 탭 순으로 닫고, 없으면 앱 종료
- JS 브리지(`window.Android`): `onGuideOpened`, `share`, `openUrl`, `copy`, `haptic`, `openPrivacyOptions`, `version`

## 프로젝트 구조

```
app/src/main/
  AndroidManifest.xml
  java/com/ones4u/practicaltravelguide/MainActivity.kt   # WebView + AdMob + UMP + 브리지
  res/values/admob.xml                                  # ← AdMob ID 교체 지점
  res/values*/colors.xml, themes.xml, strings.xml
  res/layout/activity_main.xml
  res/mipmap-*/                                          # 런처 아이콘 (adaptive + legacy)
  assets/www/
    index.html
    css/styles.css
    js/app.js
    data/index.json
    data/guides/*.json                                   # 28편
tools/
  build_content.py          # 원본 마크다운 → 오프라인 번들 JSON 생성
  make_assets.py            # 아이콘·피처 그래픽 생성 (Pillow)
  qa_preview.py             # Playwright 로컬 UI 점검 (개발용)
  make_store_screenshots.py # 스토어 스크린샷 촬영 (개발용)
store-assets/
  icon-512.png
  feature-graphic-1024x500.png
  screenshots/*.png         # 1170×2340, 8장
  privacy-policy.md         # frise4u@gmail.com
  store-listing.md          # 영문/한국어 소개문·Data safety·배포 전 체크리스트
.github/workflows/build.yml # main 푸시 시 APK·AAB 빌드 후 Artifacts 업로드
```

## 콘텐츠 다시 만들기

```bash
# 1) 가이드·비교표·도구 데이터 재생성 (저장소 루트 기준 상대 경로)
python3 tools/build_content.py \
  --sites ../../gh-pages-sites \
  --eurorail ../../github-repos/eurorailnotes/content/posts \
  --out app/src/main/assets/www/data

# 2) 아이콘·피처 그래픽 재생성 (선택)
python3 tools/make_assets.py
```

## 빌드

로컬:

```bash
# Android SDK 35 + JDK 17 필요. 서명하려면 keystore.properties(gitignored) 작성:
#   storeFile=keystore/upload-keystore.p12
#   storePassword=...  keyAlias=...  keyPassword=...
./gradlew assembleRelease   # app/build/outputs/apk/release/app-release.apk
./gradlew bundleRelease     # app/build/outputs/bundle/release/app-release.aab
```

GitHub Actions(`.github/workflows/build.yml`)는 `main` 푸시마다:

1. JDK 17 + Gradle 8.9 준비
2. 저장소 시크릿으로 서명 키 복원 (`ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`) — 시크릿이 없으면 임시 키를 만들어 빌드는 성공하지만 스토어 업로드용 키가 아니므로 주의
3. `assembleRelease` → `bundleRelease`
4. `practical-travel-guide-1.0.0.apk` / `.aab` 를 Artifact `practical-travel-guide-release`로 업로드 (30일 보관)

## 배포 전 체크

- [ ] `res/values/admob.xml`의 테스트 ID 3개를 실제 AdMob ID로 교체
- [ ] 업로드 키(keystore)를 GitHub Secrets에 넣고 Play App Signing에 등록
- [ ] 개인정보처리방침 URL 등록 (`store-assets/privacy-policy.md`를 GitHub 공개 페이지로 연결)
- [ ] Play Console: 광고 포함 = 예, Data safety 답변은 `store-assets/store-listing.md` 참고
- [ ] `versionCode` 올리기

## 고지

Practical Travel Guide는 독립 가이드이며 항공사·철도 운영사·정부·관광청과 무관합니다. 요금·규정은 각 가이드의 확인 날짜 기준이며 바뀔 수 있습니다.
