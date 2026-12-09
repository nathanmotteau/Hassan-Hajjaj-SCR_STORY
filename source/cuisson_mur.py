# Cuisson « mur » : la niche de gauche est creusée dans un grand mur blanc continu,
# éclairé par la même lampe ; les deux niches gardent la composition de la scène.
import bpy,sys,time,mathutils
import numpy as np
args=sys.argv[sys.argv.index('--')+1:]
src,out,res_frame,res_wall,samples=args[0],args[1],int(args[2]),int(args[3]),int(args[4])
bpy.ops.wm.open_mainfile(filepath=src)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=samples
vl=bpy.context.view_layer
def sel(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);vl.objects.active=o
# les deux niches sont gardées et creusées dans un mur continu
cuts=[bpy.data.objects['BOOLEAN'],bpy.data.objects['BOOLEAN.002']]
cube=bpy.data.objects['Cube'];cube2=bpy.data.objects['Cube.001']
for c in [cube,cube2]:
    sel(c)
    for m in list(c.modifiers):bpy.ops.object.modifier_apply(modifier=m.name)
# case de droite : une fente dans le plafond et une dans le plancher, juste derrière l'ouverture,
# par où le tissu passe (en haut) et tombe (en bas). Le haut de l'écran est -x dans Blender.
for x0,x1 in [(-0.62,-0.40),(0.40,0.62)]:
    bpy.ops.mesh.primitive_cube_add(size=1,location=((x0+x1)/2,0.31,0.795))
    f=vl.objects.active;f.scale=(x1-x0,0.52,0.06)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    sel(cube2);mod=cube2.modifiers.new('fente','BOOLEAN');mod.object=f;mod.operation='DIFFERENCE'
    bpy.ops.object.modifier_apply(modifier='fente');bpy.data.objects.remove(f)
ws=[cube.matrix_world@v.co for v in cube.data.vertices]+[cube2.matrix_world@v.co for v in cube2.data.vertices]
top=max(v.z for v in ws);cx=sum(v.x for v in ws)/len(ws);cy=sum(v.y for v in ws)/len(ws)
print('top',top,'center',cx,cy,flush=True)
# le mur : une fine planche (0,5 mm) posée sur la face du cadre, sans faces coplanaires avec la niche
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,top+0.00045))
wall=vl.objects.active;wall.name='Mur';wall.scale=(3.2,3.2,0.0005)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
for i,cut in enumerate(cuts):
    mod=wall.modifiers.new(f'trou{i}','BOOLEAN');mod.object=cut;mod.operation='DIFFERENCE'
    bpy.ops.object.modifier_apply(modifier=f'trou{i}')
wall.data.materials.clear();wall.data.materials.append(cube.active_material.copy())
for cut in cuts:cut.hide_render=True;cut.hide_set(True)
def bake(o,res):
    sel(o)
    o.active_material=o.active_material.copy()
    uv=o.data.uv_layers.new(name='bake');o.data.uv_layers.active=uv
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=0.002);bpy.ops.object.mode_set(mode='OBJECT')
    img=bpy.data.images.new('bake_'+o.name.replace('.',''),res,res,float_buffer=True)
    nt=o.active_material.node_tree;tn=nt.nodes.new('ShaderNodeTexImage');tn.image=img
    for n in nt.nodes:n.select=False
    tn.select=True;nt.nodes.active=tn
    t=time.time();bpy.ops.object.bake(type='COMBINED',margin=8,use_clear=True);print('baked',o.name,round(time.time()-t),flush=True)
    return img,uv
baked={}
for o,res in [(cube,res_frame),(cube2,res_frame),(wall,res_wall)]:baked[o.name]=bake(o,res)
K=8.0
for o in [cube,cube2,wall]:
    img,uv=baked[o.name]
    px=np.array(img.pixels[:]).reshape(-1,4)
    lin=np.clip(px[:,:3]/K,0,1);srgb=np.where(lin<=0.0031308,lin*12.92,1.055*np.power(lin,1/2.4)-0.055)
    img2=bpy.data.images.new(img.name+'_png',img.size[0],img.size[1],alpha=False);img2.colorspace_settings.name='sRGB'
    img2.pixels[:]=np.concatenate([srgb,np.ones((len(srgb),1))],1).ravel().tolist()
    img2.filepath_raw=f'{out}/{img.name}.png';img2.file_format='PNG';img2.save()
    m=bpy.data.materials.new('BAKED_'+o.name.replace('.',''));m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
    o_=nt.nodes.new('ShaderNodeOutputMaterial');e=nt.nodes.new('ShaderNodeEmission');ti=nt.nodes.new('ShaderNodeTexImage');ti.image=img2
    uvn=nt.nodes.new('ShaderNodeUVMap');uvn.uv_map='bake'
    nt.links.new(uvn.outputs[0],ti.inputs[0]);nt.links.new(ti.outputs[0],e.inputs[0]);e.inputs[1].default_value=K;nt.links.new(e.outputs[0],o_.inputs[0])
    o.data.materials.clear();o.data.materials.append(m)
    for u in [u for u in o.data.uv_layers if u.name!='bake']:o.data.uv_layers.remove(u)
for cut in cuts:bpy.data.objects.remove(cut)
bpy.ops.wm.save_as_mainfile(filepath=out+'/baked_mur.blend')
bpy.ops.export_scene.gltf(filepath=out+'/scene.glb',export_format='GLB',export_apply=True,export_cameras=True,export_lights=False,export_yup=True,export_image_format='AUTO')
print('exported',flush=True)
