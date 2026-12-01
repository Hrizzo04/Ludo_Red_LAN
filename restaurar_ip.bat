@echo off
rem Devuelve el adaptador por cable a IP automatica (DHCP) despues de la demostracion.
rem Ejecutar con clic derecho > "Ejecutar como administrador".
net session >nul 2>&1
if errorlevel 1 (
    echo Haz clic derecho sobre este archivo y elige "Ejecutar como administrador".
    pause
    exit /b 1
)

netsh interface show interface
echo.
set /p ADAPTADOR=Escribe el nombre del adaptador POR CABLE (ej. Ethernet): 
netsh interface ipv4 set address name="%ADAPTADOR%" dhcp
echo.
echo Listo: el adaptador "%ADAPTADOR%" vuelve a recibir la IP automaticamente.
pause
