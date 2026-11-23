"""Modelo: productos y su repositorio en SQLite (tablas productos, marcas y proveedores).

Las vistas no saben que existe SQLite: solo llaman a los métodos de
RepositorioProductos y reciben objetos Producto.
"""
import math
from dataclasses import dataclass
from typing import List, Optional

from .base_datos import ahora, transaccion

UMBRAL_STOCK_BAJO = 5  # con esta existencia o menos se considera "stock bajo"

DISPONIBLE = "disponible"
STOCK_BAJO = "bajo"
AGOTADO = "agotado"

# Poner en False cuando la clienta empiece a capturar sus productos reales.
CARGAR_DATOS_DE_PRUEBA = True


@dataclass
class Producto:
    id: int                 # id_producto (0 = todavía no se guarda)
    codigo: str             # codigo_barras (puede ir vacío)
    nombre: str             # nombre_produ
    descripcion: str
    id_marca: int
    precio: float           # precio_venta
    existencia: int         # stock_produ
    marca: str = ""         # nombre de la marca (solo para mostrar)
    proveedor: str = ""     # nombre del proveedor (solo para mostrar)

    @property
    def estado(self) -> str:
        if self.existencia <= 0:
            return AGOTADO
        if self.existencia <= UMBRAL_STOCK_BAJO:
            return STOCK_BAJO
        return DISPONIBLE

    @property
    def con_alerta(self) -> bool:
        return self.estado != DISPONIBLE


@dataclass(frozen=True)
class OpcionMarca:
    id: int
    nombre: str
    proveedor: str

    @property
    def etiqueta(self) -> str:
        return f"{self.nombre} · {self.proveedor}"


_SELECT = """
    SELECT p.*, m.nombre_marca, pr.nombre_prove
    FROM productos p
    JOIN marcas m       ON m.id_marca = p.id_marca
    JOIN proveedores pr ON pr.id_proveedor = m.id_proveedor
"""


def _a_producto(f) -> Producto:
    return Producto(id=f["id_producto"], codigo=f["codigo_barras"] or "",
                    nombre=f["nombre_produ"], descripcion=f["descripcion"],
                    id_marca=f["id_marca"], precio=f["precio_venta"],
                    existencia=f["stock_produ"], marca=f["nombre_marca"],
                    proveedor=f["nombre_prove"])


