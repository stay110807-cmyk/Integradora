"""Modelo: copias de seguridad de ventur.db (módulo Respaldo y restauración).

Se usa la función backup() de sqlite3, que copia la base de forma segura aunque
la app la esté usando. Los respaldos se guardan en la carpeta respaldos/, junto a
ventur.db.
"""
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List

from .base_datos import RUTA_BD, inicializar

CARPETA_RESPALDOS = RUTA_BD.parent / "respaldos"
MAXIMO_RESPALDOS = 30          # los más viejos se borran solos
_FORMATO = "%Y-%m-%d_%H-%M-%S"
_TABLAS_NECESARIAS = {"empleados", "productos", "ventas", "detalle_venta"}


@dataclass
class Respaldo:
    ruta: Path
    fecha: datetime
    tamano_kb: float
    automatico: bool       # True = se hizo solo antes de una restauración

    @property
    def fecha_texto(self) -> str:
        return self.fecha.strftime("%d/%m/%Y %H:%M:%S")


def _copiar(origen: Path, destino: Path) -> None:
    fuente = sqlite3.connect(origen)
    copia = sqlite3.connect(destino)
    try:
        fuente.backup(copia)
    finally:
        copia.close()
        fuente.close()


class RepositorioRespaldos:
    def crear(self, automatico: bool = False) -> Respaldo:
        CARPETA_RESPALDOS.mkdir(parents=True, exist_ok=True)
        ahora = datetime.now()
        sufijo = "_auto" if automatico else ""
        ruta = CARPETA_RESPALDOS / f"ventur_{ahora.strftime(_FORMATO)}{sufijo}.db"
        contador = 1
        while ruta.exists():                     # dos respaldos en el mismo segundo
            ruta = ruta.with_name(f"{ruta.stem}_{contador}.db")
            contador += 1
        _copiar(RUTA_BD, ruta)
        self._limpiar_viejos()
        return self._leer(ruta)

    def listar(self) -> List[Respaldo]:
        if not CARPETA_RESPALDOS.exists():
            return []
        respaldos = [self._leer(r) for r in CARPETA_RESPALDOS.glob("ventur_*.db")]
        return sorted(respaldos, key=lambda r: r.fecha, reverse=True)

    def restaurar(self, ruta: Path) -> None:
        """Reemplaza la base actual por el respaldo. Antes guarda un respaldo automático
        de cómo estaba, por si te equivocas de archivo. Lanza ValueError si el archivo
        no es un respaldo válido."""
        ruta = Path(ruta)
        if not ruta.exists():
            raise ValueError("Ese respaldo ya no existe.")
        try:
            prueba = sqlite3.connect(f"file:{ruta.as_posix()}?mode=ro", uri=True)
            try:
                tablas = {f[0] for f in prueba.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'")}
                integridad = prueba.execute("PRAGMA integrity_check").fetchone()[0]
            finally:
                prueba.close()
        except sqlite3.DatabaseError:
            raise ValueError("El archivo está dañado o no es una base de Ventur.") from None
        if not _TABLAS_NECESARIAS <= tablas or integridad != "ok":
            raise ValueError("El archivo está dañado o no es una base de Ventur.")

        self.crear(automatico=True)
        _copiar(ruta, RUTA_BD)
        # Un respaldo viejo puede tener la estructura anterior (rol 'Dueña', tabla de
        # notificaciones...): se le aplican las mismas actualizaciones que al abrir la app.
        inicializar()

    @staticmethod
    def _leer(ruta: Path) -> Respaldo:
        partes = ruta.stem.split("_")          # ventur, fecha, hora, [auto], [n]
        try:
            fecha = datetime.strptime(f"{partes[1]}_{partes[2]}", _FORMATO)
        except (IndexError, ValueError):
            fecha = datetime.fromtimestamp(ruta.stat().st_mtime)
        return Respaldo(ruta, fecha, round(ruta.stat().st_size / 1024, 1), "auto" in partes)

    def _limpiar_viejos(self) -> None:
        for viejo in self.listar()[MAXIMO_RESPALDOS:]:
            viejo.ruta.unlink(missing_ok=True)
