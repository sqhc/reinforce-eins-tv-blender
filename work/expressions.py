"""Blender 5.2. Run this optional panel from the Text Editor, or install as an add-on."""
import bpy

bl_info = {"name": "Eins | Expressions", "version": (1, 0, 0),
           "blender": (5, 2, 0), "category": "Animation", "location": "3D View > N > Eins"}
RIG = "RIG-Reinforce"
PRESETS = (
    ("Neutral", {}),
    ("Blink", {"blink": 1.0}),
    ("Squint", {"squint": 1.0}),
    ("Wide", {"wide_open": 1.0}),
    ("Smile", {"smile": 1.0}),
    ("Open", {"open": 1.0}),
    ("Joy", {"smile": 1.0, "squint": 0.5}),
    ("Surprise", {"wide_open": 1.0, "open": 0.8}),
)


def select(index, strength=None):
    rig = bpy.data.objects[RIG]
    rig["Expression"] = index
    if strength is not None:
        rig["Intensity"] = float(strength)
    rig.update_tag()
    bpy.context.view_layer.update()


def install_controls():
    rig = bpy.data.objects[RIG]
    rig["Expression"] = 0
    rig["Intensity"] = 1.0
    labels = ", ".join(f"{i} {name}" for i, (name, _) in enumerate(PRESETS))
    rig.id_properties_ui("Expression").update(min=0, max=len(PRESETS)-1, default=0, description=labels)
    rig.id_properties_ui("Intensity").update(min=0.0, max=1.0, default=1.0,
                                            description="Blend from Neutral to the selected expression")
    for key in bpy.data.shape_keys:
        for block in key.key_blocks[1:]:
            terms = [f"{weights[block.name]}*(p=={i})" for i, (_, weights) in enumerate(PRESETS)
                     if block.name in weights]
            if not terms:
                raise ValueError(block.name)
            driver = block.driver_add("value").driver
            driver.type = 'SCRIPTED'
            for var, prop in [("p", "Expression"), ("s", "Intensity")]:
                v = driver.variables.new()
                v.name = var
                v.type = 'SINGLE_PROP'
                v.targets[0].id = rig
                v.targets[0].data_path = f'["{prop}"]'
            driver.expression = "s*(" + "+".join(terms) + ")"
    select(0)


class EINS_OT_expression(bpy.types.Operator):
    bl_idname = "eins.expression"
    bl_label = "Apply expression"
    bl_options = {'UNDO', 'REGISTER'}
    preset: bpy.props.IntProperty(min=0, max=len(PRESETS)-1)

    def execute(self, context):
        select(self.preset)
        return {'FINISHED'}


class EINS_PT_expressions(bpy.types.Panel):
    bl_label = "Expressions"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Eins"

    @classmethod
    def poll(cls, context):
        rig = context.scene.objects.get(RIG)
        return rig and "Expression" in rig and "Intensity" in rig

    def draw(self, context):
        rig = context.scene.objects[RIG]
        grid = self.layout.grid_flow(columns=2, even_columns=True, align=True)
        for i, (name, _) in enumerate(PRESETS):
            grid.operator("eins.expression", text=name, depress=rig["Expression"] == i).preset = i
        self.layout.prop(rig, '["Intensity"]', text="Intensity", slider=True)


def register():
    for cls in (EINS_OT_expression, EINS_PT_expressions):
        bpy.utils.register_class(cls)


def unregister():
    for cls in (EINS_PT_expressions, EINS_OT_expression):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
