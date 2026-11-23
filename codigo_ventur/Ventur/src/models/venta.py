"""Modelo: la venta en curso (el carrito de la Caja) y el registro de ventas en SQLite."""
from dataclasses import dataclass
from typing import Dict, List, Optional

from .base_datos import ahora, transaccion
from .productos import Producto

EFECTIVO = "efectivo"
TARJETA = "tarjeta"
# Lo que cobra el banco por pago con tarjeta; se le descuenta al proveedor.
PORCENTAJE_TARJETA = 4.0


@dataclass
class LineaVenta:
    producto: Producto
    cantidad: int = 1

    @property
    def subtotal(self) -> float:
        return self.producto.precio * self.cantidad

    @property
    def restantes(self) -> int:
        """Piezas que quedarían en inventario si se cobrara esta venta."""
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
        """Suma una unidad. Devuelve False si ya no hay existencias."""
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
        """Suma o resta piezas. La cantidad se queda entre 1 y la existencia."""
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
    """Una venta ya cobrada (para el Historial)."""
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
        """Ventas desde una fecha ('2026-11-01') o todas; las más recientes primero."""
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
        """Guarda la venta completa en una sola transacción: ventas, detalle_venta,
        descuento de existencias y movimientos_inventario.
        Si algo falla (por ejemplo, otra venta se llevó las últimas piezas) no se guarda
        nada y se lanza ValueError. Devuelve el id_venta."""
        if venta.vacia:
            raise ValueError("Agrega al menos un producto para cobrar.")
        if forma_pago not in (EFECTIVO, TARJETA):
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
                # Solo descuenta si todavía alcanza (evita vender piezas que ya no hay).
                cursor = bd.execute(
                    """UPDATE productos SET stock_produ = stock_produ - ?
                       WHERE id_producto = ? AND stock_produ >= ? AND estatus = 1""",
                    (linea.cantidad, p.id, linea.cantidad))
                if cursor.rowcount == 0:
                    raise ValueError(f"No hay existencias suficientes de {p.nombre}.")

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
