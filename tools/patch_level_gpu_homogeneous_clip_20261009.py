from pathlib import Path
import hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
path=root/'platform'/'native_level_pc.c'
backup=root/'backups'/'level_pc_homogeneous_clip_20261009'
backup.mkdir(exist_ok=True,parents=True)
raw=path.read_bytes();b=backup/'native_level_pc.c.original'
if not b.exists():b.write_bytes(raw)
assert b.read_bytes()==raw,'Concurrent source edit: abort'
s=raw.decode('utf8').replace('\r\n','\n')
old=r'''\t\t" float z=max(eye.z,1.0);\n"
\t\t" vec2 p=eye.xy*(u_screen/z);\n"
\t\t" p.x *= u_wide;\n"
\t\t" vec2 ndc=vec2(p.x*2.0/u_viewport.x,-p.y*2.0/u_viewport.y);\n"
\t\t" gl_Position=vec4(ndc,0.0,1.0);\n"'''.replace('\\t','\t')
new=r'''\t\t" float nearZ=max(1.0,u_screen*0.5+1.0);\n"
\t\t" vec2 clipXY=vec2(2.0*eye.x*u_screen*u_wide/u_viewport.x,\n"
\t\t"                 -2.0*eye.y*u_screen/u_viewport.y);\n"
\t\t" gl_Position=vec4(clipXY,eye.z-2.0*nearZ,eye.z);\n"'''.replace('\\t','\t')
assert s.count(old)==1,('wireframe',s.count(old))
s=s.replace(old,new,1)
old=r'''\t\t" float depth=max(eye.z,1.0);\n"
\t\t" vec2 screen=eye.xy*(u_screen/depth);\n"
\t\t" screen.x *= u_wide;\n"
\t\t" vec2 ndc=vec2(screen.x*2.0/u_viewport.x,-screen.y*2.0/u_viewport.y);\n"
\t\t" gl_Position=vec4(ndc,clamp(depth/65535.0*2.0-1.0,-0.9999,0.9999),1.0);\n"
\t\t" v_ditherCoord=screen + u_viewport * 0.5;\n"
\t\t" v_texcoord=vec4(a_texcoord.xy,2.0,a_texcoord.w);\n"
\t\t" float q=4096.0/depth;\n"
\t\t" v_texcoord_persp=vec3(v_texcoord.xy*q,q);\n"'''.replace('\\t','\t')
new=r'''\t\t" float nearZ=max(1.0,u_screen*0.5+1.0);\n"
\t\t" vec2 clipXY=vec2(2.0*eye.x*u_screen*u_wide/u_viewport.x,\n"
\t\t"                 -2.0*eye.y*u_screen/u_viewport.y);\n"
\t\t" gl_Position=vec4(clipXY,eye.z-2.0*nearZ,eye.z);\n"
\t\t" vec2 screen=(eye.xy*u_screen/max(eye.z,nearZ))*vec2(u_wide,1.0);\n"
\t\t" v_ditherCoord=screen + u_viewport * 0.5;\n"
\t\t" v_texcoord=vec4(a_texcoord.xy,2.0,a_texcoord.w);\n"
\t\t" v_texcoord_persp=vec3(v_texcoord.xy,1.0);\n"'''.replace('\\t','\t')
assert s.count(old)==1,('material',s.count(old))
s=s.replace(old,new,1)
old=r'blocks\\n",'
new=r'blocks\n",'
assert s.count(old)==1,('lognewline',s.count(old))
s=s.replace(old,new,1)
path.write_bytes(s.replace('\n','\r\n').encode('utf8'))
print('CLIPPING_PATCHED',path)
print('BACKUP_SHA256',hashlib.sha256(raw).hexdigest())
print('NEW_SHA256',hashlib.sha256(path.read_bytes()).hexdigest())
print('GL_POSITION_W=EYE_DEPTH; CLIP_BEHIND_CAMERA; PERSPECTIVE_TEXCOORD')
