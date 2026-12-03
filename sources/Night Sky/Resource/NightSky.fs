/*{
    "DESCRIPTION": "Night Sky - a realistic-looking fantasy night sky: stars, prism stars, Milky Way, nebulae, the moon (NASA texture and relief), aurora (spectrum from NightSkyAnalysis.fs), clouds with heat lightning, shooting stars, spaceships, constellations drawn stroke by stroke, a comet. Follows the surface model: height is the reference, Scale multiplies all sizes; the visible area is y +-1/scale, x +-aspect/scale scene units. Triggered elements get their slot envelopes from Wire (1 at the trigger, falling linearly to 0 at the end of the life).",
    "CREDIT": "Stefan Mazur - https://github.com/S-Mazu/WirePatches. Moon: NASA's Scientific Visualization Studio, CGI Moon Kit.",
    "ISFVSN": "2",
    "CATEGORIES": ["Generator"],
    "INPUTS": [
        {"NAME": "stateImage", "TYPE": "image"},
        {"NAME": "moonColorImage", "TYPE": "image"},
        {"NAME": "moonSlopeImage", "TYPE": "image"},
        {"NAME": "scale", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1000.0},
        {"NAME": "clock", "TYPE": "float", "DEFAULT": 0.0, "MIN": -1000000.0, "MAX": 1000000.0},
        {"NAME": "timeH", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 24.0},
        {"NAME": "timeM", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 60.0},
        {"NAME": "timeS", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 60.0},
        {"NAME": "timeMs", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1000.0},
        {"NAME": "seed", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1000.0},

        {"NAME": "backdropOn", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "backdropColor", "TYPE": "color", "DEFAULT": [0.008, 0.012, 0.035, 1.0]},
        {"NAME": "horizonColor", "TYPE": "color", "DEFAULT": [0.05, 0.06, 0.1, 1.0]},

        {"NAME": "starDensity", "TYPE": "float", "DEFAULT": 1500.0, "MIN": 0.0, "MAX": 20000.0},
        {"NAME": "starSize", "TYPE": "float", "DEFAULT": 0.004, "MIN": 0.0, "MAX": 0.5},
        {"NAME": "starTwinkle", "TYPE": "float", "DEFAULT": 0.3, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "starColor", "TYPE": "color", "DEFAULT": [1.0, 1.0, 1.0, 1.0]},
        {"NAME": "hueVariation", "TYPE": "float", "DEFAULT": 15.0, "MIN": 0.0, "MAX": 180.0},

        {"NAME": "prismDensity", "TYPE": "float", "DEFAULT": 3.0, "MIN": 0.0, "MAX": 100.0},
        {"NAME": "prismSize", "TYPE": "float", "DEFAULT": 0.008, "MIN": 0.0, "MAX": 0.5},
        {"NAME": "prismTwinkle", "TYPE": "float", "DEFAULT": 0.3, "MIN": 0.0, "MAX": 2.0},

        {"NAME": "milkyWayOpacity", "TYPE": "float", "DEFAULT": 0.6, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "milkyWayWidth", "TYPE": "float", "DEFAULT": 0.35, "MIN": 0.0, "MAX": 10.0},
        {"NAME": "milkyWayRotation", "TYPE": "float", "DEFAULT": 35.0, "MIN": -180.0, "MAX": 180.0},
        {"NAME": "milkyWayX", "TYPE": "float", "DEFAULT": -0.6, "MIN": -100.0, "MAX": 100.0},
        {"NAME": "milkyWayY", "TYPE": "float", "DEFAULT": -0.3, "MIN": -100.0, "MAX": 100.0},
        {"NAME": "milkyWayColor", "TYPE": "color", "DEFAULT": [0.95, 0.95, 0.95, 1.0]},
        {"NAME": "dustOpacity", "TYPE": "float", "DEFAULT": 0.7, "MIN": 0.0, "MAX": 1.0},

        {"NAME": "nebulaDensity", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 100.0},
        {"NAME": "nebulaSize", "TYPE": "float", "DEFAULT": 0.25, "MIN": 0.0, "MAX": 10.0},
        {"NAME": "nebulaOpacity", "TYPE": "float", "DEFAULT": 0.25, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "nebulaColor", "TYPE": "color", "DEFAULT": [1.0, 0.35, 0.55, 1.0]},

        {"NAME": "moonX", "TYPE": "float", "DEFAULT": 0.95, "MIN": -100.0, "MAX": 100.0},
        {"NAME": "moonY", "TYPE": "float", "DEFAULT": 0.45, "MIN": -100.0, "MAX": 100.0},
        {"NAME": "moonSize", "TYPE": "float", "DEFAULT": 0.16, "MIN": 0.0, "MAX": 10.0},
        {"NAME": "moonPhase", "TYPE": "float", "DEFAULT": 0.4, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "moonRotation", "TYPE": "float", "DEFAULT": -20.0, "MIN": -180.0, "MAX": 180.0},
        {"NAME": "moonOpacity", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "moonColor", "TYPE": "color", "DEFAULT": [1.0, 0.98, 0.94, 1.0]},

        {"NAME": "auroraOpacity", "TYPE": "float", "DEFAULT": 0.8, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "auroraY", "TYPE": "float", "DEFAULT": 0.15, "MIN": -10.0, "MAX": 10.0},
        {"NAME": "auroraHeight", "TYPE": "float", "DEFAULT": 0.45, "MIN": 0.0, "MAX": 10.0},
        {"NAME": "auroraColor", "TYPE": "color", "DEFAULT": [0.25, 1.0, 0.5, 1.0]},
        {"NAME": "auroraTopColor", "TYPE": "color", "DEFAULT": [0.85, 0.2, 0.45, 1.0]},

        {"NAME": "lightningOpacity", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "lightningColor", "TYPE": "color", "DEFAULT": [0.75, 0.8, 1.0, 1.0]},
        {"NAME": "cloudHeight", "TYPE": "float", "DEFAULT": 0.12, "MIN": 0.0, "MAX": 10.0},
        {"NAME": "cloudOpacity", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},

        {"NAME": "meteor0", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteor1", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteor2", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteor3", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteor4", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteor5", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteor6", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteor7", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteorSeed0", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteorSeed1", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteorSeed2", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteorSeed3", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteorSeed4", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteorSeed5", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteorSeed6", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteorSeed7", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "meteorDirection", "TYPE": "float", "DEFAULT": 210.0, "MIN": 0.0, "MAX": 360.0},
        {"NAME": "meteorSpread", "TYPE": "float", "DEFAULT": 30.0, "MIN": 0.0, "MAX": 360.0},
        {"NAME": "meteorSize", "TYPE": "float", "DEFAULT": 0.35, "MIN": 0.0, "MAX": 10.0},
        {"NAME": "meteorColor", "TYPE": "color", "DEFAULT": [0.85, 0.92, 1.0, 1.0]},

        {"NAME": "ship0", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "ship1", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "shipSeed0", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "shipSeed1", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "shipDirection", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 360.0},
        {"NAME": "shipSize", "TYPE": "float", "DEFAULT": 0.06, "MIN": 0.0, "MAX": 10.0},
        {"NAME": "shipColor", "TYPE": "color", "DEFAULT": [0.45, 0.75, 1.0, 1.0]},

        {"NAME": "constellationCount", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1000000.0},
        {"NAME": "constellationEnv", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "constellationDensity", "TYPE": "float", "DEFAULT": 3.0, "MIN": 0.0, "MAX": 100.0},
        {"NAME": "lineWidth", "TYPE": "float", "DEFAULT": 0.0015, "MIN": 0.0, "MAX": 0.5},
        {"NAME": "lineOpacity", "TYPE": "float", "DEFAULT": 0.6, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "lineColor", "TYPE": "color", "DEFAULT": [0.6, 0.75, 1.0, 1.0]},

        {"NAME": "cometX", "TYPE": "float", "DEFAULT": -1.1, "MIN": -100.0, "MAX": 100.0},
        {"NAME": "cometY", "TYPE": "float", "DEFAULT": 0.55, "MIN": -100.0, "MAX": 100.0},
        {"NAME": "cometSize", "TYPE": "float", "DEFAULT": 0.012, "MIN": 0.0, "MAX": 10.0},
        {"NAME": "cometRotation", "TYPE": "float", "DEFAULT": 160.0, "MIN": -180.0, "MAX": 180.0},
        {"NAME": "tailSize", "TYPE": "float", "DEFAULT": 0.3, "MIN": 0.0, "MAX": 10.0},
        {"NAME": "cometOpacity", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "cometColor", "TYPE": "color", "DEFAULT": [1.0, 0.93, 0.78, 1.0]}
    ]
}*/

