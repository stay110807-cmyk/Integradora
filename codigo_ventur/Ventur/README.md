# Ventur (Flet + MVC)

Control de inventario y ventas para tableta Android. Funciona sin internet.

## Acceso de prueba

| Usuario | Contraseña | Rol   |
|---------|------------|-------|
| admin   | admin123   | Administrador |

La cuenta se crea sola la primera vez que abre la app (si no hay ningún administrador en la base).
Cambia la contraseña en `src/models/autenticacion.py` antes de entregar.

## Base de datos (SQLite)

- Archivo: `datos/ventur.db` en la computadora; en la tableta, en la carpeta privada de la app.
- Las tablas se crean solas al abrir la app (`src/models/base_datos.py`).
- Para empezar de cero, cierra la app y borra `datos/ventur.db`.
- Los datos de prueba (2 proveedores, 3 marcas, 5 productos) se cargan solo si la base está
  vacía. Para desactivarlos: `CARGAR_DATOS_DE_PRUEBA = False` en `src/models/productos.py`.
- Los respaldos se guardan en `datos/respaldos/` (en la tableta, dentro de la carpeta
  privada de la app).
- No subas `datos/` a GitHub (agrégala al `.gitignore`).

## Correr en la computadora

    pip install "flet[all]==1.1.0"
    cd ventur
    flet run

## Verla en la tableta mientras programas

Instala la app **Flet** en la tableta (misma red Wi-Fi que la computadora) y corre:

    flet run --android

## Generar el APK

    flet build apk

La primera vez descarga Flutter y el SDK de Android (tarda y pesa varios GB).
El APK queda en `build/apk/`.

## Estructura

    pyproject.toml                  nombre, versión y configuración del APK
    src/
      main.py                       punto de entrada
      models/                       datos y reglas; base_datos.py crea y abre SQLite
      controllers/app_controller.py sesión, navegación, Productos y Caja (guarda ventas)
      views/
        tema.py                     paleta "Bazar Catrina" (papel picado y catrina)
        componentes.py              texto, botón, píldora, aviso, campo, selector
        tabla.py                    encabezado y filas de las tablas
        ventana.py                  muestra una vista a la vez; diálogos
        vista_login.py  vista_dashboard.py  vista_base.py
        vista_productos.py  vista_caja.py  formulario_producto.py  vista_alertas.py
        vista_movimientos.py  vista_empleados.py  vista_historial.py
        vista_cortes.py  vista_respaldo.py  vista_reporte.py  dialogo.py (formulario genérico)
      assets/                       logos, iconos e icon.png (icono de la app)
    tools/generar_iconos.py         regenera los iconos (necesita Pillow)

## Cómo se conectan las piezas

Cada vista es una clase con un atributo `.control` (lo que se dibuja). El controlador crea
la vista, se la da a `Ventana.mostrar()` y la actualiza cuando cambian los datos.
Las vistas nunca importan al controlador: reciben funciones (`al_agregar`, `al_cobrar`...).

## Importante para SQLite

En el APK, los archivos de la app son de solo lectura. La base de datos tiene que guardarse
en la carpeta que indica la variable de entorno `FLET_APP_STORAGE_DATA`, no junto al código.
