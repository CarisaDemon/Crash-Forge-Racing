"""Repair and simplify the native predecoded vertex parameter plumbing."""
from pathlib import Path
p=Path(r'C:\Crash Team Racing\CTR v2.0.0 Source\game\226\226_00_DrawLevelOvr1P.c')
b=p.read_bytes()
s=b.decode('utf-8').replace('\r\n','\n')
for spaces in ('                                                  ','                                                       '):
    old=("enum DrawLevelOvr1PProjectedSource source\n"
         "#ifdef CTR_NATIVE\n"+spaces+", struct LevVertex *const *compiled\n"
         "#endif\n"+spaces+")")
    assert s.count(old)==1,(spaces,len(spaces),s.count(old))
    s=s.replace(old,"enum DrawLevelOvr1PProjectedSource source, struct LevVertex *const *compiled)",1)
old=("#ifdef CTR_NATIVE\n"
     "\tstruct LevVertex *const *compiled = DrawLevelOvr1P_GetCompiledBlockVertices(vertices, block);\n"
     "#define LEVEL_PREDECODE_ARGS , compiled\n"
     "#else\n"
     "#define LEVEL_PREDECODE_ARGS\n"
     "#endif")
new=("\tstruct LevVertex *const *compiled = NULL;\n"
     "#ifdef CTR_NATIVE\n"
     "\tcompiled = DrawLevelOvr1P_GetCompiledBlockVertices(vertices, block);\n"
     "#endif")
assert s.count(old)==2
s=s.replace(old,new)
assert s.count("source LEVEL_PREDECODE_ARGS")==6
s=s.replace("source LEVEL_PREDECODE_ARGS","source, compiled")
assert s.count("#undef LEVEL_PREDECODE_ARGS")==2
s=s.replace("#undef LEVEL_PREDECODE_ARGS\n","")
for marker in ("#else\n\tstruct LevVertex *vertex0 = &vertices[block->index[index0]];",
               ):
    assert s.count(marker)==2
    s=s.replace(marker,"#else\n\t(void)compiled;\n\tstruct LevVertex *vertex0 = &vertices[block->index[index0]];")
three=[
"DrawLevelOvr1P_ProjectListVertexTriple(vertices, block, projected, 0, 1, 2, DRAW_LEVEL_OVR1P_PROJECTED_SOURCE_POS_FLAGS)",
"DrawLevelOvr1P_ProjectListVertexTriple(vertices, block, projected, 3, 4, 5, DRAW_LEVEL_OVR1P_PROJECTED_SOURCE_POS_FLAGS)",
"DrawLevelOvr1P_ProjectListVertexTriple(vertices, block, projected, 6, 7, 8, DRAW_LEVEL_OVR1P_PROJECTED_SOURCE_POS_FLAGS)"]
for old in three:
    assert s.count(old)==1,(old,s.count(old))
    s=s.replace(old,old[:-1]+", NULL)")
assert "LEVEL_PREDECODE_ARGS" not in s
assert s.count("DrawLevelOvr1P_ProjectListVertexTriple(")==7
assert s.count("DrawLevelOvr1P_ProjectRenderedVertexTriple(")==4
p.write_bytes(s.replace('\n','\r\n').encode('utf-8'))
print("SUCCESS source signature updates. Seven list-triple references, four rendered-triple references.")
