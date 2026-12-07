import math
from dataclasses import dataclass
from typing import List, Optional

from .base_datos import ahora, transaccion

UMBRAL_STOCK_BAJO = 5
MAX_PIEZAS = 999
MAX_PRECIO = 99_999.99

DISPONIBLE = "disponible"
STOCK_BAJO = "bajo"
AGOTADO = "agotado"



class Producto:
    """Producto del bazar. Sus atributos son privados (ENCAPSULAMIENTO): se leen con los
    getters (@property) y solo cambian por el constructor o por los setters."""

    def __init__(self, id: int, codigo: str, nombre: str, descripcion: str, id_marca: int,
                 precio: float, existencia: int, marca: str = "", proveedor: str = "",
                 activo: bool = True):
        self.__id = id
        self.__codigo = codigo
        self.__nombre = nombre
        self.__descripcion = descripcion
        self.__id_marca = id_marca
        self.__precio = precio
        self.__existencia = existencia
        self.__marca = marca
        self.__proveedor = proveedor
        self.__activo = activo

    @property
    def id(self) -> int:
        return self.__id

    @id.setter
    def id(self, valor: int) -> None:
        if self.__id:
            raise ValueError("El producto ya tiene un id asignado.")
        self.__id = valor

    @property
    def codigo(self) -> str:
        return self.__codigo

    @property
    def nombre(self) -> str:
        return self.__nombre

    @property
    def descripcion(self) -> str:
        return self.__descripcion

    @property
    def id_marca(self) -> int:
        return self.__id_marca

    @property
    def precio(self) -> float:
        return self.__precio

    @precio.setter
    def precio(self, valor: float) -> None:
        if valor <= 0 or valor > MAX_PRECIO:
            raise ValueError(f"El precio debe estar entre $0.01 y ${MAX_PRECIO:,.2f}.")
        self.__precio = valor

    @property
    def existencia(self) -> int:
        return self.__existencia

    @existencia.setter
    def existencia(self, valor: int) -> None:
        if valor < 0 or valor > MAX_PIEZAS:
            raise ValueError(f"La existencia debe estar entre 0 y {MAX_PIEZAS} piezas.")
        self.__existencia = valor

    @property
    def marca(self) -> str:
        return self.__marca

    @property
    def proveedor(self) -> str:
        return self.__proveedor

    @property
    def activo(self) -> bool:
        return self.__activo

    def __repr__(self) -> str:
        return f"Producto(id={self.id}, nombre={self.nombre!r}, existencia={self.existencia})"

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
                    proveedor=f["nombre_prove"], activo=bool(f["estatus"]))


class RepositorioProductos:
    def obtener(self, id_producto: int) -> Optional[Producto]:
        with transaccion() as bd:
            f = bd.execute(_SELECT + " WHERE p.id_producto = ?", (id_producto,)).fetchone()
        return _a_producto(f) if f else None

    def obtener_por_codigo(self, codigo: str) -> Optional[Producto]:
        codigo = codigo.strip()
        if not codigo:
            return None
        with transaccion() as bd:
            f = bd.execute(_SELECT + " WHERE p.codigo_barras = ? AND p.estatus = 1",
                           (codigo,)).fetchone()
        return _a_producto(f) if f else None

    def buscar(self, texto: str = "", id_marca: Optional[int] = None,
               activos: bool = True) -> List[Producto]:
        condiciones, valores = ["p.estatus = ?"], [1 if activos else 0]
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

    def de_proveedor(self, id_proveedor: int) -> List[Producto]:
        with transaccion() as bd:
            filas = bd.execute(_SELECT + " WHERE pr.id_proveedor = ? AND p.estatus = 1 "
                               "ORDER BY m.nombre_marca, p.nombre_produ",
                               (id_proveedor,)).fetchall()
        return [_a_producto(f) for f in filas]

    def cambiar_activo(self, id_producto: int, activo: bool) -> None:
        with transaccion() as bd:
            bd.execute("UPDATE productos SET estatus = ? WHERE id_producto = ?",
                       (1 if activo else 0, id_producto))

    def marcas(self) -> List[OpcionMarca]:
        with transaccion() as bd:
            filas = bd.execute(
                """SELECT m.id_marca, m.nombre_marca, pr.nombre_prove
                   FROM marcas m JOIN proveedores pr ON pr.id_proveedor = m.id_proveedor
                   WHERE pr.estatus = 1
                   ORDER BY m.nombre_marca""").fetchall()
        return [OpcionMarca(f["id_marca"], f["nombre_marca"], f["nombre_prove"]) for f in filas]

    def en_alerta(self) -> List[Producto]:
        with transaccion() as bd:
            filas = bd.execute(_SELECT + " WHERE p.estatus = 1 AND p.stock_produ <= ? "
                               "ORDER BY p.stock_produ, p.nombre_produ",
                               (UMBRAL_STOCK_BAJO,)).fetchall()
        return [_a_producto(f) for f in filas]

    def reporte(self, id_proveedor: Optional[int] = None) -> List[Producto]:
        donde, valores = "WHERE p.estatus = 1", []
        if id_proveedor:
            donde += " AND pr.id_proveedor = ?"
            valores.append(id_proveedor)
        with transaccion() as bd:
            filas = bd.execute(_SELECT + f" {donde} ORDER BY pr.nombre_prove, m.nombre_marca, "
                               "p.nombre_produ", valores).fetchall()
        return [_a_producto(f) for f in filas]

    def proveedores(self) -> List[tuple]:
        with transaccion() as bd:
            return [(f["id_proveedor"], f["nombre_prove"]) for f in bd.execute(
                "SELECT id_proveedor, nombre_prove FROM proveedores WHERE estatus = 1 "
                "ORDER BY nombre_prove")]

    def con_alerta(self) -> int:
        with transaccion() as bd:
            return bd.execute(
                "SELECT COUNT(*) FROM productos WHERE estatus = 1 AND stock_produ <= ?",
                (UMBRAL_STOCK_BAJO,)).fetchone()[0]

    def guardar(self, producto: Producto, nuevo: bool, id_empleado: int) -> None:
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
        if p.precio > MAX_PRECIO:
            raise ValueError(f"El precio no puede pasar de ${MAX_PRECIO:,.2f}. Revisa que esté bien escrito.")
        if p.existencia < 0:
            raise ValueError("La existencia no puede ser negativa.")
        if p.existencia > MAX_PIEZAS:
            raise ValueError(f"No puede haber más de {MAX_PIEZAS} piezas de un producto. "
                             "Revisa la cantidad.")
