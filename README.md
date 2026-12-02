# CanchaYa

CanchaYa es un prototipo web para consultar disponibilidad y reservar canchas
de fútbol 5, vóley y básquet. Incluye cuentas de cliente, acceso de
administración, gestión de canchas y un panel para consultar reservas.

## Funcionalidades

### Clientes

- Registro, inicio y cierre de sesión.
- Consulta de canchas activas y sus bloques disponibles.
- Reservas de una hora y consulta de próximas reservas e historial.
- Cancelación de reservas propias con al menos dos horas de anticipación.

### Administración

- Alta, edición y activación/desactivación de canchas.
- Consulta de todas las reservas con filtros, resumen de ingresos y paginación.
- Cancelación de reservas futuras, sin la anticipación mínima exigida al cliente.

## Reglas de negocio

- La atención es diaria de 08:00 a 22:00; los inicios válidos son 08:00–21:00.
- Cada reserva dura una hora y no se permiten fechas u horas pasadas.
- Una cancha inactiva no admite nuevas reservas.
- No puede haber dos reservas activas en el mismo bloque de una cancha.
- El precio queda guardado según el valor de la cancha al reservar.
- Las cancelaciones conservan el registro y liberan el horario.
- El cliente solo cancela sus reservas activas con dos horas o más de
  anticipación. El administrador puede cancelar cualquier reserva activa que
  aún no haya comenzado.

## Tecnologías

- Python 3.10 o posterior.
- Flask, Flask-SQLAlchemy, SQLAlchemy, Flask-Login y Flask-WTF.
- SQLite como base de datos local.
- Jinja2 para las plantillas y pytest para las pruebas.

## Estructura del proyecto

```text
canchas_ya/
├── canchaya/
│   ├── __init__.py          # Fábrica de la aplicación y errores HTTP
│   ├── extensions.py        # SQLAlchemy, Flask-Login y CSRF
│   ├── models/              # Usuario, Cancha y Reserva
│   ├── routes/              # Autenticación, páginas, reservas y paneles
│   ├── static/              # Estilos CSS
│   └── templates/           # Vistas HTML y páginas de error
├── tests/                   # Pruebas automáticas de la aplicación y seed
├── .env.example             # Plantilla de configuración local
├── .gitignore
├── config.py                # Configuración de desarrollo, pruebas y producción
├── requirements.txt         # Dependencias de ejecución fijadas
├── requirements-dev.txt     # Dependencias de desarrollo y pruebas
├── run.py                   # Punto de entrada Flask/Python
├── seed.py                  # Datos de demostración
└── README.md
```

La base de datos local se crea en `instance/canchaya.db` por defecto. El URI
SQLite relativo `sqlite:///canchaya.db` se resuelve dentro de `instance/`.

## Preparación

Se requiere Python 3.10+ y pip. Ejecuta los comandos desde la carpeta raíz del
proyecto. Copia `.env.example` a `.env` y reemplaza el valor de `SECRET_KEY`
por una clave aleatoria; por ejemplo, genera una con:

```text
python -c "import secrets; print(secrets.token_hex(32))"
```

No uses la clave de ejemplo en un entorno compartido o desplegado.

## Windows (PowerShell)

```powershell
py -3 -m venv .venv
Copy-Item .env.example .env
notepad .env
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python seed.py
flask run
```

Para ejecutar también las pruebas, instala las dependencias de desarrollo:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## Linux o macOS

```bash
python3 -m venv .venv
cp .env.example .env
nano .env
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python seed.py
flask run
```

Para ejecutar las pruebas:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

La aplicación estará disponible normalmente en <http://127.0.0.1:5000/>.

## Variables de entorno

`.env.example` documenta las variables principales:

| Variable | Propósito |
|---|---|
| `SECRET_KEY` | Firma segura de sesiones y tokens CSRF. |
| `DATABASE_URL` | URI de la base de datos; por defecto SQLite local. |
| `APP_ENV` | Selecciona `development`, `testing` o `production`. |
| `FLASK_APP` | Punto de entrada que usa el comando `flask run`. |
| `FLASK_DEBUG` | Activa el depurador de Flask en desarrollo. |

