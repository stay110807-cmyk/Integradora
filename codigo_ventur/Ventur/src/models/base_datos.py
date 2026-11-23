"""Modelo: conexión a SQLite y creación de las tablas (diseño revisado en DBeaver).

La base vive en un solo archivo, ventur.db:
  - En la tableta: en la carpeta privada de la app (Flet la indica con
    FLET_APP_STORAGE_DATA), así no se borra al actualizar el APK.
  - En la computadora: en la carpeta datos/ junto a src/.

Cada operación abre su propia conexión con `transaccion()`. Así no hay problemas
con los hilos de Flet y, si algo falla a la mitad, no se guarda nada a medias.
"""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

# Cambios agregados al diseño de papel/DBeaver (acordados con el equipo):
#   empleados: usuario, contrasena_hash, sal, activo  -> para el inicio de sesión
#   notificaciones: se eliminó (la clienta no quiere avisos de ventas, nov 2026)
# Convención de movimientos_inventario.cantidad: positivo entra, negativo sale.
ESQUEMA = """
CREATE TABLE IF NOT EXISTS proveedores (
    id_proveedor   INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_prove   TEXT    NOT NULL,
    fecha_ingreso  TEXT    NOT NULL,
    estatus        INTEGER NOT NULL DEFAULT 1          -- 1 activo, 0 baja
);

CREATE TABLE IF NOT EXISTS proveedores_contactos (
    id_contacto    INTEGER PRIMARY KEY AUTOINCREMENT,
    id_proveedor   INTEGER NOT NULL REFERENCES proveedores(id_proveedor),
    tipo_contacto  TEXT    NOT NULL,                   -- teléfono, correo, WhatsApp...
    contacto       TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS marcas (
    id_marca       INTEGER PRIMARY KEY AUTOINCREMENT,
    id_proveedor   INTEGER NOT NULL REFERENCES proveedores(id_proveedor),
    nombre_marca   TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS productos (
    id_producto    INTEGER PRIMARY KEY AUTOINCREMENT,
    id_marca       INTEGER NOT NULL REFERENCES marcas(id_marca),
    nombre_produ   TEXT    NOT NULL,
    descripcion    TEXT    NOT NULL DEFAULT '',
    precio_venta   REAL    NOT NULL CHECK (precio_venta > 0),
    stock_produ    INTEGER NOT NULL DEFAULT 0 CHECK (stock_produ >= 0),
    codigo_barras  TEXT    UNIQUE,                     -- opcional, pero no se repite
    estatus        INTEGER NOT NULL DEFAULT 1          -- 1 activo, 0 baja
);

CREATE TABLE IF NOT EXISTS empleados (
    id_empleado     INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_empleado TEXT    NOT NULL,
    rol             TEXT    NOT NULL CHECK (rol IN ('Administrador', 'Empleado')),
    telefono        TEXT,
    correo          TEXT,
    direccion       TEXT,
    usuario         TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    contrasena_hash TEXT    NOT NULL,
    sal             TEXT    NOT NULL,
    activo          INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS movimientos_inventario (
    id_movimiento  INTEGER PRIMARY KEY AUTOINCREMENT,
    id_producto    INTEGER NOT NULL REFERENCES productos(id_producto),
    id_empleado    INTEGER NOT NULL REFERENCES empleados(id_empleado),
    tipo           TEXT    NOT NULL CHECK (tipo IN ('entrada', 'salida', 'ajuste', 'venta')),
    cantidad       INTEGER NOT NULL,
    fecha_hora     TEXT    NOT NULL,
    observaciones  TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS ventas (
    id_venta           INTEGER PRIMARY KEY AUTOINCREMENT,
    id_empleado        INTEGER NOT NULL REFERENCES empleados(id_empleado),
    fecha_hora         TEXT    NOT NULL,
    forma_pago         TEXT    NOT NULL CHECK (forma_pago IN ('efectivo', 'tarjeta')),
    porcentaje_tarjeta REAL    NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS pagos_proveedores (
    id_pago        INTEGER PRIMARY KEY AUTOINCREMENT,
    id_proveedor   INTEGER NOT NULL REFERENCES proveedores(id_proveedor),
    id_empleado    INTEGER NOT NULL REFERENCES empleados(id_empleado),
    fecha_pago     TEXT    NOT NULL,
    periodo_inicio TEXT    NOT NULL,
    periodo_fin    TEXT    NOT NULL,
    monto_total    REAL    NOT NULL
);

CREATE TABLE IF NOT EXISTS detalle_venta (
    id_detalle      INTEGER PRIMARY KEY AUTOINCREMENT,
    id_venta        INTEGER NOT NULL REFERENCES ventas(id_venta),
    id_producto     INTEGER NOT NULL REFERENCES productos(id_producto),
    id_pago         INTEGER REFERENCES pagos_proveedores(id_pago),  -- NULL = aún no se le paga
    cantidad        INTEGER NOT NULL CHECK (cantidad > 0),
    precio_unitario REAL    NOT NULL,
    monto_proveedor REAL    NOT NULL
);
"""


