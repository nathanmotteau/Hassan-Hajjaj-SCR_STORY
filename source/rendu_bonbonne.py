import bpy,sys,mathutils,math,time,os
args=sys.argv[sys.argv.index('--')+1:]
blend,out,res,samples,nfr,only=args[0],args[1],int(args[2]),int(args[3]),int(args[4]),args[5] if len(args)>5 else ''
bpy.ops.wm.open_mainfile(filepath=blend)
s=bpy.context.scene
s.render.resolution_x=res;s.render.resolution_y=res*3//4;s.render.resolution_percentage=100
s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.device='CPU'
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=86
if os.environ.get('CROP'):
    s.render.use_border=True;s.render.use_crop_to_border=True;s.render.border_min_x=0;s.render.border_max_x=.5;s.render.border_min_y=0;s.render.border_max_y=1
o=bpy.data.objects['defaultMaterial']
M0=o.matrix_world.copy()
# centre de la bonbonne : centre de sa boîte englobante en monde
pts=[M0@mathutils.Vector(c) for c in o.bound_box]
c=sum(pts,mathutils.Vector())/8
axis=(M0.to_3x3()@mathutils.Vector((0,0,1))).normalized()
os.makedirs(out,exist_ok=True)
frames=[int(f) for f in only.split(',')] if only else range(nfr)
for i in frames:
    a=2*math.pi*i/nfr
    R=mathutils.Matrix.Rotation(a,4,axis)
    o.matrix_world=mathutils.Matrix.Translation(c)@R@mathutils.Matrix.Translation(-c)@M0
    t=time.time();s.render.filepath=os.path.join(out,f'{i:03d}.jpg');bpy.ops.render.render(write_still=True)
    print('frame',i,round(time.time()-t,1),flush=True)
