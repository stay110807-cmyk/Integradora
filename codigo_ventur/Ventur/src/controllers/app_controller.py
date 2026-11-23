"""Controlador: conecta modelos y vistas, y decide la navegación."""
from models import base_datos
from models.autenticacion import RepositorioUsuarios
from models.cortes import RepositorioCortes
from models.movimientos import RepositorioMovimientos
from models.respaldo import CARPETA_RESPALDOS, RepositorioRespaldos
from models.usuario import Rol
from models.marca import VENTUR
from models.modulos import RepositorioModulos
from models.productos import Producto, RepositorioProductos
from models.venta import TARJETA, RepositorioVentas, Venta
from views.formulario_producto import FormularioProducto
from views.tema import dinero
from views.ventana import Ventana
from views.vista_alertas import VistaAlertas
from views.vista_caja import DialogoCobro, VistaCaja
from views.vista_cortes import VistaCortes, dialogo_detalle_pendiente
from views.vista_dashboard import VistaDashboard
from views.vista_empleados import VistaEmpleados, formulario_empleado
from views.vista_historial import VistaHistorial, dialogo_detalle
from views.vista_login import VistaLogin
from views.vista_modulo import VistaModulo
from views.vista_movimientos import VistaMovimientos, formulario_movimiento
from views.vista_productos import VistaProductos
from views.vista_reporte import VistaReporte
from views.vista_respaldo import VistaRespaldo


