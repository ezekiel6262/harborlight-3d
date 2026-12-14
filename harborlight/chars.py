# Realistic builds of the two original characters, Maro and Wren, via MakeHuman/MPFB.
# All assets are MakeHuman CC0 system assets + CC0 visemes01/faceunits01 packs.
import bpy
from .mpfb import HumanService, TargetService, FaceService, data_dir



def _tint(objs, match, rgb, rough=None):
    for o in objs:
        if match not in o.name.lower():
            continue
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.use_nodes:
                continue
            for n in list(m.node_tree.nodes):
                if n.type == 'BSDF_PRINCIPLED':
                    bc = n.inputs['Base Color']
                    if bc.is_linked:
                        src = bc.links[0].from_socket
                        mix = m.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
                        mix.inputs['Factor'].default_value = 1.0
                        m.node_tree.links.new(src, mix.inputs[6]); mix.inputs[7].default_value = (*rgb, 1)
                        m.node_tree.links.new(mix.outputs[2], bc)
                    else:
                        bc.default_value = (*rgb, 1)
                    if rough is not None and not n.inputs['Roughness'].is_linked:
                        n.inputs['Roughness'].default_value = rough


def _eyes(objs, major, minor):
    for o in objs:
        if 'high-poly' not in o.name: continue
        for slot in o.material_slots:
            for n in slot.material.node_tree.nodes:
                if n.type == 'GROUP':
                    for name, col in (('IrisMajorColor', major), ('IrisMinorColor', minor)):
                        if name in n.inputs: n.inputs[name].default_value = (*col, 1)


def _build(name, macro_vals, race, skin, parts, clothes):
    D = data_dir()
    before = set(bpy.data.objects)
    macro = TargetService.get_default_macro_info_dict()
    macro.update(macro_vals); macro['race'] = race
    body = HumanService.create_human(macro_detail_dict=macro); body.name = f'{name}_body'
    rig = HumanService.add_builtin_rig(body, 'default'); rig.name = f'{name}_rig'
    HumanService.set_character_skin(f'{D}/skins/{skin}/{skin}.mhmat', body, skin_type='ENHANCED_SSS')
    for kind, path in parts:
        HumanService.add_mhclo_asset(f'{D}/{path}', body, asset_type=kind, subdiv_levels=1)
    for c in clothes:
        HumanService.add_mhclo_asset(f'{D}/clothes/{c}/{c}.mhclo', body, asset_type='Clothes', subdiv_levels=1)
    # facial animation: Microsoft visemes + ARKit face units, propagated to brows/lashes/teeth/hair
    FaceService.load_targets(body, load_microsoft_visemes=True, load_arkit_faceunits=True)
    FaceService.interpolate_targets(body)
    new = [o for o in bpy.data.objects if o not in before]
    return body, rig, new


def make_maro():
    body, rig, objs = _build('maro',
        {'gender': 1.0, 'age': 0.62, 'muscle': 0.95, 'weight': 0.7, 'height': 0.6, 'proportions': 0.8},
        {'asian': 0.2, 'caucasian': 0.25, 'african': 0.55}, 'middleage_african_male',
        [('eyes', 'eyes/high-poly/high-poly.mhclo'), ('eyebrows', 'eyebrows/eyebrow004/eyebrow004.mhclo'),
         ('eyelashes', 'eyelashes/eyelashes02/eyelashes02.mhclo'), ('teeth', 'teeth/teeth_base/teeth_base.mhclo'),
         ('hair', 'hair/short04/short04.mhclo')],
        ['male_casualsuit05', 'shoes02'])
    _tint(objs, 'short04', (0.1, 0.45, 0.25))
    _tint(objs, 'casualsuit05', (0.2, 0.28, 0.5), rough=0.85)
    _tint(objs, 'shoes02', (0.45, 0.3, 0.2))
    _eyes(objs, (0.09, 0.05, 0.025), (0.16, 0.09, 0.04))
    return body, rig, objs


def make_wren():
    body, rig, objs = _build('wren',
        {'gender': 0.0, 'age': 0.44, 'muscle': 0.62, 'weight': 0.38, 'height': 0.5, 'proportions': 0.75},
        {'asian': 0.3, 'caucasian': 0.5, 'african': 0.2}, 'young_caucasian_female',
        [('eyes', 'eyes/high-poly/high-poly.mhclo'), ('eyebrows', 'eyebrows/eyebrow001/eyebrow001.mhclo'),
         ('eyelashes', 'eyelashes/eyelashes02/eyelashes02.mhclo'), ('teeth', 'teeth/teeth_base/teeth_base.mhclo'),
         ('hair', 'hair/bob02/bob02.mhclo')],
        ['male_casualsuit01', 'shoes01'])
    _tint(objs, 'bob02', (0.22, 0.06, 0.035))          # dark copper
    _tint(objs, 'casualsuit01', (0.32, 0.36, 0.24), rough=0.85)  # dark olive work shirt + jeans
    _eyes(objs, (0.18, 0.2, 0.1), (0.3, 0.25, 0.12))   # hazel
    return body, rig, objs
