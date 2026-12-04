# TechGear — Tienda Virtual de Tecnología (`T2_API_Jacobo`)

Tienda en línea de tecnología con catálogo filtrable, compra directa sin carrito, historial de pedidos para clientes y panel administrativo para gestionar inventario y despachos.

**Autor:** Jacobo Paniagua

El proyecto está dividido en dos aplicaciones desacopladas:

- **`techgear_api`**: API REST (FastAPI + MongoDB Atlas) con autenticación JWT y contraseñas cifradas con bcrypt.
- **`techgear_web`**: Aplicación web (Django + Bootstrap 5.3) con interfaz editorial personalizada (paleta Alabastro Cálido, Pino Profundo y Terracota) que consume la API.

---

## Tecnologías y librerías

| Capa | Tecnología |
|---|---|
| API | Python 3.12+, FastAPI, Uvicorn |
| Base de datos | MongoDB Atlas, PyMongo |
| Validación | Pydantic (`pydantic[email]`) |
| Seguridad | JWT (`PyJWT`), `bcrypt`, `python-dotenv` |
| Web | Django, `requests` |
| Interfaz | HTML5, CSS personalizado, Bootstrap 5.3, Bootstrap Icons |

---

## Estructura del proyecto

```text
T2_API_Jacobo/
├── media/
│   └── productos/              # Imágenes de productos
├── techgear_api/               # Backend API REST (FastAPI)
│   ├── db/
│   │   └── database.py         # Conexión a MongoDB Atlas
│   ├── models/
│   │   └── models.py           # Esquemas Pydantic
│   ├── main.py                 # Endpoints REST
│   ├── seguridad.py            # JWT y hash de contraseñas
│   ├── requirements.txt
│   ├── .env.example
│   └── .gitignore
├── techgear_web/               # Frontend Web (Django)
│   ├── tienda/
│   │   ├── migrations/
│   │   ├── templates/
│   │   │   ├── 404.html
│   │   │   ├── 500.html
│   │   │   └── tienda/
│   │   │       ├── _estado_badge.html
│   │   │       ├── admin_pedidos.html
│   │   │       ├── base.html
│   │   │       ├── catalogo.html
│   │   │       ├── dashboard.html
│   │   │       ├── login.html
│   │   │       ├── mis_pedidos.html
│   │   │       ├── pedido_confirmacion.html
│   │   │       ├── perfil.html
│   │   │       ├── producto_detalle.html
│   │   │       ├── producto_form.html
│   │   │       └── registro.html
│   │   ├── apps.py
│   │   ├── servicios.py        # Cliente HTTP hacia la API
│   │   ├── urls.py             # Rutas de la tienda
│   │   └── views.py            # Lógica de vistas
│   ├── asgi.py
│   ├── requirements.txt
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── manage.py
├── pyproject.toml
├── REQUIREMENTS.TXT
└── README.md
```

---

## Funcionalidades

### Cliente
- Registro e inicio de sesión mediante JWT.
- Exploración del catálogo con búsqueda por texto y filtro lateral por categoría.
- Vista de detalle con **Checkout directo integrado** (selector de cantidad validado contra stock, cálculo de total en vivo y datos de envío).
- Comprobante de confirmación y seguimiento en **Mis pedidos**.

### Administrador
- Panel de inventario con indicadores KPI y CRUD completo de productos con carga de fotografía.
- Tablero de pedidos con filtros por estado (`pendiente`, `enviado`, `entregado`, `cancelado`).
- Reintegro automático de stock cuando un pedido se marca como `cancelado`.

---

## Endpoints principales de la API

| Método | Ruta | Acceso |
|---|---|---|
| `POST` | `/usuarios/registro` | Público |
| `POST` | `/usuarios/login` | Público |
| `GET` | `/usuarios/me` | Autenticado |
| `GET` | `/productos`, `/productos/{id}` | Público |
| `POST / PUT / DELETE` | `/productos`, `/productos/{id}` | Administrador |
| `POST` | `/pedidos` | Autenticado |
| `GET` | `/pedidos/mios` | Autenticado |
| `GET` | `/pedidos` | Administrador |
| `PUT` | `/pedidos/{id}/estado` | Administrador |

Documentación interactiva Swagger disponible en `/docs`.

---

## Instalación y ejecución

### 1. Activar entorno virtual

```powershell
cd T2_API_Jacobo
.\venv\Scripts\activate
```

### 2. Configurar variables de entorno de la API

Copia `techgear_api/.env.example` a `techgear_api/.env` y completa tus credenciales:

```env
MONGO_USER=tu_usuario
MONGO_PASSWORD=tu_password
MONGO_CLUSTER=tu_cluster.mongodb.net
MONGO_DB_NAME=techgear
JWT_SECRET=clave-secreta-segura
ADMIN_EMAILS=admin@ejemplo.com
```

### 3. Iniciar la API (FastAPI)

```powershell
cd techgear_api
uvicorn main:app --reload
```

Disponible en `http://127.0.0.1:8000` (Swagger en `http://127.0.0.1:8000/docs`).

### 4. Iniciar la aplicación Web (Django)

En otra terminal desde la raíz de `T2_API_Jacobo`:

```powershell
.\venv\Scripts\activate
python manage.py runserver 8001
```

Disponible en `http://127.0.0.1:8001`.

---

## Autor

**Jacobo Paniagua**

&copy; 2026 Jacobo Paniagua. Todos los derechos reservados.
