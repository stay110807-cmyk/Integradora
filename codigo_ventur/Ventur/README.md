# Ventur (Flet + MVC)

Control de inventario y ventas para tableta Android. Funciona sin internet.

## Cuentas

Al abrir la app por primera vez se crean las dos cuentas de Administrador del bazar
(`Sofianumont` y `Nadia`). Las contraseñas no están escritas en el código: solo se guarda su
hash en `CUENTAS_INICIALES` (`src/models/autenticacion.py`). Las cuentas se crean únicamente
si la base no tiene ningún administrador activo. Los demás empleados se dan de alta desde
el módulo Empleados.

## Base de datos (SQLite)

- Archivo: `datos/ventur.db` en la computadora; en la tableta, en la carpeta privada de la app.
- Las tablas se crean solas al abrir la app (`src/models/base_datos.py`).
- Para empezar de cero, cierra la app y borra `datos/ventur.db`.
- La app empieza vacía: sin productos, proveedores ni ventas.
- Los respaldos se guardan en `datos/respaldos/` (en la tableta, dentro de la carpeta
  privada de la app).
- No subas `datos/` a GitHub (agrégala al `.gitignore`).

## Requisitos

| Requisito | Versión |
|-----------|---------|
| Python | 3.10 o más nuevo (se desarrolló con 3.14) |
| Flet | 1.1.0 (`flet[all]`) |
| Base de datos | SQLite 3, ya viene con Python; no se necesita servidor ni conector |
| Opcional: MySQL Server | 8.0, solo para cargar `database/ventur_mysql.sql` |

## Correr en la computadora (Windows)

    git clone <link del repositorio>
    cd Ventur
    py -m pip install "flet[all]==1.1.0"
    py -m flet.cli run

En macOS o Linux usa `python3` en lugar de `py`.

## Script SQL para MySQL

    mysql -u root -p < database/ventur_mysql.sql

Crea la base `ventur` con las mismas 9 tablas que usa la app.

## Verla en la tableta mientras programas

Instala la app **Flet** en la tableta (misma red Wi-Fi que la computadora) y corre:

    flet run --android

## Generar el APK

    py -m flet.cli build apk -v --build-version 2.0.0 --build-number 5 --artifact Ventur-2.0

La primera vez descarga Flutter y el SDK de Android (tarda y pesa varios GB).
El APK queda en `build/apk/`.

## Estructura

    pyproject.toml                  nombre, versión y configuración del APK
    src/
      main.py                       punto de entrada
      models/                       datos y reglas; base_datos.py crea y abre SQLite;
                                    persona.py = clase padre de Empleado y Proveedor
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
        vista_proveedores.py  vista_espacio.py (espacio del emprendedor)
      assets/                       logos, iconos e icon.png (icono de la app)
    tools/generar_iconos.py         regenera los iconos (necesita Pillow)
    database/ventur_mysql.sql       estructura de la base para MySQL 8.0
    docs/uml/                       diagramas UML (casos de uso, clases, colaboración,
                                    estados, objetos y componentes) en PNG y SVG

## Cómo se conectan las piezas

Cada vista es una clase con un atributo `.control` (lo que se dibuja). El controlador crea
la vista, se la da a `Ventana.mostrar()` y la actualiza cuando cambian los datos.
Las vistas nunca importan al controlador: reciben funciones (`al_agregar`, `al_cobrar`...).

## Importante para SQLite

En el APK, los archivos de la app son de solo lectura. La base de datos tiene que guardarse
en la carpeta que indica la variable de entorno `FLET_APP_STORAGE_DATA`, no junto al código.
