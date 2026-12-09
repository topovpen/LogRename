# LogRename

네트워크 장비(스위치, 라우터, 방화벽 등)에서 PuTTY 등으로 수집한 로그 파일의 이름을, 파일 안에서 찾은 장비 호스트네임으로 자동으로 바꿔 주는 Python 스크립트입니다.

`10.114.1.17.log`, `session1.txt`처럼 IP 주소나 임의의 이름으로 저장된 로그가 많을 때, 파일을 일일이 열어 보지 않고 `CORE01.log`, `SW01.log`처럼 장비 이름으로 정리할 수 있습니다.

## 동작 방식

- 파일 내용에서 호스트네임을 찾아 `호스트네임.log`로 이름을 바꿉니다.
- 확장자가 없거나 잘 알려지지 않은 확장자의 파일도 처리하며, 결과는 항상 `.log`입니다. `.txt` 파일도 `.log`로 바뀝니다.
- `10.1.1.1`처럼 IP 주소의 마지막 숫자 부분(`.1`)은 확장자로 취급하지 않습니다. 확장자로 인정하는 것은 `.cfg`, `.conf`, `.config`, `.log`, `.txt`뿐입니다.
- 호스트네임을 찾지 못한 파일은 건드리지 않고 건너뜁니다.
- 같은 이름의 파일이 이미 있으면 `_1`, `_2`를 붙여 덮어쓰지 않습니다.

## 사용법

경로 없이 실행하면 폴더 선택 창이 열립니다. 선택한 폴더의 하위 폴더까지 모두 처리합니다.

```powershell
python rename_logs_by_hostname.py
```

먼저 변경될 파일명만 확인하려면 `--dry-run`을 붙입니다.

```powershell
python rename_logs_by_hostname.py --dry-run
```

특정 폴더나 파일을 직접 지정할 수도 있습니다. 직접 지정해도 기본으로 하위 폴더까지 처리합니다.

```powershell
python rename_logs_by_hostname.py .\logs --dry-run
python rename_logs_by_hostname.py .\logs
python rename_logs_by_hostname.py .\10.114.1.17.log --dry-run
```

하위 폴더를 제외하고 선택한 폴더 바로 아래 파일만 처리하려면 `--no-recursive`를 사용합니다.

```powershell
python rename_logs_by_hostname.py .\logs --no-recursive
```

로그 파일과 config 파일이 다른 폴더에 있고, 파일명이 서로 같으면 `--config-dir`을 사용합니다.

```powershell
python rename_logs_by_hostname.py .\logs --config-dir .\configs --dry-run
python rename_logs_by_hostname.py .\logs --config-dir .\configs
```

지원하는 호스트네임 형식:

```text
hostname SW01
Hostname: SW01
set system host-name RT01
system name FW01
sysname CORE01
switchname MDS01
CORE01 uptime is 2 years, 3 weeks
```

## exe로 빌드

Python 없이 실행할 수 있는 단일 exe 파일은 PyInstaller로 만듭니다. 결과물은 `dist/` 폴더에 생깁니다.

```powershell
pip install pyinstaller
python -m PyInstaller --onefile rename_logs_by_hostname.py
```
