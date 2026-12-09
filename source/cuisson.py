import bpy,sys,time
args=sys.argv[sys.argv.index('--')+1:]
src,out,res,samples=args[0],args[1],int(args[2]),int(args[3])
bpy.ops.wm.open_mainfile(filepath=src)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=samples
for n in ['BOOLEAN','BOOLEAN.002']:
    o=bpy.data.objects[n];o.hide_render=True;o.hide_set(True)
vl=bpy.context.view_layer
for name in ['Cube','Cube.001']:
    o=bpy.data.objects[name]
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);vl.objects.active=o
    for m in list(o.modifiers):bpy.ops.object.modifier_apply(modifier=m.name)
    # matériau propre à l'objet + UV dédiés à la cuisson
    o.active_material=o.active_material.copy()
    uv=o.data.uv_layers.new(name='bake');o.data.uv_layers.active=uv
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=0.004);bpy.ops.object.mode_set(mode='OBJECT')
    img=bpy.data.images.new('bake_'+name.replace('.',''),res,res,float_buffer=True)
    nt=o.active_material.node_tree;tn=nt.nodes.new('ShaderNodeTexImage');tn.image=img
    for n in nt.nodes:n.select=False
    tn.select=True;nt.nodes.active=tn
    t=time.time()
    bpy.ops.object.bake(type='COMBINED',margin=8,use_clear=True)
    print('baked',name,round(time.time()-t),flush=True)
    import numpy as np
    px=np.array(img.pixels[:]).reshape(-1,4);print('max',px[:,:3].max(),'p99',np.percentile(px[:,:3],99),flush=True)
    K=8.0
    lin=np.clip(px[:,:3]/K,0,1);srgb=np.where(lin<=0.0031308,lin*12.92,1.055*np.power(lin,1/2.4)-0.055)
    img2=bpy.data.images.new(img.name+'_png',res,res,alpha=False);img2.colorspace_settings.name='sRGB'
    img2.pixels[:]=np.concatenate([srgb,np.ones((len(srgb),1))],1).ravel().tolist()
    img2.filepath_raw=f'{out}/{img.name}.png';img2.file_format='PNG';img2.save();img=img2
    # remplace le matériau par une émission de la texture cuite (exporté en emissiveTexture)
    m=bpy.data.materials.new('BAKED_'+name.replace('.',''));m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
    o_=nt.nodes.new('ShaderNodeOutputMaterial');e=nt.nodes.new('ShaderNodeEmission');ti=nt.nodes.new('ShaderNodeTexImage');ti.image=img
    uvn=nt.nodes.new('ShaderNodeUVMap');uvn.uv_map='bake'
    nt.links.new(uvn.outputs[0],ti.inputs[0]);nt.links.new(ti.outputs[0],e.inputs[0]);e.inputs[1].default_value=K;nt.links.new(e.outputs[0],o_.inputs[0])
    o.data.materials.clear();o.data.materials.append(m)
    # garder uniquement l'UV de cuisson
    for u in [u for u in o.data.uv_layers if u.name!='bake']:o.data.uv_layers.remove(u)
bpy.ops.wm.save_as_mainfile(filepath=out+'/baked.blend')

for n in ['BOOLEAN','BOOLEAN.002']:bpy.data.objects.remove(bpy.data.objects[n])
bpy.ops.export_scene.gltf(filepath=out+'/scene.glb',export_format='GLB',export_apply=True,export_cameras=True,export_lights=False,export_yup=True,export_image_format='AUTO')
print('exported',flush=True)
