"""Opt-in prototype to reuse fixed 3D wheel GT3 packet metadata, no screen/OT changes."""
from pathlib import Path
import shutil,hashlib
root=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source')
file=root/'game/DrawTires.c'
source=file.read_bytes()
sha=hashlib.sha256(source).hexdigest()
assert sha=='1634c9b1a2f934a304adb717b515560abf84a9887aab5bea2de97ab7a82bb1b5',f'Source concurrently edited: {sha}'
assert b'DrawTires3D_GetCachedPacketTemplatesQa' not in source
nl=b'\r\n' if b'\r\n' in source else b'\n'
def enc(s):return s.encode('ascii').replace(b'\n',nl)
anchor=enc('static int DrawTires3D_RenderOverride(')
assert source.count(anchor)==1
helper=enc(r'''/* Temporary experiment: preassemble only immutable GT3 material metadata
 * (texture/UV/color) for wheels. Vertex transforms and all OT links remain
 * the exact previous implementation. Never enabled without explicit marker. */
static const DR_PSYX_TEX_GT3 *DrawTires3D_GetCachedPacketTemplatesQa(
    const struct NativeObjMesh *mesh)
{
    enum { MAX_TPL_MESHES=24 };
    struct TemplateSlot
    {
        const struct NativeObjMesh *mesh;
        DR_PSYX_TEX_GT3 *packets;
    };
    static struct TemplateSlot entries[MAX_TPL_MESHES];
    static int enabledChecked,enabled,used;
    if(!enabledChecked)
    {
        FILE *f=fopen("debug/tires_packet_template_qa.enable","rb");
        enabled=(f!=NULL);
        if(f) fclose(f);
        enabledChecked=1;
        if(enabled)Platform_Log("[TIRE PACKET QA] static packet templates enabled\\n");
    }
    if(!enabled || mesh==NULL || mesh->triangleCount<=0)return NULL;
    for(int i=0;i<used;++i)
        if(entries[i].mesh==mesh)return entries[i].packets;
    if(used>=MAX_TPL_MESHES)return NULL;
    DR_PSYX_TEX_GT3 *tpl=calloc((size_t)mesh->triangleCount,sizeof(*tpl));
    if(tpl==NULL)return NULL;
    for(int i=0;i<mesh->triangleCount;++i)
    {
        const struct NativeObjTriangle *tri=&mesh->triangles[i];
        DR_PSYX_TEX_GT3 *packet=&tpl[i];
        POLY_GT3 *p=&packet->poly;
        p->tag=0;
        p->clut=0;
        p->tpage=0;
        p->p1=0;
        p->p2=0;
        p->pad2=0;
        packet->code[0]=0xb3000000u | (tri->renderTexture & 0xffffffu);
        packet->code[1]=256u | (256u << 16);
        packet->nativeFlags=DR_PSYX_TEX_GT3_FLAG_HIRES_UV;
        setPolyGT3(p);
        u8 *colors[3]={&p->r0,&p->r1,&p->r2};
        u8 *uv[3]={&p->u0,&p->u1,&p->u2};
        for(int v=0;v<3;++v)
        {
            memcpy(colors[v],tri->v[v].renderColor,3);
            memcpy(uv[v],tri->v[v].renderUV,2);
            packet->uvFrac[v][0]=(int8_t)tri->v[v].renderUVFrac[0];
            packet->uvFrac[v][1]=(int8_t)tri->v[v].renderUVFrac[1];
        }
    }
    entries[used].mesh=mesh;
    entries[used].packets=tpl;
    ++used;
    Platform_Log("[TIRE PACKET QA] static template built triangles=%d meshes=%d\\n",
                 mesh->triangleCount,used);
    return tpl;
}

''')
patched=source.replace(anchor,helper+anchor,1)
old=enc('''\tif ((mesh == NULL) || (mesh->triangleCount <= 0))
\t\treturn 0;

\t/* One wheel-state lookup''')
new=enc('''\tif ((mesh == NULL) || (mesh->triangleCount <= 0))
\t\treturn 0;
\tconst DR_PSYX_TEX_GT3 *packetTemplates =
\t\tDrawTires3D_GetCachedPacketTemplatesQa(mesh);

\t/* One wheel-state lookup''')
assert patched.count(old)==1, 'override entry changed'
patched=patched.replace(old,new,1)
old=enc('''\t\t/* The native B3 decoder only reads the fields initialized below.
\t\t * A full packet memset for every wheel face is unnecessary. */
\t\tp->tag = 0;
\t\tp->clut = 0;
\t\tp->tpage = 0;
\t\tp->p1 = 0;
\t\tp->p2 = 0;
\t\tp->pad2 = 0;
\t\tpacket->code[0] = 0xb3000000 | (tri->renderTexture & 0xffffff);
\t\tpacket->code[1] = 256 | (256 << 16);
\t\tpacket->nativeFlags = DR_PSYX_TEX_GT3_FLAG_HIRES_UV;

\t\tsetPolyGT3(p);''')
new=enc('''\t\tif (packetTemplates != NULL)
\t\t{
\t\t\t/* Copy only the immutable source GT3, then patch geometry/depth. */
\t\t\tmemcpy(packet, &packetTemplates[i], sizeof(*packet));
\t\t}
\t\telse
\t\t{
\t\t\t/* Existing exact path when the QA marker is absent. */
\t\t\tp->tag = 0;
\t\t\tp->clut = 0;
\t\t\tp->tpage = 0;
\t\t\tp->p1 = 0;
\t\t\tp->p2 = 0;
\t\t\tp->pad2 = 0;
\t\t\tpacket->code[0] = 0xb3000000 | (tri->renderTexture & 0xffffff);
\t\t\tpacket->code[1] = 256 | (256 << 16);
\t\t\tpacket->nativeFlags = DR_PSYX_TEX_GT3_FLAG_HIRES_UV;
\t\t\tsetPolyGT3(p);
\t\t}''')
assert patched.count(old)==1,'B3 dynamic setup changed'
patched=patched.replace(old,new,1)
old=enc('''\t\t{
\t\t\tu8 *colors[3] = {&p->r0, &p->r1, &p->r2};
\t\t\tu8 *uv[3] = {&p->u0, &p->u1, &p->u2};

\t\t\tfor (int v = 0; v < 3; ++v)
\t\t\t{
\t\t\t\tmemcpy(colors[v], tri->v[v].renderColor, 3);
\t\t\t\tmemcpy(uv[v], tri->v[v].renderUV, 2);
\t\t\t\tpacket->uvFrac[v][0] = (int8_t)tri->v[v].renderUVFrac[0];
\t\t\t\tpacket->uvFrac[v][1] = (int8_t)tri->v[v].renderUVFrac[1];
\t\t\t}
\t\t}''')
new=enc('''\t\tif (packetTemplates == NULL)
\t\t{
\t\t\tu8 *colors[3] = {&p->r0, &p->r1, &p->r2};
\t\t\tu8 *uv[3] = {&p->u0, &p->u1, &p->u2};
\t\t\tfor (int v = 0; v < 3; ++v)
\t\t\t{
\t\t\t\tmemcpy(colors[v], tri->v[v].renderColor, 3);
\t\t\t\tmemcpy(uv[v], tri->v[v].renderUV, 2);
\t\t\t\tpacket->uvFrac[v][0] = (int8_t)tri->v[v].renderUVFrac[0];
\t\t\t\tpacket->uvFrac[v][1] = (int8_t)tri->v[v].renderUVFrac[1];
\t\t\t}
\t\t}''')
assert patched.count(old)==1, 'UV/color setup mismatch'
patched=patched.replace(old,new,1)
assert patched!=source
backup=root/'backups'/'tire_packet_templates_20261010'
backup.mkdir(parents=True,exist_ok=True)
b=backup/'DrawTires.c.before'
assert not b.exists(),'backup exists'
shutil.copy2(file,b)
assert b.read_bytes()==source
file.write_bytes(patched)
print('TIRE_PACKET_TEMPLATE_QA_PATCHED',sha,hashlib.sha256(patched).hexdigest(),'BACKUP',b,flush=True)
