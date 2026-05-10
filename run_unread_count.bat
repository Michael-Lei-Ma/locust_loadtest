@echo off

set RUN_ID=%date:~0,4%%date:~5,2%%date:~8,2%_%time:~0,2%%time:~3,2%%time:~6,2%
set RUN_ID=%RUN_ID: =0%

set REPORT_DIR=reports\%RUN_ID%

mkdir %REPORT_DIR%


locust -f locustfile.py ^
--host http://10.255.101.162:11024 ^
--headless ^
--endpoint /support/message/getUnreadCount ^
--method get ^
--payload-module payloads.get_unread_count ^
--scenario ramp  ^
--start-users 50 ^
--step-users 10 ^
--step-interval 5 ^
--max-users 100 ^
--duration 30s ^
--stop-timeout 10 ^
--html %REPORT_DIR%\report.html ^
--csv %REPORT_DIR%\stats ^
--csv-full-history

REM --scenario steady ^
REM --steady-users 100 ^
REM --duration 30s ^

pause
