import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS proveedores (
    id_proveedor   INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_prove   TEXT    NOT NULL,
    fecha_ingreso  TEXT    NOT NULL,
    estatus        INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS proveedores_contactos (
    id_contacto    INTEGER PRIMARY KEY AUTOINCREMENT,
    id_proveedor   INTEGER NOT NULL REFERENCES proveedores(id_proveedor),
    tipo_contacto  TEXT    NOT NULL,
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
    codigo_barras  TEXT    UNIQUE,
    estatus        INTEGER NOT NULL DEFAULT 1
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
    forma_pago         TEXT    NOT NULL CHECK (forma_pago IN ('efectivo', 'transferencia', 'tarjeta')),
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
    id_pago         INTEGER REFERENCES pagos_proveedores(id_pago),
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
        ruta = Path(__file__).resolve().parents[2] / "datos"
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta / "ventur.db"


RUTA_BD = _ruta_base()


def ahora() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def transaccion():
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
    with transaccion() as bd:
        bd.executescript(ESQUEMA)
    _migrar_rol_duena()
    _quitar_notificaciones()
    _quitar_cuentas_proveedor()
    _agregar_transferencia()


def _quitar_cuentas_proveedor() -> None:
    with transaccion() as bd:
        bd.execute("DROP INDEX IF EXISTS proveedores_usuario")
        columnas = {f["name"] for f in bd.execute("PRAGMA table_info(proveedores)")}
        for columna in ("usuario", "contrasena_hash", "sal"):
            if columna in columnas:
                bd.execute(f"ALTER TABLE proveedores DROP COLUMN {columna}")


def _quitar_notificaciones() -> None:
    with transaccion() as bd:
        bd.execute("DROP TABLE IF EXISTS notificaciones")


def _agregar_transferencia() -> None:
    bd = sqlite3.connect(RUTA_BD, timeout=10)
    try:
        sql = bd.execute("SELECT sql FROM sqlite_master WHERE name = 'ventas'").fetchone()[0]
        if "'transferencia'" in sql:
            return
        bd.execute("PRAGMA foreign_keys = OFF")
        with bd:
            crear = ESQUEMA[ESQUEMA.index("CREATE TABLE IF NOT EXISTS ventas"):
                            ESQUEMA.index("CREATE TABLE IF NOT EXISTS pagos_proveedores")]
            bd.execute(crear.replace("IF NOT EXISTS ventas", "ventas_nueva", 1))
            bd.execute("""INSERT INTO ventas_nueva (id_venta, id_empleado, fecha_hora, forma_pago,
                                                    porcentaje_tarjeta)
                              SELECT id_venta, id_empleado, fecha_hora, forma_pago,
                                     porcentaje_tarjeta FROM ventas""")
            bd.execute("DROP TABLE ventas")
            bd.execute("ALTER TABLE ventas_nueva RENAME TO ventas")
            if bd.execute("PRAGMA foreign_key_check").fetchone():
                raise RuntimeError("La migración de ventas dejó referencias rotas.")
    finally:
        bd.execute("PRAGMA foreign_keys = ON")
        bd.close()


def _migrar_rol_duena() -> None:
    bd = sqlite3.connect(RUTA_BD, timeout=10)
    try:
        sql = bd.execute("SELECT sql FROM sqlite_master WHERE name = 'empleados'").fetchone()[0]
        if "'Dueña'" not in sql:
            return
        bd.execute("PRAGMA foreign_keys = OFF")
        with bd:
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