class AppController:
    def __init__(self, page):
        # --- Modelos ---
        base_datos.inicializar()      # crea las tablas de SQLite si no existen
        self.marca = VENTUR
        self.usuarios = RepositorioUsuarios()
        self.catalogo_modulos = RepositorioModulos()
        self.productos = RepositorioProductos()
        self.ventas = RepositorioVentas()
        self.movimientos = RepositorioMovimientos()
        self.respaldos = RepositorioRespaldos()
        self.cortes = RepositorioCortes()
        self.venta = Venta()          # la venta en curso persiste aunque salgas de Caja
        self.usuario = None           # quién inició sesión (None = nadie)

        # Vistas abiertas que el controlador necesita actualizar
        self._vista_login = None
        self._vista_caja = None
        self._vista_productos = None

        # --- Vista raíz ---
        self.ventana = Ventana(page, self.marca.nombre)
        self.mostrar_login()

    # ---------------- Sesión ----------------
    def mostrar_login(self):
        self.usuario = None
        self._vista_login = VistaLogin(self.marca.eslogan, al_entrar=self.iniciar_sesion)
        self.ventana.mostrar(self._vista_login)

    def iniciar_sesion(self, nombre_usuario, contrasena):
        if not nombre_usuario.strip() or not contrasena:
            self._vista_login.mostrar_error("Escribe tu usuario y tu contraseña.")
            return
        usuario = self.usuarios.autenticar(nombre_usuario, contrasena)
        if usuario is None:
            # Mismo mensaje exista o no el usuario, para no dar pistas.
            self._vista_login.mostrar_error("Usuario o contraseña incorrectos")
            return
        self.usuario = usuario
        self.mostrar_dashboard()

    def cerrar_sesion(self):
        self.venta.limpiar()          # la venta no pasa de una sesión a otra
        self.mostrar_login()

    # ---------------- Navegación ----------------
    def mostrar_dashboard(self):
        modulos = self.catalogo_modulos.para_rol(self.usuario.rol)
        insignias = {}
        alertas = self.productos.con_alerta()
        if alertas:
            insignias["alertas"] = f"{alertas} alerta{'' if alertas == 1 else 's'}"
        vista = VistaDashboard(self.usuario, modulos, insignias,
                               al_abrir_modulo=self.abrir_modulo,
                               al_cerrar_sesion=self.cerrar_sesion)
        self.ventana.mostrar(vista)

    def abrir_modulo(self, modulo):
        if modulo.solo_admin and not self.usuario.es_admin:
            return  # por seguridad, aunque el empleado nunca ve esas tarjetas
        if modulo.id == "productos":
            vista = VistaProductos(modulo, self.mostrar_dashboard,
                                   al_buscar=self.productos.buscar,
                                   al_marcas=self.productos.marcas,
                                   al_nuevo=self.productos_nuevo,
                                   al_editar=self.productos_editar)
            self._vista_productos = vista
        elif modulo.id == "caja":
            vista = VistaCaja(modulo, self.mostrar_dashboard,
                              al_agregar=self.caja_agregar,
                              al_cambiar_cantidad=self.caja_cambiar_cantidad,
                              al_quitar=self.caja_quitar,
                              al_vaciar=self.caja_vaciar,
                              al_cobrar=self.caja_cobrar,
                              venta=self.venta)
            self._vista_caja = vista
        elif modulo.id == "alertas":
            vista = VistaAlertas(modulo, self.mostrar_dashboard,
                                 al_listar=self.productos.en_alerta,
                                 al_editar=self.productos_editar)
        elif modulo.id == "movimientos":
            vista = VistaMovimientos(modulo, self.mostrar_dashboard,
                                     al_listar=lambda tipo, texto: self.movimientos.listar(tipo, texto),
                                     al_registrar=self.movimientos_nuevo)
        elif modulo.id == "empleados":
            vista = VistaEmpleados(modulo, self.mostrar_dashboard,
                                   al_listar=self.usuarios.listar,
                                   al_nuevo=lambda: self.empleados_formulario(None),
                                   al_editar=self.empleados_formulario,
                                   al_cambiar_activo=self.empleados_cambiar_activo)
        elif modulo.id == "historial":
            vista = VistaHistorial(modulo, self.mostrar_dashboard,
                                   al_listar=lambda desde: self.ventas.listar(desde),
                                   al_ver=lambda v: dialogo_detalle(self.ventana, v,
                                                                    self.ventas.detalle(v.id)))
        elif modulo.id == "cortes":
            vista = VistaCortes(modulo, self.mostrar_dashboard,
                                al_pendientes=self.cortes.pendientes,
                                al_historial=self.cortes.historial,
                                al_ver=lambda p: dialogo_detalle_pendiente(
                                    self.ventana, p, self.cortes.detalle_pendiente(p.id_proveedor)),
                                al_registrar=self.cortes_registrar)
        elif modulo.id == "respaldo":
            vista = VistaRespaldo(modulo, self.mostrar_dashboard,
                                  al_listar=self.respaldos.listar,
                                  al_crear=self.respaldo_crear,
                                  al_restaurar=self.respaldo_restaurar,
                                  carpeta=str(CARPETA_RESPALDOS))
        elif modulo.id == "reporte":
            vista = VistaReporte(modulo, self.mostrar_dashboard,
                                 al_listar=lambda id_prov: self.productos.reporte(id_prov),
                                 al_proveedores=self.productos.proveedores)
        else:
            vista = VistaModulo(modulo, al_volver=self.mostrar_dashboard)
        self.ventana.mostrar(vista)

    # ---------------- Productos ----------------
    def productos_nuevo(self):
        FormularioProducto(self.ventana, "Nuevo producto", {}, self.productos.marcas(),
                           al_guardar=lambda d: self._guardar_producto(d, 0, nuevo=True))

    def productos_editar(self, producto):
        datos = {"codigo": producto.codigo, "nombre": producto.nombre,
                 "descripcion": producto.descripcion, "id_marca": str(producto.id_marca),
                 "precio": f"{producto.precio:.2f}", "existencia": str(producto.existencia)}
        FormularioProducto(self.ventana, "Editar producto", datos, self.productos.marcas(),
                           al_guardar=lambda d: self._guardar_producto(d, producto.id,
                                                                       nuevo=False))

    def _guardar_producto(self, datos, id_producto, nuevo):
        """Convierte lo escrito en el formulario y lo guarda. Devuelve un error o None."""
        try:
            precio = float(datos["precio"].replace("$", "").replace(",", "").strip())
        except ValueError:
            return "El precio debe ser un número, por ejemplo 320.50."
        try:
            existencia = int(datos["existencia"].strip())
        except ValueError:
            return "La existencia debe ser un número entero, por ejemplo 12."
        producto = Producto(
            id=id_producto,
            codigo=datos["codigo"].strip(),
            nombre=datos["nombre"].strip(),
            descripcion=datos["descripcion"].strip(),
            id_marca=int(datos["id_marca"]) if datos["id_marca"] else 0,
            precio=precio,
            existencia=existencia,
        )
        try:
            self.productos.guardar(producto, nuevo, self.usuario.id_empleado)
        except ValueError as error:
            return str(error)
        self._refrescar_vista()     # Productos o Alertas muestran el cambio
        return None

    # ---------------- Caja ----------------
    def caja_agregar(self, texto):
        """Busca el producto y lo suma a la venta. Devuelve True si se agregó."""
        producto, error = self._resolver_producto(texto)
        if error:
            return self._caja_error(error)

        # Si ya está en la venta, se usa ese mismo objeto para sumar la pieza.
        linea = self.venta.linea(producto.id)
        if linea:
            producto = linea.producto
        if not self.venta.agregar(producto):
            if producto.existencia <= 0:
                return self._caja_error(f"{producto.nombre} está agotado.")
            return self._caja_error(f"No hay más existencias de {producto.nombre}.")

        self._vista_caja.actualizar(self.venta)
        return True

    def _resolver_producto(self, texto):
        """Encuentra un producto por lo que se escribió o escaneó.
        1) código de barras exacto  2) nombre exacto  3) una sola coincidencia parcial.
        Devuelve (producto, None) o (None, mensaje de error)."""
        texto = texto.strip()
        if not texto:
            return None, "Escribe el código o el nombre del producto."
        producto = self.productos.obtener_por_codigo(texto)
        if producto:
            return producto, None
        coincidencias = self.productos.buscar(texto)
        exactas = [p for p in coincidencias if p.nombre.lower() == texto.lower()]
        if len(exactas) == 1:
            return exactas[0], None
        if len(coincidencias) == 1:
            return coincidencias[0], None
        if not coincidencias:
            return None, f"No se encontró «{texto}»."
        return None, (f"Hay {len(coincidencias)} coincidencias. "
                      "Escribe el código o más del nombre.")

    def caja_cambiar_cantidad(self, id_producto, delta):
        if self.venta.cambiar_cantidad(id_producto, delta):
            self._vista_caja.actualizar(self.venta)
        elif delta > 0:
            linea = self.venta.linea(id_producto)
            nombre = linea.producto.nombre if linea else "el producto"
            self._caja_error(f"No hay más existencias de {nombre}.")
        else:
            self._vista_caja.actualizar(self.venta)   # ya está en 1: usa "Quitar"

    def caja_quitar(self, id_producto):
        self.venta.quitar(id_producto)
        self._vista_caja.actualizar(self.venta)

    def caja_vaciar(self):
        self.venta.limpiar()
        self._vista_caja.actualizar(self.venta)

    def caja_cobrar(self):
        """Primero pregunta la forma de pago; el cobro se hace en _caja_registrar."""
        if self.venta.vacia:
            self._caja_error("Agrega al menos un producto para cobrar.")
            return
        DialogoCobro(self.ventana, self.venta.total, al_elegir=self._caja_registrar)

    def _caja_registrar(self, forma_pago):
        total = self.venta.total
        try:
            id_venta = self.ventas.registrar(self.venta, self.usuario.id_empleado, forma_pago)
        except ValueError as error:
            self._caja_error(str(error))
            return
        self.venta.limpiar()
        self._vista_caja.actualizar(self.venta)
        self.ventana.actualizar()      # el clic vino del diálogo de cobro, que ya se cerró
        forma = "tarjeta" if forma_pago == TARJETA else "efectivo"
        self.ventana.avisar(self.marca.nombre,
                            f"Venta #{id_venta} cobrada en {forma}: {dinero(total)}")

    def _caja_error(self, mensaje):
        self._vista_caja.actualizar(self.venta, error=mensaje)
        self.ventana.actualizar()
        return False

    # ---------------- Movimientos ----------------
    def movimientos_nuevo(self):
        formulario_movimiento(self.ventana, self._guardar_movimiento)

    def _guardar_movimiento(self, datos):
        producto, error = self._resolver_producto(datos["producto"])
        if error:
            return error
        try:
            cantidad = int(datos["cantidad"].strip())
        except ValueError:
            return "La cantidad debe ser un número entero, por ejemplo 5."
        try:
            self.movimientos.registrar(producto.id, self.usuario.id_empleado, datos["tipo"],
                                       cantidad, datos["observaciones"])
        except ValueError as error:
            return str(error)
        self._refrescar_vista()
        return None

    # ---------------- Empleados ----------------
    def empleados_formulario(self, empleado):
        id_empleado = empleado.id if empleado else 0
        formulario_empleado(self.ventana, empleado,
                            lambda datos: self._guardar_empleado(id_empleado, datos))

    def _guardar_empleado(self, id_empleado, datos):
        rol = Rol.ADMIN if datos["rol"] == Rol.ADMIN.value else Rol.EMPLEADO
        if id_empleado == self.usuario.id_empleado and rol is not Rol.ADMIN:
            return "No puedes quitarle a tu propia cuenta el rol de administrador."
        try:
            self.usuarios.guardar(id_empleado, datos["nombre"], datos["usuario"], rol,
                                  datos["telefono"], datos["correo"], datos["direccion"],
                                  datos["contrasena"])
        except ValueError as error:
            return str(error)
        self._refrescar_vista()
        return None

    def empleados_cambiar_activo(self, empleado):
        def aplicar():
            try:
                self.usuarios.cambiar_activo(empleado.id, not empleado.activo,
                                             self.usuario.id_empleado)
            except ValueError as error:
                self.ventana.avisar("No se pudo", str(error))
                return
            self._refrescar_vista()

        if empleado.activo:
            self.ventana.confirmar(
                "Dar de baja", f"{empleado.nombre} ya no podrá entrar a Ventur. Sus ventas y "
                "movimientos se conservan. Puedes reactivarlo después.",
                "Dar de baja", aplicar, peligro=True)
        else:
            aplicar()

    # ---------------- Corte a proveedores ----------------
    def cortes_registrar(self, pendiente):
        def aplicar():
            try:
                corte = self.cortes.registrar(pendiente.id_proveedor, self.usuario.id_empleado)
            except ValueError as error:
                self.ventana.avisar("No se pudo", str(error))
                return
            self._refrescar_vista()
            self.ventana.avisar(self.marca.nombre,
                                f"Corte registrado: {dinero(corte.monto)} a {corte.proveedor} "
                                f"por {corte.piezas} pieza{'' if corte.piezas == 1 else 's'}.")

        self.ventana.confirmar(
            "Registrar corte",
            f"Se registrará que le pagaste {dinero(pendiente.a_pagar)} a {pendiente.proveedor} "
            f"por {pendiente.piezas} pieza{'' if pendiente.piezas == 1 else 's'} vendida"
            f"{'' if pendiente.piezas == 1 else 's'}. Esas ventas quedarán marcadas como pagadas. "
            "Hazlo cuando ya le hayas entregado el dinero.",
            "Registrar corte", aplicar)

    # ---------------- Respaldo ----------------
    def respaldo_crear(self):
        try:
            respaldo = self.respaldos.crear()
        except Exception as error:  # noqa: BLE001 - disco lleno, permisos, etc.
            self.ventana.vista_actual.aviso.mostrar(f"No se pudo crear el respaldo: {error}")
            return
        self._refrescar_vista()
        self.ventana.vista_actual.aviso.mostrar(
            f"Respaldo creado: {respaldo.fecha_texto}", "aviso")

    def respaldo_restaurar(self, respaldo):
        def aplicar():
            try:
                self.respaldos.restaurar(respaldo.ruta)
            except Exception as error:  # noqa: BLE001
                self.ventana.vista_actual.aviso.mostrar(f"No se pudo restaurar: {error}")
                return
            # La información cambió (incluso las cuentas): se vuelve a iniciar sesión.
            self.cerrar_sesion()
            self.ventana.avisar(self.marca.nombre,
                                f"Se restauró el respaldo del {respaldo.fecha_texto}. "
                                "Vuelve a iniciar sesión.")

        self.ventana.confirmar(
            "Restaurar respaldo",
            f"Toda la información regresará a como estaba el {respaldo.fecha_texto}. Las ventas "
            "y cambios hechos después se perderán (se guarda un respaldo automático por si "
            "acaso).", "Restaurar", aplicar, peligro=True)

    # ---------------- Utilidades ----------------
    def _refrescar_vista(self):
        """Vuelve a leer los datos de la pantalla abierta y la redibuja al momento."""
        vista = self.ventana.vista_actual
        if hasattr(vista, "refrescar"):
            vista.refrescar()
        self.ventana.actualizar()