// ---------------------------------------------------------------------------------------------------------
// Sources of the physical numbers (the rest are design choices, named as such):
// - star counts grow by about 3x per magnitude, flux falls by 2.512 per magnitude (Pogson);
//   perceived brightness ~ flux^0.4 (Stevens' power law for brightness, exponent 0.33 to 0.5)
// - star colours by spectral class: Mitchell Charity, "What color are the stars?" (vendian.org)
// - aurora: green 557.7 nm at the base (~110 km), red 630 nm above, purple-pink N2 fringe at the lower edge
// - moon: lunar-Lambert photometry with McEwen's phase polynomial (L(0) = 1, pure Lommel-Seeliger at full moon)
// - lightning: a flash of several return strokes 20 to 100 ms apart (NWS, Vaisala NLDN)
// - meteors: the bright part lasts a second or less (AMS); colours from sodium (orange) and magnesium (blue-green)
// - anti-collision strobes: 40 to 100 flashes per minute (14 CFR 25.1401)
// - comet: straight blue ion tail (CO+), curved dust tail in reflected sunlight
// ---------------------------------------------------------------------------------------------------------

const float PI = 3.14159265;
const float TAU = 6.2831853;

float hash12(vec2 p) {                       // hash without sine (Dave Hoskins)
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}
vec2 hash22(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.xx + p3.yz) * p3.zy);
}
float hash11(float p) {
    p = fract(p * 0.1031);
    p *= p + 33.33;
    p *= p + p;
    return fract(p);
}
float noise1(float x) {
    float i = floor(x), f = fract(x);
    float u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    return mix(hash11(i * 13.1 + 7.0), hash11((i + 1.0) * 13.1 + 7.0), u);
}
float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    float a = hash12(i), b = hash12(i + vec2(1.0, 0.0));
    float c = hash12(i + vec2(0.0, 1.0)), d = hash12(i + vec2(1.0, 1.0));
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}
float fbm(vec2 p) {
    float s = 0.0, a = 0.5;
    for (int i = 0; i < 5; i++) { s += a * vnoise(p); p = p * 2.03 + vec2(17.1, 9.2); a *= 0.5; }
    return s / 0.96875;
}
float fbm3(vec2 p) {
    float s = 0.0, a = 0.5;
    for (int i = 0; i < 3; i++) { s += a * vnoise(p); p = p * 2.03 + vec2(17.1, 9.2); a *= 0.5; }
    return s / 0.875;
}
vec2 rot(vec2 v, float a) { float c = cos(a), s = sin(a); return vec2(c * v.x - s * v.y, s * v.x + c * v.y); }
vec3 hueRotate(vec3 c, float deg) {          // rotation around the grey axis
    float a = radians(deg);
    vec3 k = vec3(0.57735);
    float ca = cos(a);
    return c * ca + cross(k, c) * sin(a) + k * dot(k, c) * (1.0 - ca);
}
vec3 hueColor(float h) { return clamp(abs(mod(h * 6.0 + vec3(0.0, 4.0, 2.0), 6.0) - 3.0) - 1.0, 0.0, 1.0); }
float segDist(vec2 p, vec2 a, vec2 b, out float t) {
    vec2 ab = b - a;
    t = clamp(dot(p - a, ab) / max(dot(ab, ab), 1e-12), 0.0, 1.0);
    return length(p - a - ab * t);
}
// a soft round light: flux-conserving, so points smaller than a pixel get dimmer instead of disappearing
float glow(float d, float sigma, float pix) {
    float s = max(sigma, 0.6 * pix);
    return exp(-0.5 * d * d / (s * s)) * (sigma * sigma) / (s * s);
}
float glowLine(float d, float sigma, float pix) {
    float s = max(sigma, 0.6 * pix);
    return exp(-0.5 * d * d / (s * s)) * sigma / s;
}

// Star colours by spectral class (Charity), with the share of classes among visible stars
vec3 starClassColor(float h) {
    if (h < 0.10) return vec3(0.667, 0.749, 1.0);     // B  #aabfff
    if (h < 0.32) return vec3(0.792, 0.843, 1.0);     // A  #cad7ff
    if (h < 0.50) return vec3(0.973, 0.969, 1.0);     // F  #f8f7ff
    if (h < 0.67) return vec3(1.0, 0.957, 0.918);     // G  #fff4ea
    if (h < 0.92) return vec3(1.0, 0.824, 0.631);     // K  #ffd2a1
    return vec3(1.0, 0.8, 0.435);                     // M  #ffcc6f
}

