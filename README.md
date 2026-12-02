# Ludo en Red (TCP/IP)

Juego de Ludo para 2 a 4 jugadores en una red LAN, con arquitectura cliente-servidor sobre TCP.
Proyecto de **Redes de Comunicación de Datos** — UCAB, Escuela de Informática.

- **Servidor:** registra usuarios, valida el inicio de sesión, lleva el tablero y los turnos, tira los dados y tiene una ventana de administrador.
- **Cliente:** inicia sesión, se conecta al servidor por socket, permite tirar los dados y mover las fichas, y muestra el tablero y el estado del juego.
- **Tecnología:** Python 3, `socket` + `threading`, PySide6 (interfaz gráfica), SQLite (usuarios), PyInstaller (ejecutables).

---

## Índice

1. [Requisitos](#1-requisitos)
2. [Instalar el proyecto (una sola vez)](#2-instalar-el-proyecto-una-sola-vez)
3. [Probar en una sola PC](#3-probar-en-una-sola-pc)
4. [Cómo se juega](#4-cómo-se-juega)
5. [Generar los ejecutables (.exe)](#5-generar-los-ejecutables-exe)
6. [Demostración en la red LAN](#6-demostración-en-la-red-lan)
7. [Problemas frecuentes](#7-problemas-frecuentes)
8. [Estructura del proyecto](#8-estructura-del-proyecto)
9. [Protocolo y reglas](#9-protocolo-y-reglas)

---

## 1. Requisitos

| Equipo | Qué necesita |
| --- | --- |
| PC de desarrollo | Windows, **Python 3.10 o superior** y Git |
| Laptops de la demostración | Windows y `ClienteLudo.exe` (no necesitan Python) |
| Red | Un switch y un cable de red por laptop (o adaptador USB a Ethernet) |

Al instalar Python desde [python.org](https://www.python.org/downloads/), marca **"Add python.exe to PATH"**.

## 2. Instalar el proyecto (una sola vez)

Abre una terminal (en VS Code: **Terminal → New Terminal**) y ejecuta:

```bat
git clone <URL-del-repositorio>
cd <carpeta-del-repositorio>
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

> Si el repositorio tiene el código dentro de una carpeta `ludo`, entra a ella con `cd ludo` antes de crear el entorno.

Cada vez que abras una terminal nueva, solo hace falta activar el entorno:

```bat
.venv\Scripts\activate
```

Sabes que está activo cuando la línea empieza con `(.venv)`.
Si PowerShell no deja activarlo ("la ejecución de scripts está deshabilitada"), usa directamente `.venv\Scripts\python` en lugar de `python`.

**En VS Code:** pulsa `Ctrl+Shift+P` → *Python: Select Interpreter* → elige el que dice `.venv`. Así las terminales nuevas activan el entorno solas.

## 3. Probar en una sola PC

1. Abre el servidor:
   ```bat
   python iniciar_servidor.py
   ```
2. En la ventana del servidor, registra al menos 2 usuarios (nombre, apellido, login y clave) con **Agregar usuario**.
3. Abre otra terminal, activa el entorno y abre un cliente:
   ```bat
   python iniciar_cliente.py
   ```
4. En el cliente escribe `127.0.0.1` como IP del servidor, deja el puerto `5000` y entra con el primer usuario.
5. Repite el paso 3 y 4 con el segundo usuario (hasta 4 clientes).
6. En el servidor pulsa **Iniciar partida**.

Pruebas automáticas (29 pruebas del protocolo, la base de datos y las reglas):

```bat
python -m unittest -v
```

## 4. Cómo se juega

**Antes de la partida**

1. En el inicio de sesión, escribe la IP del servidor, tu usuario y tu clave, y elige un **avatar** (★ ♥ ♦ ♣ ♠ ☀ ☾ ♪). El cliente recuerda la IP, el usuario y el avatar para la próxima vez.
2. Al entrar llegas a la **sala de espera**: ves tu color y los 4 puestos de la partida, que se llenan a medida que se conectan los demás.
3. Cuando el administrador pulsa **Iniciar partida**, todos pasan al tablero. Al terminar, se vuelve a la sala para jugar otra.

**Durante la partida**

1. Cuando el panel dice **¡Es tu turno!**, pulsa **Tirar dados**.
2. Debajo de los dados aparece un botón por cada valor que puedes usar (los dos dados y los premios).
3. Elige un valor: tus fichas que se pueden mover con ese valor se marcan con un **aro dorado**.
4. Haz clic en una de ellas para moverla.

El registro de la derecha cuenta cada jugada y la lista de jugadores muestra de quién es el turno (▶) y cuántas fichas tiene cada uno en la meta.

## 5. Generar los ejecutables (.exe)

Haz doble clic en **`generar_exe.bat`** (o ejecútalo desde la terminal). Tarda uno o dos minutos y crea la carpeta `entrega`:

```
entrega/
  ServidorLudo.exe        servidor (va en la laptop servidor)
  ClienteLudo.exe         cliente (va en cada laptop jugador)
  usuarios.db             usuarios registrados (siempre junto a ServidorLudo.exe)
  preparar_servidor.bat   abre el puerto 5000 y el ping en el firewall
  ip_fija.bat             pone la IP fija de la demostración
  restaurar_ip.bat        devuelve la IP automática al terminar
```

- Abre `entrega\ServidorLudo.exe` y registra los usuarios de la demostración.
- Copia la carpeta `entrega` a un pendrive.
- Si Windows muestra **"Windows protegió su PC"**, pulsa **Más información → Ejecutar de todas formas** (el programa no tiene firma digital).
- Cada vez que cambie el código hay que volver a ejecutar `generar_exe.bat`.

## 6. Demostración en la red LAN

Se arma la misma topología del proyecto: todas las laptops conectadas por cable a un switch, con IPs fijas en la red `192.168.1.0/24`.

| Laptop | IP | Máscara | Abre |
| --- | --- | --- | --- |
| Servidor | 192.168.1.10 | 255.255.255.0 | `ServidorLudo.exe` |
| Clientes 1 a 4 | 192.168.1.11 a 192.168.1.14 | 255.255.255.0 | `ClienteLudo.exe` |

1. Conecta todas las laptops al switch con cable.
2. **Apaga el WiFi en todas**, para que el tráfico no se vaya por otra red.
3. En cada laptop, ejecuta `ip_fija.bat` con **clic derecho → Ejecutar como administrador**. Escribe el nombre del adaptador por cable (normalmente `Ethernet`) y el número de la laptop: `10` para el servidor, `11` a `14` para los clientes.
4. En la laptop servidor, ejecuta `preparar_servidor.bat` como administrador.
5. Desde cada cliente, comprueba la conexión en `cmd`:
   ```bat
   ping 192.168.1.10
   ```
6. Abre `ServidorLudo.exe` en la laptop servidor (si Windows pregunta por la red, pulsa **Permitir**).
7. Abre `ClienteLudo.exe` en cada cliente. La IP `192.168.1.10` ya viene puesta: solo se escribe el login y la clave.
8. En el servidor pulsa **Iniciar partida**.

**Al terminar:** ejecuta `restaurar_ip.bat` como administrador en cada laptop y vuelve a encender el WiFi.

**Plan B:** si un cliente no logra conectarse, puede abrir `ClienteLudo.exe` en la laptop servidor con la IP `127.0.0.1`.

## 7. Problemas frecuentes

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| `python` no se reconoce | Python no está en el PATH | Reinstalar Python marcando "Add python.exe to PATH" |
| `No module named PySide6` | El entorno no está activado o falta instalar | `.venv\Scripts\activate` y `pip install -r requirements.txt` |
| El `ping` no responde | Cable suelto, IP mal puesta o falta la regla de ping | Revisar cables, `ipconfig` y ejecutar `preparar_servidor.bat` |
| El ping responde pero el cliente dice "No se pudo conectar" | El firewall bloquea el puerto 5000 o el servidor no está abierto | Ejecutar `preparar_servidor.bat` como administrador y abrir el servidor |
| "timed out" en el cliente | La IP del servidor está mal escrita | Revisarla con `ipconfig` en la laptop servidor |
| "Login o clave incorrectos" | El usuario no está en ese `usuarios.db` | Registrarlo en la ventana del servidor |
| "Ese usuario ya está conectado" | Dos jugadores usan el mismo login | Cada jugador entra con un usuario distinto |
| "La partida ya comenzó" | Se intentó entrar con la partida en curso | **Detener partida**, conectar a todos y volver a iniciar |
| `ip_fija.bat` no cambia la IP | Nombre del adaptador mal escrito o sin permisos | Copiar el nombre exacto de la lista y abrirlo como administrador |
| El antivirus borra el `.exe` | Falso positivo de PyInstaller | Agregarlo como excepción |

## 8. Estructura del proyecto

```
ludo/
  comun/                  código compartido
    config.py               puerto TCP, colores, avatares, mínimo y máximo de jugadores
    estilo.py               tema claro fijo (también en modo oscuro de Windows) e ícono
    protocolo.py            tipos de mensaje, envío y lectura de mensajes JSON
    reglas.py               motor de reglas del Ludo (solo lo ejecuta el servidor)
  servidor/
    base_datos.py           usuarios en SQLite, claves con hash SHA-256
    red.py                  socket TCP, un hilo por cliente, control de la partida
    ventana_admin.py        ventana de administrador
    main.py
  cliente/
    red.py                  conexión TCP y hilo receptor
    ventana_login.py        pantalla de inicio de sesión (con selector de avatar)
    ventana_sala.py         sala de espera
    ventana_juego.py        tablero, dados y panel de estado
    ficha.py                colores de los jugadores y ficha con avatar
    fondo.py                fondo con el tablero desenfocado
    recursos/icono.ico      ícono de las ventanas y de los .exe
    main.py
  pruebas/                pruebas automáticas (unittest)
  iniciar_servidor.py     abre el servidor desde el código
  iniciar_cliente.py      abre el cliente desde el código
  generar_exe.bat         crea los .exe y la carpeta entrega
  preparar_servidor.bat   abre el firewall en la laptop servidor
  ip_fija.bat             IP fija para la demostración
  restaurar_ip.bat        devuelve la IP automática
  requirements.txt        librerías (PySide6 y PyInstaller)
```

## 9. Protocolo y reglas

**Protocolo.** Cliente y servidor se comunican por TCP en el puerto **5000**. Cada mensaje es un JSON en una sola línea terminado en `\n`, con el campo `tipo`:

| Cliente → Servidor | Servidor → Cliente |
| --- | --- |
| `LOGIN` (login, clave, avatar) | `LOGIN_OK` (color) / `LOGIN_FAIL` (motivo) |
| `TIRAR_DADO` | `LOBBY` (jugadores conectados) |
| `MOVER` (ficha, valor) | `INICIO_PARTIDA` |
| `SALIR` | `ESTADO` (tablero completo tras cada jugada) |
| | `MOVIMIENTO_INVALIDO`, `FIN_PARTIDA`, `PARTIDA_DETENIDA` |

El servidor es la única fuente de verdad: valida cada jugada con el motor de reglas y envía el estado completo a todos.

**Reglas del grupo.**

0. Se sortea quién empieza; después los turnos siguen en sentido horario.
1. Se sale de la casa con un 6.
2. Dos dados de 6 caras; cada dado se usa por separado (un 6 saca una ficha y el otro dado se juega normal).
3. Doble = se repite el lanzamiento. Al tercer doble seguido, la ficha más avanzada vuelve a casa y pasa el turno.
4. Comer una ficha rival la manda a su casa y da 5 pasos de premio. En las salidas no se come.
5. Dos fichas del mismo color en una casilla forman un bloqueo: nadie puede pasar.
6. Con doble, si el jugador tiene un bloqueo, debe romperlo primero.
7. Para entrar a la meta hace falta el número exacto.
8. Meter una ficha en la meta da 3 pasos de premio.
9. Gana quien mete primero sus 4 fichas.
