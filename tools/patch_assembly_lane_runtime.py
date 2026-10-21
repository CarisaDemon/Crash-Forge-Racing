from pathlib import Path
p = Path(r"C:\Crash Team Racing\CTR v2.0.0 Source\platform\native_obj.c")
s = p.read_text(encoding="utf-8")

marker = '''struct Model *NativeObj_LoadVanillaBodyPatch(const char *characterSlug, const char *headerName)
'''
if marker not in s:
    raise SystemExit("insert marker not found")

code = r'''
/* -------------------------------------------------------------------------
 * First custom-track prototype: Assembly Lane (CNK N-Gage)
 *
 * Crash Cove's retail LEV is temporarily used only as the game-mode/TT shell.
 * The actual visible/collidable road comes from mods/tracks/assembly_lane.
 * ------------------------------------------------------------------------- */

static struct Model *s_customTrackModel;
static struct Instance *s_customTrackInstance;
static struct Level *s_customTrackLevel;

static struct QuadBlock s_customTrackGroundQuad = {
    .quadFlags = QUADBLOCK_FLAG_GROUND,
    .terrain_type = TERRAIN_ASPHALT,
    .checkpointIndex = 0xff,
};

static struct QuadBlock s_customTrackWallQuad = {
    .quadFlags = QUADBLOCK_FLAG_COLLISION_SURFACE,
    .terrain_type = TERRAIN_ASPHALT,
    .checkpointIndex = 0xff,
};

static int NativeObj_CustomTrack_ShouldRun(const struct GameTracker *gt)
{
    if (gt == NULL || gt->level1 == NULL)
        return 0;

    if (gt->levelID != CRASH_COVE)
        return 0;

    if ((gt->gameMode1 & TIME_TRIAL) == 0)
        return 0;

    if ((gt->gameMode1 & (MAIN_MENU | GAME_CUTSCENE | LOADING)) != 0)
        return 0;

    return 1;
}

int NativeObj_CustomTrack_IsActive(void)
{
    return NativeObj_CustomTrack_ShouldRun(sdata ? sdata->gGT : NULL);
}

static void NativeObj_CustomTrack_SetIdentity(MATRIX *m)
{
    memset(m, 0, sizeof(*m));
    m->m[0][0] = FP_ONE;
    m->m[1][1] = FP_ONE;
    m->m[2][2] = FP_ONE;
}

void NativeObj_CustomTrack_Update(struct GameTracker *gt)
{
    if (!NativeObj_CustomTrack_ShouldRun(gt))
    {
        s_customTrackInstance = NULL;
        s_customTrackLevel = NULL;
        return;
    }

    if (s_customTrackLevel != gt->level1)
    {
        s_customTrackLevel = gt->level1;
        s_customTrackInstance = NULL;
    }

    if (s_customTrackModel == NULL)
        s_customTrackModel = NativeObj_LoadStaticTrack("assembly_lane");

    if (s_customTrackModel == NULL || s_customTrackInstance != NULL)
        return;

    s_customTrackInstance =
        INSTANCE_Birth3D(s_customTrackModel, "assembly_lane", NULL);

    if (s_customTrackInstance == NULL)
        return;

    NativeObj_CustomTrack_SetIdentity(&s_customTrackInstance->matrix);
    s_customTrackInstance->flags |=
        DRAW_INSTANCE | VISIBLE_DURING_GAMEPLAY | DRAW_HUGE;

    /* Native OBJ draw dispatch expects one of the supported retail
       Instance+0x5c setup selectors. Zero-color keeps authored vertex/texture
       colors intact without depending on a level-instance lighting callback. */
    s_customTrackInstance->funcPtr[0] =
        (void *)(uintptr_t)0x8006c974u;

    s_customTrackInstance->alphaScale = 0;
    s_customTrackInstance->depthBiasNormal = 0xfe;
    s_customTrackInstance->depthBiasSecondary = 0x0c;

    SDL_Log("Custom track: Assembly Lane TT instance created");
}

int NativeObj_CustomTrack_GetSpawn(int *x, int *y, int *z, int *rotY)
{
    if (!NativeObj_CustomTrack_IsActive())
        return 0;

    /* Source start stripe center is roughly (-2338.5, 0, -336.5).
       With the 0.008 preprocessing scale and the native OBJ model scale this
       lands around (-4640, 0, -668) in CTR world units. Start a little behind
       the line, facing +X. */
    if (x) *x = -4860;
    if (y) *y = 128;
    if (z) *z = -668;
    if (rotY) *rotY = ANG_HALF_PI;
    return 1;
}

static const struct NativeObjMesh *NativeObj_CustomTrack_Mesh(void)
{
    if (s_customTrackModel == NULL)
        return NULL;
    return NativeObj_GetMesh(s_customTrackModel);
}

static int NativeObj_CustomTrack_MaterialSolid(
    const struct NativeObjMaterial *m)
{
    if (m == NULL)
        return 0;

    if (strstr(m->name, "NotSolid") != NULL)
        return 0;

    if (strstr(m->name, "Pit") != NULL)
        return 0;

    return 1;
}

static int NativeObj_CustomTrack_MaterialWall(
    const struct NativeObjMaterial *m)
{
    return m != NULL && strstr(m->name, "Wall") != NULL;
}

static int NativeObj_CustomTrack_MaterialSlow(
    const struct NativeObjMaterial *m)
{
    return m != NULL && strstr(m->name, "MoveSlow") != NULL;
}

static void NativeObj_CustomTrack_WorldVertex(
    const struct NativeObjVertex *v,
    float out[3])
{
    const struct ModelHeader *mh = &s_customTrackModel->headers[0];

    out[0] = v->renderP[0] * (float)mh->scale.x / 4096.0f;
    out[1] = v->renderP[1] * (float)mh->scale.y / 4096.0f;
    out[2] = v->renderP[2] * (float)mh->scale.z / 4096.0f;

    if (s_customTrackInstance != NULL)
    {
        out[0] += (float)s_customTrackInstance->matrix.t[0];
        out[1] += (float)s_customTrackInstance->matrix.t[1];
        out[2] += (float)s_customTrackInstance->matrix.t[2];
    }
}

static float NativeObj_CustomTrack_Dot3(
    const float a[3], const float b[3])
{
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
}

static void NativeObj_CustomTrack_Sub3(
    const float a[3], const float b[3], float out[3])
{
    out[0] = a[0] - b[0];
    out[1] = a[1] - b[1];
    out[2] = a[2] - b[2];
}

static void NativeObj_CustomTrack_Cross3(
    const float a[3], const float b[3], float out[3])
{
    out[0] = a[1]*b[2] - a[2]*b[1];
    out[1] = a[2]*b[0] - a[0]*b[2];
    out[2] = a[0]*b[1] - a[1]*b[0];
}

static int NativeObj_CustomTrack_Normal(
    const float a[3], const float b[3], const float c[3],
    float n[3])
{
    float ab[3], ac[3];
    NativeObj_CustomTrack_Sub3(b, a, ab);
    NativeObj_CustomTrack_Sub3(c, a, ac);
    NativeObj_CustomTrack_Cross3(ab, ac, n);

    float len2 = NativeObj_CustomTrack_Dot3(n, n);
    if (len2 < 0.000001f)
        return 0;

    float invLen = 1.0f / sqrtf(len2);
    n[0] *= invLen;
    n[1] *= invLen;
    n[2] *= invLen;
    return 1;
}

static int NativeObj_CustomTrack_PointInTri3D(
    const float p[3],
    const float a[3], const float b[3], const float c[3],
    const float n[3])
{
    const float eps = -0.75f;
    float edge[3], rel[3], cross[3];

    NativeObj_CustomTrack_Sub3(b, a, edge);
    NativeObj_CustomTrack_Sub3(p, a, rel);
    NativeObj_CustomTrack_Cross3(edge, rel, cross);
    if (NativeObj_CustomTrack_Dot3(cross, n) < eps)
        return 0;

    NativeObj_CustomTrack_Sub3(c, b, edge);
    NativeObj_CustomTrack_Sub3(p, b, rel);
    NativeObj_CustomTrack_Cross3(edge, rel, cross);
    if (NativeObj_CustomTrack_Dot3(cross, n) < eps)
        return 0;

    NativeObj_CustomTrack_Sub3(a, c, edge);
    NativeObj_CustomTrack_Sub3(p, c, rel);
    NativeObj_CustomTrack_Cross3(edge, rel, cross);
    if (NativeObj_CustomTrack_Dot3(cross, n) < eps)
        return 0;

    return 1;
}

static int NativeObj_CustomTrack_PointInTriXZ(
    float x, float z,
    const float a[3], const float b[3], const float c[3],
    float *wa, float *wb, float *wc)
{
    float denom =
        (b[2] - c[2]) * (a[0] - c[0]) +
        (c[0] - b[0]) * (a[2] - c[2]);

    if (fabsf(denom) < 0.00001f)
        return 0;

    float u =
        ((b[2] - c[2]) * (x - c[0]) +
         (c[0] - b[0]) * (z - c[2])) / denom;
    float v =
        ((c[2] - a[2]) * (x - c[0]) +
         (a[0] - c[0]) * (z - c[2])) / denom;
    float w = 1.0f - u - v;

    const float eps = -0.0025f;
    if (u < eps || v < eps || w < eps)
        return 0;

    if (wa) *wa = u;
    if (wb) *wb = v;
    if (wc) *wc = w;
    return 1;
}

static s16 NativeObj_CustomTrack_NormalS16(float v)
{
    int out = (int)lroundf(v * 4096.0f);
    if (out < -4096) out = -4096;
    if (out > 4096) out = 4096;
    return (s16)out;
}

static void NativeObj_CustomTrack_SetHit(
    struct ScratchpadStruct *sps,
    struct QuadBlock *quad,
    const float hit[3],
    const float normal[3],
    int hitFraction)
{
    SVec3 pos = {
        .x = (s16)lroundf(hit[0]),
        .y = (s16)lroundf(hit[1]),
        .z = (s16)lroundf(hit[2]),
    };

    sps->boolDidTouchQuadblock = 1;
    sps->hit.ptrQuadblock = quad;
    sps->hit.hitPos = pos;
    sps->Union.QuadBlockColl.hitPos = pos;
    sps->hit.plane.normal.x = NativeObj_CustomTrack_NormalS16(normal[0]);
    sps->hit.plane.normal.y = NativeObj_CustomTrack_NormalS16(normal[1]);
    sps->hit.plane.normal.z = NativeObj_CustomTrack_NormalS16(normal[2]);
    sps->hit.reorderResult = COLL_TRIANGLE_CLIP_FACE;
    sps->hit.triangleID = 0;
    sps->hitFraction = hitFraction;

    sps->hitLevelTriangle.v0 = NULL;
    sps->hitLevelTriangle.v1 = NULL;
    sps->hitLevelTriangle.v2 = NULL;
}

int NativeObj_CustomTrack_VerticalProbe(
    int x, int yA, int yB, int z,
    struct ScratchpadStruct *sps)
{
    const struct NativeObjMesh *mesh = NativeObj_CustomTrack_Mesh();
    if (!NativeObj_CustomTrack_IsActive() || mesh == NULL || sps == NULL)
        return 0;

    float lowY = (float)((yA < yB) ? yA : yB);
    float highY = (float)((yA > yB) ? yA : yB);
    float bestY = -1000000.0f;
    float bestN[3] = {0.0f, 1.0f, 0.0f};
    const struct NativeObjMaterial *bestMat = NULL;
    int found = 0;

    for (int i = 0; i < mesh->triangleCount; ++i)
    {
        const struct NativeObjTriangle *t = &mesh->triangles[i];
        const struct NativeObjMaterial *m =
            &mesh->materials[t->material];

        if (!NativeObj_CustomTrack_MaterialSolid(m) ||
            NativeObj_CustomTrack_MaterialWall(m))
            continue;

        float a[3], b[3], c[3], n[3];
        NativeObj_CustomTrack_WorldVertex(&t->v[0], a);
        NativeObj_CustomTrack_WorldVertex(&t->v[1], b);
        NativeObj_CustomTrack_WorldVertex(&t->v[2], c);

        if (!NativeObj_CustomTrack_Normal(a, b, c, n))
            continue;

        if (n[1] < 0.0f)
        {
            n[0] = -n[0];
            n[1] = -n[1];
            n[2] = -n[2];
        }

        if (n[1] < 0.20f)
            continue;

        float wa, wb, wc;
        if (!NativeObj_CustomTrack_PointInTriXZ(
                (float)x, (float)z, a, b, c, &wa, &wb, &wc))
            continue;

        float y = wa*a[1] + wb*b[1] + wc*c[1];
        if (y < lowY - 2.0f || y > highY + 2.0f)
            continue;

        if (!found || y > bestY)
        {
            found = 1;
            bestY = y;
            bestN[0] = n[0];
            bestN[1] = n[1];
            bestN[2] = n[2];
            bestMat = m;
        }
    }

    if (!found)
        return 0;

    s_customTrackGroundQuad.terrain_type =
        NativeObj_CustomTrack_MaterialSlow(bestMat)
            ? TERRAIN_MUD
            : TERRAIN_ASPHALT;

    float hit[3] = {(float)x, bestY, (float)z};
    NativeObj_CustomTrack_SetHit(
        sps, &s_customTrackGroundQuad, hit, bestN, 0);
    return 1;
}

int NativeObj_CustomTrack_FixedSearch(
    struct Driver *d, struct ScratchpadStruct *sps)
{
    if (d == NULL || sps == NULL)
        return 0;

    int x = CTR_MipsSra(d->posCurr.x, 8);
    int y = CTR_MipsSra(d->posCurr.y, 8);
    int z = CTR_MipsSra(d->posCurr.z, 8);

    return NativeObj_CustomTrack_VerticalProbe(
        x, y - 256, y + 128, z, sps);
}

int NativeObj_CustomTrack_MovedSearch(
    struct Driver *d, struct ScratchpadStruct *sps)
{
    const struct NativeObjMesh *mesh = NativeObj_CustomTrack_Mesh();
    if (!NativeObj_CustomTrack_IsActive() ||
        mesh == NULL || d == NULL || sps == NULL)
        return 0;

    float start[3] = {
        (float)sps->Union.QuadBlockColl.pos.x,
        (float)sps->Union.QuadBlockColl.pos.y,
        (float)sps->Union.QuadBlockColl.pos.z,
    };
    float end[3] = {
        (float)sps->Input1.pos.x,
        (float)sps->Input1.pos.y,
        (float)sps->Input1.pos.z,
    };
    float delta[3] = {
        end[0] - start[0],
        end[1] - start[1],
        end[2] - start[2],
    };

    float bestT = 2.0f;
    float bestHit[3] = {0,0,0};
    float bestN[3] = {0,1,0};
    struct QuadBlock *bestQuad = NULL;
    const struct NativeObjMaterial *bestMat = NULL;
    const float radius = 25.0f;

    for (int i = 0; i < mesh->triangleCount; ++i)
    {
        const struct NativeObjTriangle *t = &mesh->triangles[i];
        const struct NativeObjMaterial *m =
            &mesh->materials[t->material];

        if (!NativeObj_CustomTrack_MaterialSolid(m))
            continue;

        float a[3], b[3], c[3], n[3];
        NativeObj_CustomTrack_WorldVertex(&t->v[0], a);
        NativeObj_CustomTrack_WorldVertex(&t->v[1], b);
        NativeObj_CustomTrack_WorldVertex(&t->v[2], c);

        if (!NativeObj_CustomTrack_Normal(a, b, c, n))
            continue;

        int isWall = NativeObj_CustomTrack_MaterialWall(m) ||
                     fabsf(n[1]) < 0.18f;

        if (!isWall && n[1] < 0.0f)
        {
            n[0] = -n[0];
            n[1] = -n[1];
            n[2] = -n[2];
        }

        float fromA[3], toA[3];
        NativeObj_CustomTrack_Sub3(start, a, fromA);
        NativeObj_CustomTrack_Sub3(end, a, toA);
        float d0 = NativeObj_CustomTrack_Dot3(fromA, n);
        float d1 = NativeObj_CustomTrack_Dot3(toA, n);

        if (isWall && d0 < 0.0f)
        {
            n[0] = -n[0];
            n[1] = -n[1];
            n[2] = -n[2];
            d0 = -d0;
            d1 = -d1;
        }

        float planeRadius = radius;
        if (!isWall && n[1] < 0.20f)
            continue;

        float tHit;
        if (d0 > planeRadius && d1 <= planeRadius)
        {
            float denom = d0 - d1;
            if (fabsf(denom) < 0.00001f)
                continue;
            tHit = (d0 - planeRadius) / denom;
        }
        else if (d0 >= 0.0f && d0 <= planeRadius && d1 < d0)
        {
            tHit = 0.0f;
        }
        else
        {
            continue;
        }

        if (tHit < 0.0f || tHit > 1.0f || tHit >= bestT)
            continue;

        float center[3] = {
            start[0] + delta[0] * tHit,
            start[1] + delta[1] * tHit,
            start[2] + delta[2] * tHit,
        };
        float surface[3] = {
            center[0] - n[0] * planeRadius,
            center[1] - n[1] * planeRadius,
            center[2] - n[2] * planeRadius,
        };

        if (!NativeObj_CustomTrack_PointInTri3D(
                surface, a, b, c, n))
            continue;

        bestT = tHit;
        bestHit[0] = surface[0];
        bestHit[1] = surface[1];
        bestHit[2] = surface[2];
        bestN[0] = n[0];
        bestN[1] = n[1];
        bestN[2] = n[2];
        bestQuad = isWall
            ? &s_customTrackWallQuad
            : &s_customTrackGroundQuad;
        bestMat = m;
    }

    if (bestQuad == NULL)
        return 0;

    if (bestQuad == &s_customTrackGroundQuad)
    {
        s_customTrackGroundQuad.terrain_type =
            NativeObj_CustomTrack_MaterialSlow(bestMat)
                ? TERRAIN_MUD
                : TERRAIN_ASPHALT;
    }

    int fraction = (int)lroundf(bestT * 4096.0f);
    if (fraction < 0) fraction = 0;
    if (fraction > 4095) fraction = 4095;

    NativeObj_CustomTrack_SetHit(
        sps, bestQuad, bestHit, bestN, fraction);
    return 1;
}

'''

s = s.replace(marker, code + marker, 1)
p.write_text(s, encoding="utf-8")
print("custom track runtime/collision inserted")
