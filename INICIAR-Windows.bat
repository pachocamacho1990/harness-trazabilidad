@echo off
chcp 65001 >nul
cd /d "%~dp0"
where claude >nul 2>nul || (echo No se encontro Claude Code. Instalalo y vuelve a intentar. & pause & exit /b 1)
for %%P in (python py python3) do (
  %%P -c "import sys;sys.exit(sys.version_info<(3,9))" >nul 2>nul && (
    %%P configurar.py
    goto abrir
  )
)
echo No se encontro Python 3.9 o superior. Instalalo desde python.org y marca "Add to PATH".
pause
exit /b 1
:abrir
call claude "/empezar"
pause
