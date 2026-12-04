"""Vistas de Django que consumen la API REST de TechGear.

Autor: Jacobo Paniagua
"""
from functools import wraps
from pathlib import Path
import uuid

import requests
from django.conf import settings
from django.contrib import messages
from django.core.files.storage import default_storage
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from . import servicios
from .servicios import ErrorAPI


def login_requerido(vista):
    """Protege vistas: exige un JWT guardado en la sesión de Django."""
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.session.get("token"):
            messages.info(request, "Inicia sesión para continuar.")
            return redirect("login")
        return vista(request, *args, **kwargs)
    return envoltura


def catalogo(request):
    try:
        productos = servicios.listar_productos()
    except ErrorAPI as e:
        messages.error(request, e.mensaje)
        productos = []

    total_catalogo = len(productos)
    categorias = sorted({p["categoria"] for p in productos})
    categoria = request.GET.get("categoria", "")
    q = request.GET.get("q", "").strip().lower()
    if categoria:
        productos = [p for p in productos if p["categoria"] == categoria]
    if q:
        productos = [
            p for p in productos
            if q in p["nombre"].lower() or q in p.get("descripcion", "").lower()
        ]
    return render(request, "tienda/catalogo.html", {
        "productos": productos,
        "categorias": categorias,
        "categoria_activa": categoria,
        "q": request.GET.get("q", ""),
        "total_catalogo": total_catalogo,
    })


