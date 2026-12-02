"""
Normal Magic geometry-nodes modifiers treated as booleans for Hard Ops Ever Scroll.
No dependency on importing the Normal Magic add-on package.
"""

import bpy

from . import nm_sockets

NM_BOOLEAN_NODE_BASES = frozenset(
    {"Boolean Pro", "Boolean Extrude", "Boolean Trim", "Cut Groove"}
)


def _base_name(name: str) -> str:
    """Data-block name without Blender's '.001' style duplicate suffix."""
    stem, dot, suffix = name.rpartition(".")
    if dot and len(suffix) == 3 and suffix.isdigit():
        return stem
    return name


def nm_boolean_nodes_base_name(modifier: bpy.types.Modifier):
    if modifier.type != "NODES" or not modifier.node_group:
        return None
    return _base_name(modifier.node_group.name or "")


def is_nm_boolean_nodes_modifier(modifier: bpy.types.Modifier) -> bool:
    base = nm_boolean_nodes_base_name(modifier)
    return base is not None and base in NM_BOOLEAN_NODE_BASES


def _all_input_references(modifier: bpy.types.NodesModifier):
    """Every object / collection set on any input (node groups without standard referencing)."""
    referenced_objects = []
    collections = []
    for item in nm_sockets.input_items(modifier):
        value = nm_sockets.get_socket_by_identifier(modifier, item.identifier)
        if isinstance(value, bpy.types.Object):
            referenced_objects.append(value)
        elif isinstance(value, bpy.types.Collection):
            collections.append(value)
    return referenced_objects, collections


def get_generic_nm_references(modifier: bpy.types.NodesModifier):
    """
    Objects and collections referenced by a Normal Magic modifier.

    Standard Normal Magic referencing: the first unnamed menu picks Objects or Collection,
    the "Object Count" menu ("1".."6") says how many of the "Object" inputs are in use.
    """
    socket_ids = {}
    object_ids = []
    for item in nm_sockets.input_items(modifier):
        name = (item.name or "").lower()
        if name == "object":
            object_ids.append(item.identifier)
        elif name in ("", "object count", "collection"):
            socket_ids.setdefault(name, item.identifier)

    source = None
    if "" in socket_ids:
        source = nm_sockets.get_menu_item_by_identifier(modifier, socket_ids[""])
    if source is None:
        # Older node groups (e.g. early Boolean Pro) don't use the standard layout
        return _all_input_references(modifier)

    if source.lower() == "collection":
        collection = None
        if "collection" in socket_ids:
            collection = nm_sockets.get_socket_by_identifier(
                modifier, socket_ids["collection"]
            )
        return [], [collection] if collection is not None else []

    count = None
    if "object count" in socket_ids:
        count = nm_sockets.get_menu_item_by_identifier(
            modifier, socket_ids["object count"]
        )
    object_count = int(count) if count and count.isdigit() else 1
    referenced_objects = []
    for object_id in object_ids[:object_count]:
        object_ref = nm_sockets.get_socket_by_identifier(modifier, object_id)
        if object_ref:
            referenced_objects.append(object_ref)
    return referenced_objects, []


def _nm_boolean_referenced_objects(modifier: bpy.types.NodesModifier) -> list:
    if not is_nm_boolean_nodes_modifier(modifier):
        return []
    referenced_objects, collections = get_generic_nm_references(modifier)
    referenced_objects = list(referenced_objects)
    for collection in collections:
        if collection is None:
            continue
        referenced_objects.extend(collection.objects)
    return referenced_objects


def nm_boolean_scroll_cutter(modifier: bpy.types.Modifier):
    """First referenced mesh object by name, for Ever Scroll when multiple cutters exist."""
    if not is_nm_boolean_nodes_modifier(modifier):
        return None
    try:
        objs = _nm_boolean_referenced_objects(modifier)
    except Exception as err:
        # Never take Ever Scroll down with us: an unreadable modifier just has no cutter
        print(f"EverBridge: could not read cutters of '{modifier.name}': {err}")
        return None
    meshes = sorted(
        (o for o in objs if o and getattr(o, "type", None) == "MESH"),
        key=lambda o: o.name,
    )
    return meshes[0] if meshes else None