// over operator, premultiplied colour + alpha
void over(inout vec3 col, inout float a, vec3 c, float ca) { col = c * ca + col * (1.0 - ca); a = ca + a * (1.0 - ca); }
void addLight(inout vec3 col, inout float a, vec3 c) { col += c; a = min(1.0, a + max(max(c.r, c.g), c.b)); }

// one constellation figure: star k (k = 0..n-1) of cell id, and its parent in the set
vec2 figStar(vec2 id, float k, float cc, float sd) {
    vec2 ctr = (id + 0.5 + (hash22(id + sd + 3.1) - 0.5) * 0.3) * cc;
    vec2 pos = ctr;
    float ang = hash12(id + sd + 9.7) * TAU;
    for (int i = 1; i < 8; i++) {
        if (float(i) > k) break;
        ang += (hash12(id + vec2(float(i) * 3.7, sd)) - 0.5) * 2.4;
        float len = cc * (0.12 + 0.12 * hash12(id + vec2(sd, float(i) * 5.3)));
        pos += vec2(cos(ang), sin(ang)) * len;
        pos = ctr + (pos - ctr) * min(1.0, 0.4 * cc / max(length(pos - ctr), 1e-6));   // keep inside the cell
    }
    return pos;
}
float figParent(vec2 id, float k, float set, float sd) {
    // stroke k joins star k to an earlier star; most strokes continue the chain, some branch off
    float h = hash12(id + vec2(set * 7.13 + k * 1.91, sd + 4.4));
    return h < 0.7 ? k - 1.0 : floor(hash12(id + vec2(k * 2.3, set + sd)) * k);
}