def registro(request):
    if request.session.get("token"):
        return redirect("catalogo")
    if request.method == "POST":
        nombre = request.POST.get("nombre", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        if password != request.POST.get("password2", ""):
            messages.error(request, "Las contraseñas no coinciden.")
        else:
            try:
                servicios.registrar(nombre, email, password)
            except ErrorAPI as e:
                messages.error(request, e.mensaje)
            else:
                messages.success(request, "Cuenta creada. Ya puedes iniciar sesión.")
                return redirect("login")
        return render(request, "tienda/registro.html", {"nombre": nombre, "email": email})
    return render(request, "tienda/registro.html")


def login(request):
    if request.session.get("token"):
        return redirect("catalogo")
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        try:
            datos = servicios.login(email, request.POST.get("password", ""))
        except ErrorAPI as e:
            messages.error(request, e.mensaje)
            return render(request, "tienda/login.html", {"email": email})
        # Sesión de Django (cookie firmada) que guarda el JWT de la API
        request.session.cycle_key()
        request.session["token"] = datos["access_token"]
        request.session["usuario"] = datos["usuario"]
        messages.success(request, f"Bienvenido, {datos['usuario']['nombre']}.")
        return redirect("catalogo")
    return render(request, "tienda/login.html")


@require_POST
def logout(request):
    request.session.flush()
    messages.info(request, "Sesión cerrada.")
    return redirect("catalogo")


@login_requerido
def perfil(request):
    try:
        usuario = servicios.perfil(request.session["token"])
    except ErrorAPI as e:
        if e.status == 401:  # JWT expirado o inválido
            request.session.flush()
            messages.error(request, "Tu sesión expiró. Inicia sesión de nuevo.")
            return redirect("login")
        messages.error(request, e.mensaje)
        return redirect("catalogo")
    return render(request, "tienda/perfil.html", {"perfil": usuario})


EXT_PERMITIDAS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_FOTO_MB = 2


def _guardar_foto(archivo):
    """Valida la foto y la sube a Cloudinary o la guarda localmente en media/productos/."""
    ext = Path(archivo.name).suffix.lower()
    if ext not in EXT_PERMITIDAS:
        return None, "La foto debe ser JPG, PNG o WEBP."
    if archivo.size > MAX_FOTO_MB * 1024 * 1024:
        return None, f"La foto no puede pesar más de {MAX_FOTO_MB} MB."

    if settings.CLOUDINARY_CLOUD_NAME and settings.CLOUDINARY_UPLOAD_PRESET:
        try:
            resp = requests.post(
                f"https://api.cloudinary.com/v1_1/{settings.CLOUDINARY_CLOUD_NAME}/image/upload",
                data={"upload_preset": settings.CLOUDINARY_UPLOAD_PRESET, "folder": "techgear"},
                files={"file": (archivo.name, archivo.read(), archivo.content_type)},
                timeout=30,
            )
            resp.raise_for_status()
            return resp.json()["secure_url"], None
        except (requests.RequestException, KeyError, ValueError):
            return None, "No se pudo subir la foto. Intenta de nuevo."

    # Respaldo local en media/productos/
    nombre_archivo = f"productos/{uuid.uuid4().hex}{ext}"
    ruta_guardada = default_storage.save(nombre_archivo, archivo)
    return f"{settings.MEDIA_URL}{ruta_guardada}", None


# DASHBOARD ADMIN (CRUD de productos)
CAMPOS_PRODUCTO = ("nombre", "descripcion", "categoria", "precio", "stock")


def admin_requerido(vista):
    """Exige sesión iniciada Y rol admin (la API vuelve a validarlo con el JWT)."""
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.session.get("token"):
            messages.info(request, "Inicia sesión para continuar.")
            return redirect("login")
        if request.session.get("usuario", {}).get("rol") != "admin":
            messages.error(request, "Solo los administradores pueden entrar al dashboard.")
            return redirect("catalogo")
        return vista(request, *args, **kwargs)
    return envoltura


def _sesion_expirada(request, e):
    """Si la API dijo 401 (JWT vencido) cierra la sesión y manda al login."""
    if e.status == 401:
        request.session.flush()
        messages.error(request, "Tu sesión expiró. Inicia sesión de nuevo.")
        return redirect("login")
    return None


def _leer_formulario(request):
    """Devuelve (valores_crudos, datos_para_la_api, error)."""
    crudos = {c: request.POST.get(c, "").strip() for c in CAMPOS_PRODUCTO}
    try:
        datos = {
            "nombre": crudos["nombre"],
            "descripcion": crudos["descripcion"],
            "categoria": crudos["categoria"],
            "precio": float(crudos["precio"].replace(",", ".")),
            "stock": int(crudos["stock"]),
        }
    except ValueError:
        return crudos, None, "El precio y el stock deben ser números válidos."
    return crudos, datos, None


@admin_requerido
def dashboard(request):
    try:
        productos = servicios.listar_productos()
    except ErrorAPI as e:
        messages.error(request, e.mensaje)
        productos = []

    categorias_count = len({p.get("categoria", "") for p in productos if p.get("categoria")})
    agotados = sum(1 for p in productos if p.get("stock", 0) <= 0)
    bajo_stock = sum(1 for p in productos if 0 < p.get("stock", 0) <= 5)
    unidades_totales = sum(p.get("stock", 0) for p in productos)

    return render(request, "tienda/dashboard.html", {
        "productos": productos,
        "categorias_count": categorias_count,
        "agotados": agotados,
        "bajo_stock": bajo_stock,
        "unidades_totales": unidades_totales,
    })


@admin_requerido
def producto_crear(request):
    contexto = {"modo": "crear", "producto": {}}
    if request.method == "POST":
        crudos, datos, error = _leer_formulario(request)
        contexto["producto"] = crudos
        if error:
            messages.error(request, error)
            return render(request, "tienda/producto_form.html", contexto)

        # Foto obligatoria al crear
        foto = request.FILES.get("foto")
        if not foto:
            messages.error(request, "Debes agregar una foto del producto.")
            return render(request, "tienda/producto_form.html", contexto)
        url, error = _guardar_foto(foto)
        if error:
            messages.error(request, error)
            return render(request, "tienda/producto_form.html", contexto)
        datos["imagen"] = url

        try:
            servicios.crear_producto(request.session["token"], datos)
        except ErrorAPI as e:
            respuesta = _sesion_expirada(request, e)
            if respuesta:
                return respuesta
            messages.error(request, e.mensaje)
            return render(request, "tienda/producto_form.html", contexto)
        messages.success(request, f"Producto '{datos['nombre']}' creado.")
        return redirect("dashboard")
    return render(request, "tienda/producto_form.html", contexto)


@admin_requerido
def producto_editar(request, producto_id):
    contexto = {"modo": "editar", "producto": {}, "producto_id": producto_id}
    if request.method == "POST":
        crudos, datos, error = _leer_formulario(request)
        contexto["producto"] = crudos
        if error:
            messages.error(request, error)
            return render(request, "tienda/producto_form.html", contexto)

        # Foto opcional al editar: si no suben una, se conserva la actual
        foto = request.FILES.get("foto")
        if foto:
            url, error = _guardar_foto(foto)
            if error:
                messages.error(request, error)
                return render(request, "tienda/producto_form.html", contexto)
            datos["imagen"] = url

        try:
            servicios.actualizar_producto(request.session["token"], producto_id, datos)
        except ErrorAPI as e:
            respuesta = _sesion_expirada(request, e)
            if respuesta:
                return respuesta
            messages.error(request, e.mensaje)
            return render(request, "tienda/producto_form.html", contexto)
        messages.success(request, f"Producto '{datos['nombre']}' actualizado.")
        return redirect("dashboard")

    try:
        contexto["producto"] = servicios.obtener_producto(producto_id)
    except ErrorAPI as e:
        messages.error(request, e.mensaje)
        return redirect("dashboard")
    return render(request, "tienda/producto_form.html", contexto)


@admin_requerido
@require_POST
def producto_eliminar(request, producto_id):
    try:
        servicios.eliminar_producto(request.session["token"], producto_id)
    except ErrorAPI as e:
        respuesta = _sesion_expirada(request, e)
        if respuesta:
            return respuesta
        messages.error(request, e.mensaje)
    else:
        messages.success(request, "Producto eliminado.")
    return redirect("dashboard")


# ---------- Detalle del producto y compra directa ----------
CAMPOS_ENVIO = ("direccion", "ciudad", "telefono", "observaciones")


def producto_detalle(request, producto_id):
    try:
        producto = servicios.obtener_producto(producto_id)
    except ErrorAPI as e:
        messages.error(request, e.mensaje)
        return redirect("catalogo")
    return render(request, "tienda/producto_detalle.html", {"producto": producto, "form": {}})


@login_requerido
@require_POST
def comprar(request, producto_id):
    try:
        producto = servicios.obtener_producto(producto_id)
    except ErrorAPI as e:
        messages.error(request, e.mensaje)
        return redirect("catalogo")

    form = {c: request.POST.get(c, "").strip() for c in CAMPOS_ENVIO}
    form["cantidad"] = request.POST.get("cantidad", "").strip()

    def volver(error):
        messages.error(request, error)
        return render(request, "tienda/producto_detalle.html", {
            "producto": producto,
            "form": form,
            "error_compra": error,
        })

    # Validaciones antes de llamar a la API (la API vuelve a validar el stock)
    try:
        cantidad = int(form["cantidad"])
    except ValueError:
        return volver("La cantidad debe ser un número entero.")
    if cantidad < 1:
        return volver("La cantidad mínima es 1.")
    if cantidad > producto["stock"]:
        return volver(f"Solo hay {producto['stock']} unidades disponibles.")
    if len(form["direccion"]) < 5:
        return volver("Escribe una dirección válida (mínimo 5 caracteres).")
    if len(form["ciudad"]) < 2:
        return volver("Escribe la ciudad.")
    telefono = "".join(ch for ch in form["telefono"] if ch.isdigit())
    if not 7 <= len(telefono) <= 15:
        return volver("El teléfono debe tener entre 7 y 15 dígitos.")

    envio = {
        "direccion": form["direccion"],
        "ciudad": form["ciudad"],
        "telefono": telefono,
        "observaciones": form["observaciones"],
    }
    try:
        pedido = servicios.crear_pedido(request.session["token"], producto_id, cantidad, envio)
    except ErrorAPI as e:
        respuesta = _sesion_expirada(request, e)
        if respuesta:
            return respuesta
        return volver(e.mensaje)

    request.session["ultimo_pedido"] = pedido["id"]
    return redirect("pedido_confirmacion")


@login_requerido
def pedido_confirmacion(request):
    pedido_id = request.session.pop("ultimo_pedido", None)
    if not pedido_id:
        return redirect("mis_pedidos")
    try:
        pedidos = servicios.mis_pedidos(request.session["token"])
    except ErrorAPI as e:
        respuesta = _sesion_expirada(request, e)
        if respuesta:
            return respuesta
        messages.error(request, e.mensaje)
        return redirect("mis_pedidos")
    pedido = next((p for p in pedidos if p["id"] == pedido_id), None)
    if not pedido:
        return redirect("mis_pedidos")
    return render(request, "tienda/pedido_confirmacion.html", {"pedido": pedido})


@login_requerido
def mis_pedidos(request):
    try:
        pedidos = servicios.mis_pedidos(request.session["token"])
    except ErrorAPI as e:
        respuesta = _sesion_expirada(request, e)
        if respuesta:
            return respuesta
        messages.error(request, e.mensaje)
        pedidos = []
    return render(request, "tienda/mis_pedidos.html", {"pedidos": pedidos})


# ---------- Admin: pedidos ----------
ESTADOS_PEDIDO = ("pendiente", "enviado", "entregado", "cancelado")


@admin_requerido
def admin_pedidos(request):
    try:
        pedidos = servicios.listar_pedidos(request.session["token"])
    except ErrorAPI as e:
        respuesta = _sesion_expirada(request, e)
        if respuesta:
            return respuesta
        messages.error(request, e.mensaje)
        pedidos = []
    return render(request, "tienda/admin_pedidos.html", {
        "pedidos": pedidos,
        "estados": ESTADOS_PEDIDO,
    })


@admin_requerido
@require_POST
def admin_pedido_estado(request, pedido_id):
    estado = request.POST.get("estado", "")
    if estado not in ESTADOS_PEDIDO:
        messages.error(request, "Estado no válido.")
        return redirect("admin_pedidos")
    try:
        servicios.cambiar_estado_pedido(request.session["token"], pedido_id, estado)
    except ErrorAPI as e:
        respuesta = _sesion_expirada(request, e)
        if respuesta:
            return respuesta
        messages.error(request, e.mensaje)
    else:
        messages.success(request, f"Pedido marcado como '{estado}'.")
    return redirect("admin_pedidos")