def _ruta_base() -> Path:
    carpeta = os.getenv("FLET_APP_STORAGE_DATA")
    if carpeta:
        ruta = Path(carpeta)
    else:
        ruta = Path(__file__).resolve().parents[2] / "datos"   # .../Ventur/datos
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta / "ventur.db"


RUTA_BD = _ruta_base()


def ahora() -> str:
    """Fecha y hora local en texto, ej. '2026-11-22 12:40:05'."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def transaccion():
    """Uso:  with transaccion() as bd: bd.execute(...)
    Al salir sin errores guarda (commit); si hay una excepción, deshace todo."""
    bd = sqlite3.connect(RUTA_BD, timeout=10)
    bd.row_factory = sqlite3.Row
    bd.execute("PRAGMA foreign_keys = ON")
    try:
        yield bd
        bd.commit()
    except Exception:
        bd.rollback()
        raise
    finally:
        bd.close()


def inicializar() -> None:
    """Crea las tablas que falten y aplica los cambios pendientes a bases viejas.
    Se puede llamar cada vez que abre la app."""
    with transaccion() as bd:
        bd.executescript(ESQUEMA)
    _migrar_rol_duena()
    _quitar_notificaciones()


def _quitar_notificaciones() -> None:
    """Noviembre 2026: la clienta decidió no recibir avisos de ventas, así que la tabla
    notificaciones ya no existe. En bases viejas se borra (solo tenía avisos pendientes
    que se generaban solos; las ventas no se tocan)."""
    with transaccion() as bd:
        bd.execute("DROP TABLE IF EXISTS notificaciones")


def _migrar_rol_duena() -> None:
    """Noviembre 2026: el rol 'Dueña' pasó a llamarse 'Administrador'.

    SQLite no deja modificar un CHECK, así que la tabla empleados se reconstruye
    (procedimiento recomendado por SQLite) copiando todos los datos. Solo se hace
    una vez: si la tabla ya acepta 'Administrador', no hace nada."""
    bd = sqlite3.connect(RUTA_BD, timeout=10)
    try:
        sql = bd.execute("SELECT sql FROM sqlite_master WHERE name = 'empleados'").fetchone()[0]
        if "'Dueña'" not in sql:
            return
        bd.execute("PRAGMA foreign_keys = OFF")   # fuera de la transacción, a propósito
        with bd:                                  # una sola transacción: todo o nada
            crear = ESQUEMA[ESQUEMA.index("CREATE TABLE IF NOT EXISTS empleados"):
                            ESQUEMA.index("CREATE TABLE IF NOT EXISTS movimientos_inventario")]
            bd.execute(crear.replace("IF NOT EXISTS empleados", "empleados_nuevo", 1))
            bd.execute("""INSERT INTO empleados_nuevo
                              SELECT id_empleado, nombre_empleado,
                                     CASE rol WHEN 'Dueña' THEN 'Administrador' ELSE rol END,
                                     telefono, correo, direccion, usuario, contrasena_hash,
                                     sal, activo
                              FROM empleados""")
            bd.execute("DROP TABLE empleados")
            bd.execute("ALTER TABLE empleados_nuevo RENAME TO empleados")
            if bd.execute("PRAGMA foreign_key_check").fetchone():
                raise RuntimeError("La migración de empleados dejó referencias rotas.")
    finally:
        bd.execute("PRAGMA foreign_keys = ON")
        bd.close()
