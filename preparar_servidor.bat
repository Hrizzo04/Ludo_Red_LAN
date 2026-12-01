@echo off
rem Abre el puerto del juego y el ping en el Firewall de Windows de la PC SERVIDOR.
rem Ejecutar con clic derecho > "Ejecutar como administrador".
net session >nul 2>&1
if errorlevel 1 (
    echo Haz clic derecho sobre este archivo y elige "Ejecutar como administrador".
    pause
    exit /b 1
)

netsh advfirewall firewall delete rule name="Ludo TCP 5000" >nul 2>&1
netsh advfirewall firewall add rule name="Ludo TCP 5000" dir=in action=allow protocol=TCP localport=5000 profile=any
netsh advfirewall firewall delete rule name="Ludo Ping" >nul 2>&1
netsh advfirewall firewall add rule name="Ludo Ping" dir=in action=allow protocol=icmpv4:8,any profile=any

echo.
echo Firewall listo (puerto TCP 5000 y ping abiertos).
echo Escribe esta IP en los clientes:
ipconfig | findstr /i "IPv4"
echo.
pause
