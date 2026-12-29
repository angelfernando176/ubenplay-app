"""Construccion del menu dinamico del panel admin segun el rol del usuario
logueado (tablas manage_menu / rol_menu / rol).
"""
from models import ManageMenu, RolMenu

# manage_menu no tiene columna de ruta/URL (esquema dado por el usuario), asi
# que el submenu se mapea a su endpoint real por texto_menu.
_RUTAS = {
    'Importar': '/import',
    'Palabras': '/words',
    'Oraciones': '/oraciones',
    'Activar Lecciones': '/activar-lecciones',
    'Dashboard': '/',
    'Usuarios': '/users',
    'Estudiantes': '/usuarios',
}


def build_menu_tree(id_rol):
    """Lista de menus de nivel 1 visibles para id_rol, cada uno con sus
    submenus (nivel 2) tambien visibles para ese rol. [] si id_rol no tiene
    ninguna fila en rol_menu (fail-closed: sin fila, sin menu).
    """
    if not id_rol:
        return []

    ids_visibles = {rm.id_menu for rm in RolMenu.query.filter_by(id_rol=id_rol).all()}
    if not ids_visibles:
        return []

    items = {m.id: m for m in ManageMenu.query.filter(ManageMenu.id.in_(ids_visibles)).all()}
    padres = sorted((m for m in items.values() if m.nivel == 1), key=lambda m: m.id)

    arbol = []
    for padre in padres:
        hijos = sorted(
            (m for m in items.values() if m.nivel == 2 and m.codigo_padre == padre.id),
            key=lambda m: m.id,
        )
        if not hijos:
            continue
        arbol.append({
            'texto': padre.texto_menu,
            'hijos': [
                {'texto': h.texto_menu, 'descripcion': h.descripcion or '',
                 'url': _RUTAS.get(h.texto_menu, '#')}
                for h in hijos
            ],
        })
    return arbol
