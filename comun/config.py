"""Constantes compartidas por el servidor y el cliente."""

PUERTO = 5000                  # Puerto TCP del juego (abrirlo en el Firewall del servidor)
IP_SERVIDOR_DEFECTO = "192.168.1.10"

MIN_JUGADORES = 2
MAX_JUGADORES = 4

# Orden en que se asignan los colores a los jugadores que inician sesion
COLORES = ["rojo", "verde", "amarillo", "azul"]

# Avatares que puede elegir cada jugador (simbolos que trae cualquier Windows)
AVATARES = ["★", "♥", "♦", "♣", "♠", "☀", "☾", "♪"]
NOMBRES_AVATARES = ["Estrella", "Corazón", "Diamante", "Trébol", "Pica", "Sol", "Luna", "Nota"]
