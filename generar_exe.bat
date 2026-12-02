@echo off
rem Genera ServidorLudo.exe y ClienteLudo.exe y los deja en la carpeta "entrega"
cd /d "%~dp0"
call .venv\Scripts\activate.bat || (echo No se encontro el entorno .venv & pause & exit /b 1)

pyinstaller --noconfirm --onefile --windowed --icon cliente\recursos\icono.ico --name ServidorLudo iniciar_servidor.py || goto error
pyinstaller --noconfirm --onefile --windowed --icon cliente\recursos\icono.ico --name ClienteLudo iniciar_cliente.py || goto error

if not exist entrega mkdir entrega
copy /Y dist\ServidorLudo.exe entrega\ >nul
copy /Y dist\ClienteLudo.exe entrega\ >nul
copy /Y preparar_servidor.bat entrega\ >nul
copy /Y ip_fija.bat entrega\ >nul
copy /Y restaurar_ip.bat entrega\ >nul
rem Usuarios ya registrados: se copian solo si la entrega aun no tiene los suyos
if exist servidor\usuarios.db if not exist entrega\usuarios.db copy servidor\usuarios.db entrega\ >nul

echo.
echo Listo: copia la carpeta "entrega" al pendrive.
pause
exit /b 0

:error
echo.
echo Hubo un error al generar los ejecutables.
pause
exit /b 1
