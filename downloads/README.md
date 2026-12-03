# 집에서 PROMATH 실험판 실행하기

[Windows 64비트 서버 ZIP 다운로드](https://github.com/k01020774181-wq/promath-mvp/raw/refs/heads/winter/grade5-fractions-pilot/downloads/PROMATH-Windows-Home.zip) · [Android 앱 APK 다운로드](https://github.com/k01020774181-wq/promath-mvp/raw/refs/heads/winter/grade5-fractions-pilot/downloads/PROMATH-winter-pilot.apk)

1. 집 PC에서 서버 ZIP을 **모두 압축 해제**한 뒤 `START-PROMATH.cmd`를 더블클릭합니다. Python과 서버 패키지가 들어 있습니다.
2. 처음 한 번 안내받은 원장 비밀번호를 입력합니다. 입력 중 글자가 표시되지 않습니다. 원장 `pilot-admin`과 학생 `pilot-student` 계정이 생성되고 학생 비밀번호가 서버 창에 표시됩니다. 다시 실행하면 저장된 계정을 그대로 씁니다.
3. 같은 집 공유기에 연결된 Android 휴대폰에 APK를 설치합니다. 앱 로그인 화면에서 **연결 설정**을 누르고 서버 창에 표시된 주소 전체를 입력합니다. PC는 유선 연결이어도 됩니다.
4. 학생으로 로그인해 **초5 약분과 통분 → 강의 시작** 또는 **바로 테스트**를 선택합니다. 원장으로 로그인하면 문항별 기록을 볼 수 있습니다.

테스트하는 동안 PC와 서버 창을 켜 두세요. 진도와 계정은 집 PC의 `%LOCALAPPDATA%\PROMATH\winter-pilot-v1`에 저장됩니다. 주소가 여럿 표시되면 휴대폰과 같은 공유기에 연결된 PC 주소를 고르세요.

### 휴대폰에서 연결이 안 될 때

휴대폰 브라우저에 서버 창의 주소를 입력하고 끝에 `/health`를 붙여 여세요. `"status":"ok"`가 보이면 앱의 연결 설정에 같은 주소를 `/health` 없이 입력합니다. 브라우저에서도 열리지 않으면 서버 창이 켜져 있는지, 휴대폰과 PC가 같은 집 공유기에 연결됐는지, Windows 방화벽에서 개인 네트워크 접근을 허용했는지 확인하세요.
