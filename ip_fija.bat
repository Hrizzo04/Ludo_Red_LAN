@echo off
rem Pone una IP fija en el adaptador de red por cable, como en la topologia de Packet Tracer.
rem Ejecutar con clic derecho > "Ejecutar como administrador".
net session >nul 2>&1
if errorlevel 1 (
    echo Haz clic derecho sobre este archivo y elige "Ejecutar como administrador".
    pause
    exit /b 1
)

echo Adaptadores de red de esta laptop:
netsh interface show interface
echo.
set /p ADAPTADOR=Escribe el nombre del adaptador POR CABLE (ej. Ethernet): 
set /p NUM=Numero de esta laptop (10 = servidor, 11 a 14 = clientes): 

netsh interface ipv4 set address name="%ADAPTADOR%" static 192.168.1.%NUM% 255.255.255.0
if errorlevel 1 (
    echo No se pudo cambiar la IP. Revisa el nombre del adaptador.
    pause
    exit /b 1
)

echo.
echo Listo: esta laptop ahora es 192.168.1.%NUM% / 255.255.255.0
echo Recuerda apagar el WiFi durante la demostracion.
pause