El comando `flask run` carga `.env` mediante `python-dotenv`. La fábrica usa
`APP_ENV` para elegir la configuración. En `production` es obligatorio
configurar `SECRET_KEY`; el modo de desarrollo solo tiene una clave local de
respaldo.

## Cargar datos de ejemplo

```powershell
python seed.py
```

En Linux/macOS, el comando es el mismo. El sembrado es idempotente: se puede
repetir sin duplicar usuarios, canchas ni reservas del conjunto de ejemplo.
Para borrar y recrear todas las tablas y los datos de demostración:

```powershell
python seed.py --reset
```

**Atención:** `--reset` es destructivo y elimina todos los datos existentes en
la base configurada. Las fechas del conjunto de reservas se calculan tomando
como referencia el día de ejecución. Se generan 30 reservas en horarios
válidos; la cancha inactiva no tiene reservas asignadas.

## Credenciales de prueba

Estas cuentas se crean únicamente para uso local. Todas las contraseñas se
guardan con hash.

| Rol | Correo | Contraseña |
|---|---|---|
| Administrador | `admin@canchaya.local` | `Admin123!` |
| Cliente 1 | `cliente@canchaya.local` | `Cliente123!` |
| Cliente 2 | `cliente2@canchaya.local` | `Cliente123!` |
| Cliente 3 | `cliente3@canchaya.local` | `Cliente123!` |
| Cliente 4 | `cliente4@canchaya.local` | `Cliente123!` |
| Cliente 5 | `cliente5@canchaya.local` | `Cliente123!` |

El sembrado imprime las seis credenciales al terminar.

## Ejecutar la aplicación

La forma recomendada para desarrollo es `flask run`: respeta la configuración
de Flask y las variables de `.env`.

```powershell
flask run
```

También se puede iniciar directamente:

```powershell
python run.py
```

En ambos casos se usa la misma fábrica y configuración. Flask escucha por
defecto en `127.0.0.1:5000`.

## Pruebas automáticas

Instala el conjunto de desarrollo y pruebas y ejecuta pytest:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

La suite usa una base SQLite temporal/en memoria e incluye autenticación,
permisos, CSRF, reservas, cancelaciones, orden, errores HTTP y consistencia del
sembrado.

## Solución de problemas

- **El puerto 5000 está ocupado:** inicia con `flask run --port 5001` y visita
  <http://127.0.0.1:5001/>.
- **`ModuleNotFoundError`:** activa `.venv` y vuelve a instalar
  `python -m pip install -r requirements-dev.txt`. Comprueba que `python` y
  `flask` pertenezcan al entorno virtual.
- **SQLite indica `database is locked`:** cierra otras instancias de CanchaYa,
  herramientas que tengan abierta la base y ejecuciones concurrentes de
  `seed.py`; SQLite está pensado aquí para desarrollo local.
- **PowerShell bloquea `Activate.ps1`:** permite scripts locales para el usuario
  actual con
  `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`, o
  ejecuta directamente `.venv\Scripts\python.exe -m pip ...` sin activar el
  entorno.
- **Flask no encuentra la aplicación:** confirma que estás en la raíz, que
  existe `.env` y que `FLASK_APP=run:app` está configurado. También puedes
  iniciar con `python run.py`.
- **Faltan datos de demostración:** ejecuta `python seed.py` y revisa que
  `DATABASE_URL` apunte a la base que está usando la aplicación.

## Desarrollo asistido por IA

El código de este proyecto fue generado íntegramente con un asistente de IA,
sin programación manual.

## Limitaciones conocidas

- Es un prototipo local basado en SQLite; no está diseñado para alta
  concurrencia ni para despliegue de producción sin una revisión adicional.
- No incluye pagos, envío de correos ni recuperación de contraseñas.
- No incluye migraciones automáticas del esquema; `db.create_all()` no modifica
  tablas que ya existen.
- Aunque `DATABASE_URL` es configurable, la restricción de unicidad para
  reservas activas está implementada como índice parcial de SQLite. No se ha
  validado otro motor de base de datos.
- Los datos y credenciales del sembrado son públicos y solo deben usarse para
  pruebas locales.