class RepositorioProductos:
    def __init__(self):
        if CARGAR_DATOS_DE_PRUEBA:
            self._cargar_datos_de_prueba()

    # ---- Consultas ----
    def obtener(self, id_producto: int) -> Optional[Producto]:
        with transaccion() as bd:
            f = bd.execute(_SELECT + " WHERE p.id_producto = ?", (id_producto,)).fetchone()
        return _a_producto(f) if f else None

    def obtener_por_codigo(self, codigo: str) -> Optional[Producto]:
        """Busca por código de barras exacto (lo que manda el lector)."""
        codigo = codigo.strip()
        if not codigo:
            return None
        with transaccion() as bd:
            f = bd.execute(_SELECT + " WHERE p.codigo_barras = ? AND p.estatus = 1",
                           (codigo,)).fetchone()
        return _a_producto(f) if f else None

    def buscar(self, texto: str = "", id_marca: Optional[int] = None) -> List[Producto]:
        """Productos activos que coinciden con el texto (código, nombre, descripción,
        marca o proveedor) y, opcionalmente, de una marca."""
        condiciones, valores = ["p.estatus = 1"], []
        texto = texto.strip()
        if texto:
            patron = f"%{texto}%"
            condiciones.append("(p.codigo_barras LIKE ? OR p.nombre_produ LIKE ? OR "
                               "p.descripcion LIKE ? OR m.nombre_marca LIKE ? OR "
                               "pr.nombre_prove LIKE ?)")
            valores += [patron] * 5
        if id_marca:
            condiciones.append("p.id_marca = ?")
            valores.append(id_marca)
        sql = _SELECT + " WHERE " + " AND ".join(condiciones) + " ORDER BY p.nombre_produ"
        with transaccion() as bd:
            return [_a_producto(f) for f in bd.execute(sql, valores)]

    def marcas(self) -> List[OpcionMarca]:
        with transaccion() as bd:
            filas = bd.execute(
                """SELECT m.id_marca, m.nombre_marca, pr.nombre_prove
                   FROM marcas m JOIN proveedores pr ON pr.id_proveedor = m.id_proveedor
                   WHERE pr.estatus = 1
                   ORDER BY m.nombre_marca""").fetchall()
        return [OpcionMarca(f["id_marca"], f["nombre_marca"], f["nombre_prove"]) for f in filas]

    def en_alerta(self) -> List[Producto]:
        """Productos activos agotados o con stock bajo: primero los que tienen menos piezas."""
        with transaccion() as bd:
            filas = bd.execute(_SELECT + " WHERE p.estatus = 1 AND p.stock_produ <= ? "
                               "ORDER BY p.stock_produ, p.nombre_produ",
                               (UMBRAL_STOCK_BAJO,)).fetchall()
        return [_a_producto(f) for f in filas]

    def reporte(self, id_proveedor: Optional[int] = None) -> List[Producto]:
        """Todos los productos activos (incluye agotados) ordenados por proveedor y marca."""
        donde, valores = "WHERE p.estatus = 1", []
        if id_proveedor:
            donde += " AND pr.id_proveedor = ?"
            valores.append(id_proveedor)
        with transaccion() as bd:
            filas = bd.execute(_SELECT + f" {donde} ORDER BY pr.nombre_prove, m.nombre_marca, "
                               "p.nombre_produ", valores).fetchall()
        return [_a_producto(f) for f in filas]

    def proveedores(self) -> List[tuple]:
        """[(id_proveedor, nombre)] de los proveedores activos."""
        with transaccion() as bd:
            return [(f["id_proveedor"], f["nombre_prove"]) for f in bd.execute(
                "SELECT id_proveedor, nombre_prove FROM proveedores WHERE estatus = 1 "
                "ORDER BY nombre_prove")]

    def con_alerta(self) -> int:
        """Cuántos productos activos están agotados o con stock bajo."""
        with transaccion() as bd:
            return bd.execute(
                "SELECT COUNT(*) FROM productos WHERE estatus = 1 AND stock_produ <= ?",
                (UMBRAL_STOCK_BAJO,)).fetchone()[0]

    # ---- Cambios ----
    def guardar(self, producto: Producto, nuevo: bool, id_empleado: int) -> None:
        """Alta (nuevo=True) o edición. Si cambia la existencia, queda registrado en
        movimientos_inventario. Lanza ValueError con un mensaje legible."""
        self._validar(producto)
        codigo = producto.codigo.strip() or None
        with transaccion() as bd:
            if codigo:
                otro = bd.execute(
                    "SELECT nombre_produ FROM productos WHERE codigo_barras = ? AND id_producto != ?",
                    (codigo, producto.id)).fetchone()
                if otro:
                    raise ValueError(f"El código {codigo} ya lo tiene «{otro['nombre_produ']}».")

            if nuevo:
                cursor = bd.execute(
                    """INSERT INTO productos (id_marca, nombre_produ, descripcion, precio_venta,
                                              stock_produ, codigo_barras)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (producto.id_marca, producto.nombre, producto.descripcion,
                     producto.precio, producto.existencia, codigo))
                producto.id = cursor.lastrowid
                cambio, tipo, nota = producto.existencia, "entrada", "Alta del producto"
            else:
                anterior = bd.execute("SELECT stock_produ FROM productos WHERE id_producto = ?",
                                      (producto.id,)).fetchone()
                if anterior is None:
                    raise ValueError("El producto ya no existe.")
                bd.execute(
                    """UPDATE productos SET id_marca = ?, nombre_produ = ?, descripcion = ?,
                              precio_venta = ?, stock_produ = ?, codigo_barras = ?
                       WHERE id_producto = ?""",
                    (producto.id_marca, producto.nombre, producto.descripcion, producto.precio,
                     producto.existencia, codigo, producto.id))
                cambio = producto.existencia - anterior["stock_produ"]
                tipo, nota = "ajuste", "Ajuste desde el formulario de Productos"

            if cambio:
                bd.execute(
                    """INSERT INTO movimientos_inventario
                           (id_producto, id_empleado, tipo, cantidad, fecha_hora, observaciones)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (producto.id, id_empleado, tipo, cambio, ahora(), nota))

    @staticmethod
    def _validar(p: Producto) -> None:
        if not p.nombre:
            raise ValueError("Escribe el nombre del producto.")
        if not p.id_marca:
            raise ValueError("Elige la marca del producto.")
        if not math.isfinite(p.precio) or p.precio <= 0:
            raise ValueError("El precio debe ser mayor que cero.")
        if p.existencia < 0:
            raise ValueError("La existencia no puede ser negativa.")

    # ---- Datos de prueba ----
    @staticmethod
    def _cargar_datos_de_prueba() -> None:
        """Solo si la base está vacía: un par de proveedores, marcas y productos."""
        with transaccion() as bd:
            if bd.execute("SELECT 1 FROM proveedores").fetchone():
                return
            admin = bd.execute(
                "SELECT id_empleado FROM empleados WHERE rol = 'Administrador' LIMIT 1").fetchone()
            fecha = ahora()

            def proveedor(nombre):
                return bd.execute("INSERT INTO proveedores (nombre_prove, fecha_ingreso) "
                                  "VALUES (?, ?)", (nombre, fecha[:10])).lastrowid

            def marca(id_prov, nombre):
                return bd.execute("INSERT INTO marcas (id_proveedor, nombre_marca) "
                                  "VALUES (?, ?)", (id_prov, nombre)).lastrowid

            ana = proveedor("Ana López (prueba)")
            beto = proveedor("Beto Ramírez (prueba)")
            m_textil = marca(ana, "Hilos Ana")
            m_accesorios = marca(ana, "Detalles Ana")
            m_calzado = marca(beto, "Pasos BR")

            productos = [
                (m_textil, "Camisa Deportiva M", "Algodón, talla M", 320.00, 24, "7500000000011"),
                (m_textil, "Pantalón Mezclilla", "Corte recto", 550.00, 12, "7500000000028"),
                (m_calzado, "Tenis Running", "Talla 26", 1200.00, 6, "7500000000035"),
                (m_accesorios, "Llavero artesanal", "Madera pintada", 60.00, 4, "7500000000042"),
                (m_accesorios, "Gorra Negra", "Ajustable", 250.00, 0, "7500000000059"),
            ]
            for id_marca, nombre, desc, precio, stock, codigo in productos:
                id_prod = bd.execute(
                    """INSERT INTO productos (id_marca, nombre_produ, descripcion, precio_venta,
                                              stock_produ, codigo_barras)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (id_marca, nombre, desc, precio, stock, codigo)).lastrowid
                if admin and stock:
                    bd.execute(
                        """INSERT INTO movimientos_inventario
                               (id_producto, id_empleado, tipo, cantidad, fecha_hora, observaciones)
                           VALUES (?, ?, 'entrada', ?, ?, 'Inventario inicial (datos de prueba)')""",
                        (id_prod, admin["id_empleado"], stock, fecha))