void main() {
    vec2 res = RENDERSIZE;
    // surface model: height is the reference. The visible area is y +-1/scale, x +-aspect/scale.
    float safeScale = clamp(scale, 0.001, 1000.0);
    float ppu = 0.5 * max(res.y, 1.0) * safeScale;     // pixels per scene unit
    vec2 p = (gl_FragCoord.xy - 0.5 * res) / ppu;      // scene coordinates, origin in the frame centre
    vec2 halfExt = 0.5 * res / ppu;
    float pix = 1.0 / ppu;
    float bottom = -halfExt.y;
    float sd = floor(clamp(seed, 0.0, 1000.0)) * 1.618;
    float clk = clamp(clock, -1000000.0, 1000000.0);
    float rt = timeH * 3600.0 + timeM * 60.0 + timeS + timeMs * 0.001;   // wall clock, for fast physical flicker

    vec3 col = vec3(0.0);
    float alpha = 0.0;

    // ----- backdrop: night sky with a brighter band above the horizon (airglow), anchored to the bottom -----
    if (backdropOn > 0.5) {
        float t = clamp((p.y - bottom) / 0.9, 0.0, 1.0);
        col = mix(horizonColor.rgb, backdropColor.rgb, pow(smoothstep(0.0, 1.0, t), 0.7));
        alpha = 1.0;
    }

    // ----- Milky Way: a band through (X, Y) along Rotation, brighter and thicker around that point -----
    float band = 0.0, dust = 0.0;
    vec3 mwCol = vec3(0.0);
    float mwO = clamp(milkyWayOpacity, 0.0, 2.0);
    float hw = clamp(milkyWayWidth, 0.0, 10.0);
    if (mwO > 0.0 && hw > 0.0) {
        float ra = radians(clamp(milkyWayRotation, -180.0, 180.0));
        vec2 dir = vec2(cos(ra), sin(ra));
        vec2 q = p - vec2(clamp(milkyWayX, -100.0, 100.0), clamp(milkyWayY, -100.0, 100.0));
        float u = dot(q, dir), v = dot(q, vec2(-dir.y, dir.x));
        float bulge = exp(-(u * u) / (9.0 * hw * hw));
        v += 0.3 * hw * (fbm3(vec2(u / (2.5 * hw), sd)) - 0.5);           // the band meanders a little
        float hwl = hw * (1.0 + 0.6 * bulge);
        float prof = exp(-1.6 * (v * v) / (hwl * hwl));
        vec2 bq = vec2(u, v) / hw;
        float clouds = fbm(bq * 1.6 + vec2(sd, 3.0) + 0.6 * vec2(fbm3(bq * 0.8 + 11.0), fbm3(bq * 0.8 + 23.0)));
        float grain = vnoise(bq * 14.0 + sd) * 0.5 + vnoise(bq * 31.0 + 7.0) * 0.5;   // fine star clouds
        band = prof * (0.3 + 1.1 * clouds * clouds) * (0.7 + 0.6 * grain) * (1.0 + 1.3 * bulge);
        // dust: a dark rift along the middle (strongest at the bulge) and patchy lanes
        float rift = exp(-pow((v - 0.15 * hw * (fbm3(vec2(u / hw, 7.0 + sd)) - 0.5)) / (0.22 * hwl), 2.0));
        float lanes = smoothstep(0.45, 0.75, fbm(bq * 2.4 + vec2(41.0, sd)));
        dust = clamp(dustOpacity, 0.0, 1.0) * clamp((rift * (0.4 + 0.6 * bulge) + 0.6 * lanes * prof) * (0.6 + 0.4 * fbm3(bq * 5.0)), 0.0, 1.0);
        vec3 tint = mix(milkyWayColor.rgb * vec3(0.85, 0.9, 1.0), milkyWayColor.rgb * vec3(1.0, 0.92, 0.78), bulge);
        mwCol = tint * band * (1.0 - 0.9 * dust) * 0.3 * mwO;
    }
    // the band is a glow: added to the sky
    addLight(col, alpha, mwCol);

    // ----- nebulae: glowing clouds, Density per reference area -----
    float nbD = clamp(nebulaDensity, 0.0, 100.0), nbO = clamp(nebulaOpacity, 0.0, 2.0);
    float nbR = clamp(nebulaSize, 0.0, 10.0);
    if (nbD > 0.0 && nbO > 0.0 && nbR > 0.0) {
        float cs = sqrt(4.0 / nbD);
        vec2 cell = floor(p / cs);
        int rng = nbR > 0.6 * cs ? 2 : 1;
        vec3 nb = vec3(0.0);
        for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) {
            if (abs(i) > rng || abs(j) > rng) continue;
            vec2 id = cell + vec2(float(i), float(j));
            vec2 c = (id + hash22(id + sd + 1.3)) * cs;
            float r = nbR * (0.6 + 0.8 * hash12(id + sd + 2.9));
            vec2 d = p - c;
            float dd = length(d);
            if (dd > 1.6 * r) continue;
            vec2 nq = rot(d, hash12(id + 5.0) * TAU) / r;
            float w = fbm(nq * 1.4 + id * 3.1 + 0.5 * vec2(fbm3(nq * 2.0 + 7.0), fbm3(nq * 2.0 + 13.0)));
            float shape = exp(-2.2 * dot(nq, nq)) * pow(clamp(w * 1.25 - 0.2, 0.0, 1.0), 2.0);
            float hv = (hash12(id + sd + 8.8) - 0.5) * 2.0 * clamp(hueVariation, 0.0, 180.0);
            vec3 c1 = hueRotate(nebulaColor.rgb, hv);
            vec3 c2 = hueRotate(nebulaColor.rgb, hv + 150.0);              // reflection-blue fringe
            nb += mix(c2, c1, smoothstep(0.1, 0.5, shape)) * shape;
        }
        addLight(col, alpha, max(nb, 0.0) * 0.35 * nbO * (1.0 - 0.7 * dust));
    }

    // ----- stars: five magnitude classes, about 3x more stars per class, 2.512x less flux -----
    float stD = clamp(starDensity, 0.0, 20000.0);
    float stS = clamp(starSize, 0.0, 0.5);
    float tw = clamp(starTwinkle, 0.0, 1.0);
    if (stS > 0.0) {
        vec3 st = vec3(0.0);
        for (int k = 0; k < 6; k++) {
            float fk = float(k);
            // class k holds 3^k / 121 of the stars; class 5 is the faint dust of stars inside the Milky Way
            float dens = k < 5 ? stD * pow(3.0, fk) / 121.0 : stD * 1.5;
            if (dens <= 0.0) continue;
            float cs = sqrt(4.0 / dens);
            float flux = pow(2.512, -min(fk, 4.6));
            float bright = 1.4 * pow(flux, 0.4);
            float sigma = stS * (0.25 + 0.75 * pow(flux, 0.35)) * 0.5;       // Star Size = diameter of the brightest stars
            vec2 cell = floor(p / cs);
            for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
                vec2 id = cell + vec2(float(i), float(j)) + fk * 1000.0;
                vec2 h = hash22(id + sd);
                vec2 c = (cell + vec2(float(i), float(j)) + 0.1 + 0.8 * h) * cs;
                float d = length(p - c);
                if (d > 12.0 * max(sigma, pix)) continue;
                float hk = hash12(id + 17.0 + sd);
                float exist = 1.0;
                if (k == 5) {                                                // Milky Way stars only where the band is
                    exist = step(hk, clamp(band * 0.8, 0.0, 1.0)) * clamp(mwO, 0.0, 1.0);
                    if (exist <= 0.0) continue;
                }
                // twinkle as in Galaxy: three groups on their own smooth curve plus a third of individual variation
                float grp = floor(hash12(id + 31.0) * 3.0);
                float nG = noise1(clk * 1.0 + grp * 37.3 + sd * 0.37);
                float nS = noise1(clk * 1.2 + hash12(id + 47.0) * 100.0);
                float nT = clamp((mix(nG, nS, 0.3) - 0.5) * 1.4 + 0.5, 0.0, 1.0);
                float twinkle = 1.0 + tw * (2.0 * nT - 1.0);
                float var = 0.55 + 0.9 * hash12(id + 61.0);
                vec3 sc = starClassColor(hash12(id + 73.0 + sd));
                sc = mix(vec3(1.0), sc, k < 3 ? 0.8 : 0.45);                 // faint stars look paler to the eye
                sc = hueRotate(sc, (hash12(id + 89.0) - 0.5) * 2.0 * clamp(hueVariation, 0.0, 180.0) * 0.3);
                float g = glow(d, sigma * (0.7 + 0.5 * var), pix);
                if (k < 2) g += 0.05 * exp(-d / (6.0 * max(sigma, pix))) * (sigma * sigma) / max(sigma * sigma, pix * pix);   // soft halo of the brightest, flux-conserving
                st += sc * g * bright * var * twinkle;
            }
        }
        st *= starColor.rgb * (1.0 - 0.8 * dust);
        addLight(col, alpha, max(st, 0.0));
    }

    // ----- prism stars: a few bright stars that flash in colours, as Sirius does low over the horizon -----
    float prD = clamp(prismDensity, 0.0, 100.0), prS = clamp(prismSize, 0.0, 0.5);
    if (prD > 0.0 && prS > 0.0) {
        float ptw = clamp(prismTwinkle, 0.0, 2.0);
        float cs = sqrt(4.0 / prD);
        vec2 cell = floor(p / cs);
        vec3 pc = vec3(0.0);
        for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
            vec2 id = cell + vec2(float(i), float(j));
            vec2 c = (id + 0.15 + 0.7 * hash22(id + sd + 101.0)) * cs;
            vec2 d = p - c;
            float r = length(d);
            float sig = prS * 0.25;
            if (r > 40.0 * max(sig, pix)) continue;
            float ph = hash12(id + 131.0) * 100.0;
            // scintillation: colour and brightness jump about 12 times a second, smoothly interpolated (design)
            float h = noise1(rt * 12.0 + ph) * 2.0 + noise1(rt * 5.0 + ph * 1.7);
            float fl = noise1(rt * 15.0 + ph * 2.3);
            float sat = clamp(ptw, 0.0, 1.0) * 0.9;
            vec3 base = vec3(0.86, 0.92, 1.0);
            vec3 c1 = mix(base, hueColor(fract(h)), sat);
            float br = max(0.0, 1.0 + 0.7 * ptw * (2.0 * fl - 1.0));
            float af = (sig * sig) / max(sig * sig, pix * pix);                  // halo and spikes conserve flux too
            float g = glow(r, sig, pix) * 2.2 + 0.12 * exp(-r / (5.0 * max(sig, pix))) * af;
            // four faint diffraction spikes
            float sp = exp(-abs(d.x) / max(0.15 * sig, 0.5 * pix)) + exp(-abs(d.y) / max(0.15 * sig, 0.5 * pix));
            g += 0.35 * sp * exp(-r / (8.0 * max(sig, pix))) * (0.15 * sig / max(0.15 * sig, 0.5 * pix)) * af;
            pc += c1 * g * br;
        }
        addLight(col, alpha, pc * starColor.rgb * (1.0 - 0.6 * dust));
    }

    // ----- constellations: figures of 4 to 7 fixed stars; each trigger draws the next stroke in every figure.
    // Cycle of 7 triggers: strokes 1 to 6, then the whole figure lights up; the 8th starts a new reading of
    // the same stars, while the old lines fade out.
    float coD = clamp(constellationDensity, 0.0, 100.0);
    if (coD > 0.0) {
        float cc = sqrt(4.0 / coD);
        float n = floor(clamp(constellationCount, 0.0, 1000000.0) + 0.5);
        float pr = clamp(1.0 - constellationEnv, 0.0, 1.0);                  // progress of the newest stroke
        float cyc = n > 0.0 ? mod(n - 1.0, 7.0) : -1.0;
        float set = n > 0.0 ? floor((n - 1.0) / 7.0) : 0.0;
        float lw = clamp(lineWidth, 0.0, 0.5) * 0.5;
        float lo = clamp(lineOpacity, 0.0, 2.0);
        vec2 cell = floor(p / cc);
        vec3 cl = vec3(0.0);
        float flash = cyc > 5.5 ? (1.0 - pr) : 0.0;                          // 7th trigger: the figure lights up
        for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
            vec2 id = cell + vec2(float(i), float(j));
            vec2 ctr = (id + 0.5) * cc;
            if (length(p - ctr) > 0.9 * cc) continue;
            float ns = 4.0 + floor(hash12(id + sd + 211.0) * 4.0);           // 4 to 7 stars
            float sg = max(stS, 0.002) * 0.5;
            for (int k = 0; k < 7; k++) {
                float fk = float(k);
                if (fk >= ns) break;
                vec2 s = figStar(id, fk, cc, sd);
                float d = length(p - s);
                float g = glow(d, sg, pix) * 1.5 + 0.06 * exp(-d / (6.0 * max(sg, pix))) * (sg * sg) / max(sg * sg, pix * pix);
                g *= 1.0 + 3.0 * flash;
                cl += vec3(0.95, 0.97, 1.0) * g;
                if (k == 0 || lw <= 0.0 || n <= 0.0) continue;
                float gap = 3.0 * max(sg, pix);
                // current set: strokes 1..cyc+1 (the newest one grows)
                if (fk <= cyc + 1.0) {
                    float par = figParent(id, fk, set, sd);
                    vec2 a = figStar(id, par, cc, sd);
                    float grow = fk > cyc + 0.5 ? pr : 1.0;
                    vec2 ab = s - a;
                    float L = length(ab);
                    if (L > 2.0 * gap) {
                        vec2 u = ab / L;
                        vec2 a2 = a + u * gap, b2 = a + u * mix(gap, L - gap, grow);
                        float t;
                        float dl = segDist(p, a2, b2, t);
                        cl += lineColor.rgb * glowLine(dl, lw, pix) * lo * (1.0 + 1.5 * flash);
                    }
                }
                // previous set fades out while the first stroke of the new set is drawn
                if (cyc < 0.5 && set > 0.0 && pr < 1.0) {
                    float par = figParent(id, fk, set - 1.0, sd);
                    vec2 a = figStar(id, par, cc, sd);
                    vec2 ab = s - a;
                    float L = length(ab);
                    if (L > 2.0 * gap) {
                        vec2 u = ab / L;
                        float t;
                        float dl = segDist(p, a + u * gap, s - u * gap, t);
                        cl += lineColor.rgb * glowLine(dl, lw, pix) * lo * (1.0 - pr);
                    }
                }
            }
        }
        addLight(col, alpha, cl * starColor.rgb * (1.0 - 0.6 * dust));
    }

    // ----- comet: coma, straight blue ion tail, curved dust tail; Tail Size makes the tail longer and brighter -----
    float coO = clamp(cometOpacity, 0.0, 2.0), coS = clamp(cometSize, 0.0, 10.0);
    if (coO > 0.0 && coS > 0.0) {
        float ca = radians(clamp(cometRotation, -180.0, 180.0));
        vec2 dir = vec2(cos(ca), sin(ca));
        vec2 q = p - vec2(clamp(cometX, -100.0, 100.0), clamp(cometY, -100.0, 100.0));
        float a = dot(q, dir), b = dot(q, vec2(-dir.y, dir.x));
        float TL = max(2.0 * clamp(tailSize, 0.0, 10.0), 1e-4);
        float tb = sqrt(clamp(TL / 0.6, 0.0, 4.0));                          // longer tail, brighter tail
        float r = length(q);
        vec3 cm = vec3(0.0);
        cm += cometColor.rgb * (glow(r, 0.25 * coS, pix) * 2.0 + 0.6 * exp(-r / max(coS, pix)) + 0.15 * exp(-r / (4.0 * coS)));
        float ap = max(a, 0.0);
        float fadeIn = smoothstep(-coS, coS, a);
        float wi = 0.5 * coS + 0.03 * ap;
        float ion = exp(-pow(b / wi, 2.0)) * exp(-ap / (0.7 * TL)) * fadeIn;
        ion *= 0.6 + 0.4 * vnoise(vec2(b / (0.3 * wi), ap / TL * 3.0 + sd));  // fine streamers
        float bc = b + 0.35 * ap * ap / TL;                                   // the dust tail bends away
        float wd = 0.8 * coS + 0.22 * ap;
        float dst = exp(-pow(bc / wd, 2.0)) * exp(-ap / (0.8 * TL)) * fadeIn;
        cm += vec3(0.45, 0.65, 1.0) * ion * 0.5 * tb + cometColor.rgb * dst * 0.45 * tb;
        addLight(col, alpha, max(cm, 0.0) * coO);
    }

    // ----- moon: NASA texture on a sphere, lunar-Lambert light, relief from the slope map, earthshine -----
    float mO = clamp(moonOpacity, 0.0, 1.0), mR = clamp(moonSize, 0.0, 10.0);
    if (mO > 0.0 && mR > 0.0) {
        vec2 mc = vec2(clamp(moonX, -100.0, 100.0), clamp(moonY, -100.0, 100.0));
        vec2 q = rot(p - mc, -radians(clamp(moonRotation, -180.0, 180.0))) / mR;
        float r = length(q);
        float ph = clamp(moonPhase, 0.0, 1.0);
        float lit = 0.5 - 0.5 * cos(TAU * ph);                               // illuminated fraction
        float pixR = pix / mR;
        // glow of the atmosphere around the bright moon
        float gl = lit * 0.22 * exp(-max(r - 1.0, 0.0) / 1.2) + lit * 0.08 * exp(-max(r - 1.0, 0.0) / 5.0);
        if (r > 1.0) addLight(col, alpha, moonColor.rgb * vec3(0.85, 0.9, 1.0) * gl * mO * smoothstep(1.0 - pixR, 1.0 + pixR, r));
        if (r < 1.0 + pixR) {
            vec3 L = vec3(sin(TAU * ph), 0.0, -cos(TAU * ph));
            float alphaDeg = degrees(acos(clamp(L.z, -1.0, 1.0)));            // phase angle
            float Lw = clamp(1.0 - 0.019 * alphaDeg + 0.000242 * alphaDeg * alphaDeg - 0.00000146 * alphaDeg * alphaDeg * alphaDeg, 0.0, 1.0);
            float earthshine = 0.025 * (1.0 - lit);                            // design: visible on the crescent
            // the texture has no mipmaps: supersample the pixel when the map is shrunk (texels per pixel / 2 per axis,
            // because a bilinear tap already covers two texels); more taps near the limb, where the map is compressed
            float zc = sqrt(max(1.0 - r * r, 0.0));
            float tpp = IMG_SIZE(moonColorImage).x / (TAU * max(1.0 / pixR, 1.0)) / max(zc, 0.25);
            int ns = int(clamp(ceil(tpp * 0.5), 1.0, 6.0));
            vec3 lin = vec3(0.0);
            float wsum = 0.0;
            for (int sy = 0; sy < 6; sy++) {
                if (sy >= ns) break;
                for (int sx = 0; sx < 6; sx++) {
                    if (sx >= ns) break;
                    vec2 o = (vec2(float(sx), float(sy)) + 0.5) / float(ns) - 0.5;
                    vec2 qs = q + o * pixR;
                    float rs = length(qs);
                    if (rs > 1.0) continue;
                    float z = sqrt(max(1.0 - rs * rs, 0.0));
                    vec3 N = vec3(qs, z);
                    float lon = atan(N.x, max(N.z, 1e-6));
                    float lat = asin(clamp(N.y, -1.0, 1.0));
                    vec2 uv = vec2(0.5 + lon / TAU, 0.5 + lat / PI);
                    vec3 alb = IMG_NORM_PIXEL(moonColorImage, uv).rgb;
                    vec2 sl = IMG_NORM_PIXEL(moonSlopeImage, uv).rg - 0.5;    // slopes east and north (1 = 45 degrees / 2)
                    alb = pow(max(alb, 0.0), vec3(2.2));
                    vec3 E = vec3(cos(lon), 0.0, -sin(lon));
                    vec3 Nn = vec3(-sin(lat) * sin(lon), cos(lat), -sin(lat) * cos(lon));
                    float relief = 1.5 * smoothstep(0.0, 0.35, z);            // design: a little stronger than real; none at the limb
                    vec3 Ns = N - (E * sl.x + Nn * sl.y) * relief;
                    Ns /= max(length(Ns), 1e-6);
                    float mu0 = max(dot(Ns, L), 0.0);
                    float mu = max(Ns.z, 0.05);
                    float I = 2.0 * Lw * mu0 / (mu0 + mu + 1e-4) + (1.0 - Lw) * mu0;
                    I *= smoothstep(-0.02, 0.03, dot(N, L));                  // soft terminator: the sun is a disc, not a point
                    lin += alb * (I * 1.15 + earthshine);
                    wsum += 1.0;
                }
            }
            lin = lin / max(wsum, 1.0) * moonColor.rgb;
            vec3 mcol = pow(max(lin, 0.0), vec3(1.0 / 2.2));
            float edge = (1.0 - smoothstep(1.0 - pixR, 1.0 + pixR, r)) * mO;
            over(col, alpha, mcol, edge);
        }
    }

    // ----- aurora: curtains above the horizon; the spectrum spreads over the width (low left, high right) -----
    float auO = clamp(auroraOpacity, 0.0, 2.0), auH = clamp(auroraHeight, 0.0, 10.0);
    if (auO > 0.0 && auH > 0.0) {
        // band level at this column: 16 bands across the visible width, interpolated by hand (float textures are unfiltered)
        float xn = clamp((p.x + halfExt.x) / max(2.0 * halfExt.x, 1e-6), 0.0, 1.0);
        // a Gaussian over the neighbouring bands (sigma 1.5 bands, design): a loud band lifts a stretch of curtain, not a spike
        float bf = xn * 15.0;
        float lsum = 0.0, wsum = 0.0;
        for (int b = 0; b < 16; b++) {
            float db = float(b) - bf;
            float w = exp(-0.5 * db * db / 2.25);
            lsum += w * IMG_NORM_PIXEL(stateImage, (vec2(float(b) + 1.0, 0.0) + 0.5) / IMG_SIZE(stateImage)).r;
            wsum += w;
        }
        float surge = IMG_NORM_PIXEL(stateImage, vec2(0.5) / IMG_SIZE(stateImage)).b;
        float lvl = lsum / max(wsum, 1e-6);
        if (!(lvl >= 0.0)) lvl = 0.0;
        if (!(surge >= 0.0 && surge < 1000.0)) surge = 0.0;
        lvl = clamp(lvl, 0.0, 1.5);
        float drift = clk * 0.02 + surge;
        vec3 au = vec3(0.0);
        for (int k = 0; k < 3; k++) {
            float fk = float(k);
            float depth = 0.55 + 0.225 * fk;                                 // far curtains lower and smaller
            float x = p.x / depth + fk * 13.7 + sd;
            // the ribbon: its lower edge meanders; where it folds towards the viewer it looks brighter
            float w1 = fbm3(vec2(x * 0.3 + drift * 0.5, fk + 3.0));
            float w2 = fbm3(vec2(x * 0.3 + 0.05 + drift * 0.5, fk + 3.0));
            float baseY = bottom + 2.0 * clamp(auroraY, -10.0, 10.0) * depth + 1.1 * auH * depth * (w1 - 0.5);
            float slope = abs(w2 - w1) / 0.05;                               // steep parts of the ribbon are seen edge-on
            float fold = 0.35 + 0.65 * (1.0 - smoothstep(0.1, 0.9, slope));
            float H = 2.0 * auH * depth * (0.45 + 0.9 * lvl) * (0.7 + 0.6 * fbm3(vec2(x * 0.8, fk * 3.0 + sd)));
            float d = (p.y - baseY) / max(H, 1e-4);
            if (d < -0.3 || d > 1.4) continue;
            float edge = smoothstep(-0.05, 0.03, d);
            float prof = edge * (0.2 * exp(-30.0 * max(d, 0.0)) + exp(-2.2 * max(d, 0.0))) * (1.0 - smoothstep(0.5, 1.3, d))
                       + 0.25 * exp(-max(-d, 0.0) * 12.0) * (1.0 - edge);
            // rays: vertical streaks, finer near the bottom, drifting slowly along the curtain
            float ry = p.y * 0.3;
            float rays = vnoise(vec2(x * 14.0 + drift * 1.5, ry + fk * 5.0)) * 0.6 + vnoise(vec2(x * 41.0 - drift * 2.5, ry * 1.5 + fk * 7.0)) * 0.4;
            float rr = 0.55 + 0.8 * pow(clamp(rays, 0.0, 1.0), 2.5);
            float along = smoothstep(0.3, 0.7, fbm3(vec2(x * 0.45 - drift * 0.3, fk * 9.0 + sd)));
            vec3 c = mix(auroraColor.rgb, auroraTopColor.rgb, smoothstep(0.25, 1.0, d));
            c = mix(c, vec3(0.85, 0.3, 0.75), (1.0 - smoothstep(0.0, 0.06, d)) * clamp(lvl, 0.0, 1.0) * 0.6);   // N2 fringe
            au += c * prof * rr * along * fold * (0.5 + 0.25 * fk);
            // diffuse veil above the curtain, no rays
            au += mix(auroraColor.rgb, auroraTopColor.rgb, 0.6) * 0.12 * edge * exp(-1.2 * max(d, 0.0)) * (1.0 - smoothstep(0.4, 1.4, d)) * along;
        }
        addLight(col, alpha, max(au, 0.0) * auO * (0.4 + 1.1 * lvl));
    }

    // ----- spaceships: a dark hull with navigation lights, a strobe and an engine glow, crossing the frame -----
    float shS = clamp(shipSize, 0.0, 10.0);
    if (shS > 0.0) {
        for (int s = 0; s < 2; s++) {
            float e = s == 0 ? ship0 : ship1;
            float sdS = s == 0 ? shipSeed0 : shipSeed1;
            if (!(e > 0.0 && e < 1.0)) continue;
            float t = 1.0 - e;
            float th = radians(clamp(shipDirection, 0.0, 360.0) + (hash11(sdS * 977.0 + 1.0) - 0.5) * 16.0);
            vec2 dir = vec2(cos(th), sin(th));
            vec2 p0 = vec2((hash11(sdS * 977.0 + 2.0) - 0.5) * 1.2 * halfExt.x, (hash11(sdS * 977.0 + 3.0) * 0.8 - 0.05) * halfExt.y);
            float L = 2.0 * shS;
            vec2 ext = halfExt + 1.5 * L;
            // entry and exit on the frame, so the ship always crosses the whole visible area (path grows with the frame)
            vec2 ds = vec2(abs(dir.x) < 1e-5 ? 1e-5 : dir.x, abs(dir.y) < 1e-5 ? 1e-5 : dir.y);
            vec2 inv = 1.0 / ds;
            vec2 t1 = (-ext - p0) * inv, t2 = (ext - p0) * inv;
            float sIn = max(min(t1.x, t2.x), min(t1.y, t2.y));
            float sOut = min(max(t1.x, t2.x), max(t1.y, t2.y));
            vec2 pos = p0 + dir * mix(sIn, sOut, t);
            vec2 l = rot(p - pos, -th) / L;                                    // ship space: nose at +0.5
            if (length(l) > 3.0) continue;
            // hull: a slim body, swept wings, a fin
            float body = length(vec2(l.x / 0.5, l.y / 0.075)) - 1.0;
            // swept wing: root from x 0.1 (leading) to -0.25 (trailing), tip at |y| 0.32 from x -0.2 to -0.28
            vec2 w = vec2(l.x, abs(l.y));
            float wing = max(max(w.y - 0.32, -(w.x + 0.25 + 0.094 * w.y)), (w.x - 0.1 + 0.9375 * w.y) / 1.371);
            float hull = min(body * 0.075, wing);
            float hm = (1.0 - smoothstep(-pix / L, pix / L, hull));
            vec3 hc = vec3(0.04, 0.045, 0.065) + vec3(0.08, 0.09, 0.12) * smoothstep(0.0, 0.07, l.y + 0.02) * step(body, 0.0);
            hc += vec3(0.12, 0.13, 0.17) * exp(-abs(hull) / (2.5 * max(pix / L, 0.004)));   // moonlit edge, so the hull reads on a dark sky
            over(col, alpha, hc, hm);
            // lights: port red (left of the heading), starboard green, white strobe once per second, engine glow
            float lp = pix / L;
            vec3 lights = vec3(0.0);
            vec2 port = vec2(-0.235, 0.315), stbd = vec2(-0.235, -0.315);
            lights += vec3(1.0, 0.15, 0.1) * glow(length(l - port), 0.012, lp) * 1.6;
            lights += vec3(0.1, 1.0, 0.3) * glow(length(l - stbd), 0.012, lp) * 1.6;
            float strobe = step(fract(rt * 1.0 + sdS * 7.0), 0.06);
            lights += vec3(1.0) * strobe * (glow(length(l - vec2(-0.48, 0.0)), 0.02, lp) * 3.0 + 0.25 * exp(-length(l - vec2(-0.48, 0.0)) / 0.15));
            for (int wnd = 0; wnd < 5; wnd++) {                               // a row of cabin windows
                vec2 wp = vec2(0.25 - float(wnd) * 0.09, 0.015);
                lights += vec3(1.0, 0.85, 0.55) * glow(length(l - wp), 0.008, lp) * 0.7;
            }
            float ex = max(-0.5 - l.x, 0.0);
            float plume = exp(-ex / 0.18) * exp(-pow(l.y / (0.03 + 0.25 * ex), 2.0)) * step(l.x, -0.45);
            lights += shipColor.rgb * (plume * 1.2 + glow(length(l - vec2(-0.5, 0.0)), 0.035, lp) * 2.0);
            float fadeEdge = smoothstep(0.0, 0.03, t) * (1.0 - smoothstep(0.97, 1.0, t));
            addLight(col, alpha, lights * fadeEdge);
        }
    }

    // ----- shooting stars: a head that flares and fades, a trail behind it -----
    float mS = clamp(meteorSize, 0.0, 10.0);
    if (mS > 0.0) {
        vec3 mt = vec3(0.0);
        for (int s = 0; s < 8; s++) {
            float e = s == 0 ? meteor0 : s == 1 ? meteor1 : s == 2 ? meteor2 : s == 3 ? meteor3 :
                      s == 4 ? meteor4 : s == 5 ? meteor5 : s == 6 ? meteor6 : meteor7;
            float ms = s == 0 ? meteorSeed0 : s == 1 ? meteorSeed1 : s == 2 ? meteorSeed2 : s == 3 ? meteorSeed3 :
                       s == 4 ? meteorSeed4 : s == 5 ? meteorSeed5 : s == 6 ? meteorSeed6 : meteorSeed7;
            if (!(e > 0.0 && e < 1.0)) continue;
            float t = 1.0 - e;
            float h1 = hash11(ms * 997.0 + 1.0), h2 = hash11(ms * 997.0 + 2.0), h3 = hash11(ms * 997.0 + 3.0);
            float h4 = hash11(ms * 997.0 + 4.0), h5 = hash11(ms * 997.0 + 5.0);
            float th = radians(clamp(meteorDirection, 0.0, 360.0) + (h3 - 0.5) * clamp(meteorSpread, 0.0, 360.0));
            vec2 dir = vec2(cos(th), sin(th));
            float L = 2.0 * mS * (0.6 + 0.8 * h4);
            // start anywhere across the width, in the upper part of the frame (a path that grows with the frame)
            vec2 S = vec2((h1 * 2.0 - 1.0) * halfExt.x, (0.1 + 0.85 * h2) * halfExt.y) - dir * 0.3 * L;
            vec2 H = S + dir * L * t;
            vec2 T = S + dir * L * max(t - 0.4, 0.0);
            float u;
            float dl = segDist(p, T, H, u);
            float w = max(0.004 * L, 0.0005);
            float env = smoothstep(0.0, 0.12, t) * (1.0 - smoothstep(0.55, 1.0, t));
            float br = (0.6 + 0.8 * h5) * env;
            vec3 c = meteorColor.rgb;
            if (h5 < 0.2) c = mix(c, vec3(0.55, 1.0, 0.7), 0.5);              // magnesium
            else if (h5 > 0.85) c = mix(c, vec3(1.0, 0.72, 0.4), 0.5);       // sodium
            mt += c * (glowLine(dl, w, pix) * pow(u, 1.6) * 1.3 + glow(length(p - H), 2.5 * w, pix) * 2.0) * br;
        }
        addLight(col, alpha, mt);
    }

    // ----- clouds on the horizon, lit from inside by heat lightning -----
    float clH = clamp(cloudHeight, 0.0, 10.0);
    float liO = clamp(lightningOpacity, 0.0, 2.0);
    if (clH > 0.0) {
        float ch = 2.0 * clH;
        float xs = p.x / ch;
        // a bank of heaps on two scales (towers and the cauliflower on them), over a slowly varying base
        float yb = (p.y - bottom) / ch;
        float top = 0.25 + 0.35 * fbm3(vec2(xs * 0.25 + sd, 2.0));
        for (int sc = 0; sc < 2; sc++) {
            float w = sc == 0 ? 1.1 : 0.32;
            float cxc = floor(xs / w);
            for (int i = -2; i <= 2; i++) {
                float id = cxc + float(i) + float(sc) * 500.0;
                float cx = (floor(xs / w) + float(i) + hash11(id * 3.7 + sd)) * w;
                float r = w * (0.45 + 0.5 * hash11(id * 5.3 + sd + 1.0));
                float tower = sc == 0 ? 0.6 * pow(hash11(id * 7.1 + sd + 2.0), 2.0) * (0.4 + fbm3(vec2(id * 0.2, 4.0))) : 0.0;
                float hb = sc == 0 ? 0.1 + tower : 0.0;
                float dx = xs - cx;
                if (sc == 0) {
                    if (abs(dx) < r) top = max(top, hb + sqrt(r * r - dx * dx) * 0.5);
                } else {
                    top += (abs(dx) < r ? sqrt(r * r - dx * dx) : 0.0) * 0.6 * hash11(id * 2.9 + sd);
                }
            }
        }
        float detail = fbm(vec2(xs * 5.0, yb * 5.0) + sd);
        float soft = 0.03 + pix / ch;
        float den = (1.0 - smoothstep(top - soft, top + soft, yb + 0.1 * (detail - 0.5)));
        // lightning: three sources that move every few seconds; a flash is a burst of strokes ~60 ms apart
        vec3 lit = vec3(0.0);
        float sky = 0.0;
        if (liO > 0.0) {
            for (int k = 0; k < 3; k++) {
                float fk = float(k);
                float ep = floor(rt / (1.7 + 0.6 * fk) + fk * 0.37);
                vec2 src = vec2((hash11(ep * 13.7 + fk * 3.1 + sd) * 2.0 - 1.0) * halfExt.x,
                                bottom + ch * (0.2 + 0.4 * hash11(ep * 7.9 + fk)));
                float stroke = hash11(floor(rt / 0.06) * 3.3 + fk * 11.0);
                float fl = 0.45 + 0.55 * step(0.45, stroke) * (0.5 + 0.5 * stroke);
                float pick = step(0.3, hash11(ep * 5.1 + fk * 2.2));          // not every source flashes each time
                float dd = length((p - src) / vec2(1.6, 1.0));
                lit += lightningColor.rgb * exp(-dd / (0.6 * ch)) * fl * pick;
                sky += exp(-dd / (2.0 * ch)) * fl * pick;
            }
            lit *= liO;
            sky *= liO;
        }
        // lit from inside: brightest in the thin parts near the edge, cauliflower texture from the detail noise
        float thin = smoothstep(0.0, 0.35, top - yb);
        float inner = (0.35 + 0.9 * pow(detail, 2.0)) * (1.0 - 0.55 * thin);
        vec3 cc = vec3(0.012, 0.014, 0.024) + lit * inner * 0.9;
        addLight(col, alpha, lightningColor.rgb * sky * 0.12 * (1.0 - den));    // light scattered above the clouds
        over(col, alpha, cc, den * clamp(cloudOpacity, 0.0, 1.0));
    }

    col = max(col, 0.0);
    if (!(col.r >= 0.0 && col.g >= 0.0 && col.b >= 0.0)) col = vec3(0.0);
    if (!(alpha >= 0.0)) alpha = 0.0;
    if (backdropOn > 0.5) gl_FragColor = vec4(col, 1.0);
    else gl_FragColor = vec4(col, clamp(alpha, 0.0, 1.0));
}
