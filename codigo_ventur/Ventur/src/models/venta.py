from dataclasses import dataclass
from typing import Dict, List, Optional

from .base_datos import ahora, transaccion
from .productos import Producto

EFECTIVO = "efectivo"
TRANSFERENCIA = "transferencia"
TARJETA = "tarjeta"
FORMAS_PAGO = {EFECTIVO: "Efectivo", TRANSFERENCIA: "Transferencia", TARJETA: "Tarjeta"}
COMO_PAGO = {EFECTIVO: "en efectivo", TRANSFERENCIA: "por transferencia", TARJETA: "con tarjeta"}
PORCENTAJE_TARJETA = 4.0


class LineaVenta:
    """Un producto dentro del carrito. La cantidad solo cambia por su setter, que no deja
    vender menos de 1 pieza ni más de las que hay en tienda (ENCAPSULAMIENTO)."""

    def __init__(self, producto: Producto, cantidad: int = 1):
        self.__producto = producto
        self.cantidad = cantidad

    @property
    def producto(self) -> Producto:
        return self.__producto

    @property
    def cantidad(self) -> int:
        return self.__cantidad

    @cantidad.setter
    def cantidad(self, valor: int) -> None:
        if valor < 1 or valor > self.__producto.existencia:
            raise ValueError("La cantidad debe estar entre 1 y las piezas en tienda.")
        self.__cantidad = valor

    @property
    def subtotal(self) -> float:
        return self.producto.precio * self.cantidad

    @property
    def restantes(self) -> int:
        return self.producto.existencia - self.cantidad


class Venta:
    def __init__(self):
        self._lineas: Dict[int, LineaVenta] = {}

    @property
    def lineas(self) -> List[LineaVenta]:
        return list(self._lineas.values())

    @property
    def total(self) -> float:
        return sum(linea.subtotal for linea in self._lineas.values())

    @property
    def vacia(self) -> bool:
        return not self._lineas

    def linea(self, id_producto: int) -> Optional[LineaVenta]:
        return self._lineas.get(id_producto)

    def agregar(self, producto: Producto) -> bool:
        linea = self._lineas.get(producto.id)
        en_venta = linea.cantidad if linea else 0
        if en_venta >= producto.existencia:
            return False
        if linea:
            linea.cantidad += 1
        else:
            self._lineas[producto.id] = LineaVenta(producto)
        return True

    def cambiar_cantidad(self, id_producto: int, delta: int) -> bool:
        linea = self._lineas.get(id_producto)
        if linea is None:
            return False
        nueva = linea.cantidad + delta
        if nueva < 1 or nueva > linea.producto.existencia:
            return False
        linea.cantidad = nueva
        return True

    def quitar(self, id_producto: int) -> None:
        self._lineas.pop(id_producto, None)

    def limpiar(self) -> None:
        self._lineas.clear()


@dataclass
class VentaRegistrada:
    id: int
    fecha_hora: str
    empleado: str
    forma_pago: str
    piezas: int
    total: float
    monto_proveedor: float


@dataclass
class LineaRegistrada:
    producto: str
    cantidad: int
    precio_unitario: float
    monto_proveedor: float

    @property
    def subtotal(self) -> float:
        return self.precio_unitario * self.cantidad


class RepositorioVentas:
    def listar(self, desde: Optional[str] = None, limite: int = 500) -> List[VentaRegistrada]:
        donde, valores = "", []
        if desde:
            donde, valores = "WHERE v.fecha_hora >= ?", [desde]
        sql = f"""
            SELECT v.id_venta, v.fecha_hora, v.forma_pago, e.nombre_empleado,
                   SUM(d.cantidad) AS piezas,
                   SUM(d.cantidad * d.precio_unitario) AS total,
                   SUM(d.monto_proveedor) AS monto_proveedor
            FROM ventas v
            JOIN empleados e ON e.id_empleado = v.id_empleado
            JOIN detalle_venta d ON d.id_venta = v.id_venta
            {donde}
            GROUP BY v.id_venta
            ORDER BY v.fecha_hora DESC, v.id_venta DESC
            LIMIT ?"""
        with transaccion() as bd:
            filas = bd.execute(sql, valores + [limite]).fetchall()
        return [VentaRegistrada(f["id_venta"], f["fecha_hora"], f["nombre_empleado"],
                                f["forma_pago"], f["piezas"], f["total"], f["monto_proveedor"])
                for f in filas]

    def detalle(self, id_venta: int) -> List[LineaRegistrada]:
        with transaccion() as bd:
            filas = bd.execute(
                """SELECT p.nombre_produ, d.cantidad, d.precio_unitario, d.monto_proveedor
                   FROM detalle_venta d JOIN productos p ON p.id_producto = d.id_producto
                   WHERE d.id_venta = ? ORDER BY d.id_detalle""", (id_venta,)).fetchall()
        return [LineaRegistrada(f["nombre_produ"], f["cantidad"], f["precio_unitario"],
                                f["monto_proveedor"]) for f in filas]

    def registrar(self, venta: Venta, id_empleado: int, forma_pago: str) -> int:
        if venta.vacia:
            raise ValueError("Agrega un producto para poder cobrar.")
        if forma_pago not in FORMAS_PAGO:
            raise ValueError("Forma de pago no válida.")
        porcentaje = PORCENTAJE_TARJETA if forma_pago == TARJETA else 0.0
        fecha = ahora()

        with transaccion() as bd:
            id_venta = bd.execute(
                """INSERT INTO ventas (id_empleado, fecha_hora, forma_pago, porcentaje_tarjeta)
                   VALUES (?, ?, ?, ?)""",
                (id_empleado, fecha, forma_pago, porcentaje)).lastrowid

            for linea in venta.lineas:
                p = linea.producto
                cursor = bd.execute(
                    """UPDATE productos SET stock_produ = stock_produ - ?
                       WHERE id_producto = ? AND stock_produ >= ? AND estatus = 1""",
                    (linea.cantidad, p.id, linea.cantidad))
                if cursor.rowcount == 0:
                    raise ValueError(f"Ya no alcanzan las piezas de {p.nombre}.")

                monto_proveedor = round(linea.subtotal * (1 - porcentaje / 100), 2)
                bd.execute(
                    """INSERT INTO detalle_venta (id_venta, id_producto, cantidad,
                                                  precio_unitario, monto_proveedor)
                       VALUES (?, ?, ?, ?, ?)""",
                    (id_venta, p.id, linea.cantidad, p.precio, monto_proveedor))
                bd.execute(
                    """INSERT INTO movimientos_inventario
                           (id_producto, id_empleado, tipo, cantidad, fecha_hora, observaciones)
                       VALUES (?, ?, 'venta', ?, ?, ?)""",
                    (p.id, id_empleado, -linea.cantidad, fecha, f"Venta #{id_venta}"))
        return id_venta
