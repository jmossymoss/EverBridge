"""
Geometry-nodes modifier inputs by display name (Normal Magic compatible).
Self-contained for EverBridge.

Blender 5.2 moved node modifier inputs off ID properties (``modifier[identifier]``) onto
``modifier.properties.inputs.<identifier>.value``, and menu inputs now store the enum
identifier string instead of an int. Both storage layouts are handled here.
"""

import bpy


def input_items(modifier: bpy.types.NodesModifier) -> list:
    """Interface input sockets of the modifier's node group (panels and outputs skipped)."""
    node_group = getattr(modifier, "node_group", None)
    if not node_group:
        return []
    try:
        items_tree = node_group.interface.items_tree
    except Exception:
        return []
    found = []
    for item in items_tree:
        # Panels can share a name with a socket
        if getattr(item, "item_type", "SOCKET") != "SOCKET":
            continue
        if getattr(item, "in_out", "INPUT") != "INPUT":
            continue
        found.append(item)
    return found


def socket_name_from_display_name(
    modifier: bpy.types.NodesModifier, socket_name: str, index: int = 0
):
    """Map input display name to its identifier. Index selects duplicate display names."""
    wanted = (socket_name or "").lower()
    matching = [
        item.identifier
        for item in input_items(modifier)
        if (item.name or "").lower() == wanted
    ]
    if index >= len(matching):
        return None
    return matching[index]


def _input_socket(modifier: bpy.types.NodesModifier, identifier: str):
    """Blender 5.2+ input property holder, None on older versions or if the input is missing."""
    props = getattr(modifier, "properties", None)
    inputs = getattr(props, "inputs", None)
    if inputs is None:
        return None
    return getattr(inputs, identifier, None)


def _uses_properties_api(modifier: bpy.types.NodesModifier) -> bool:
    props = getattr(modifier, "properties", None)
    return getattr(props, "inputs", None) is not None


def get_socket_by_identifier(modifier: bpy.types.NodesModifier, identifier: str):
    """Stored value of an input. Menus: enum identifier string (5.2+) or int (older)."""
    if _uses_properties_api(modifier):
        socket = _input_socket(modifier, identifier)
        return getattr(socket, "value", None)
    try:
        return modifier.get(identifier)
    except Exception:
        return None


def set_socket_by_identifier(
    modifier: bpy.types.NodesModifier, identifier: str, value
) -> bool:
    """Write the stored value of an input. Returns False if it could not be set."""
    try:
        if _uses_properties_api(modifier):
            socket = _input_socket(modifier, identifier)
            if socket is None:
                return False
            socket.value = value
        else:
            modifier[identifier] = value
    except Exception:
        return False
    return True


def menu_items(modifier: bpy.types.NodesModifier, identifier: str) -> list:
    """[(item name, stored value)] of a menu input, empty if the input isn't a menu."""
    if _uses_properties_api(modifier):
        socket = _input_socket(modifier, identifier)
        if socket is None:
            return []
        try:
            value_prop = socket.rna_type.properties.get("value")
        except Exception:
            return []
        enum_items = getattr(value_prop, "enum_items", None) or ()
        return [(item.name, item.identifier) for item in enum_items]
    try:
        if identifier not in modifier.keys():
            return []
        ui = modifier.id_properties_ui(identifier).as_dict()
    except Exception:
        return []
    # (identifier, name, description, icon, value)
    return [(item[1], item[4]) for item in ui.get("items", ())]


def get_menu_item_by_identifier(modifier: bpy.types.NodesModifier, identifier: str):
    """Name of the item a menu input is set to, None if it isn't a menu."""
    items = menu_items(modifier, identifier)
    if not items:
        return None
    stored = get_socket_by_identifier(modifier, identifier)
    for name, value in items:
        if value == stored:
            return name
    return None


def set_menu_item_by_identifier(
    modifier: bpy.types.NodesModifier, identifier: str, item_name: str
) -> bool:
    """Set a menu input by item name (case-insensitive). False if no such menu item."""
    wanted = (item_name or "").lower()
    for name, stored in menu_items(modifier, identifier):
        if (name or "").lower() == wanted:
            return set_socket_by_identifier(modifier, identifier, stored)
    return False


def get_socket_by_name(
    modifier: bpy.types.NodesModifier, socket_name: str, index: int = 0
):
    ident = socket_name_from_display_name(modifier, socket_name, index)
    if ident is None:
        return None
    return get_socket_by_identifier(modifier, ident)


def set_socket_by_name(
    modifier: bpy.types.NodesModifier, socket_name: str, value, index: int = 0
) -> bool:
    ident = socket_name_from_display_name(modifier, socket_name, index)
    if ident is None:
        return False
    return set_socket_by_identifier(modifier, ident, value)
