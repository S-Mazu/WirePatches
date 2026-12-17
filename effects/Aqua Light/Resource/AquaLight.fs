/*{
  "DESCRIPTION": "Aqua Light - the light of an H2O water-effect projector on the clip below: one round spot of rippling water light. The lamp shines through two rippled glass wheels; light refracted by the glass gathers into bright folds (a caustic). Passes: 0 time, wheel positions and pattern angle, 1 the caustic, 2-11 smaller copies for the blur, 12 spot, colour and output.",
  "CREDIT": "Stefan Mazur - https://github.com/S-Mazu/WirePatches",
  "ISFVSN": "2",
  "CATEGORIES": [
    "Effect"
  ],
  "INPUTS": [
    { "NAME": "inputImage", "TYPE": "image" },
    { "NAME": "clockH", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 24.0 },
    { "NAME": "clockM", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 60.0 },
    { "NAME": "clockS", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 60.0 },
    { "NAME": "clockMs", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1000.0 },
    { "NAME": "scale", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 10.0 },
    { "NAME": "spotX", "TYPE": "float", "DEFAULT": 0.0, "MIN": -5.0, "MAX": 5.0 },
    { "NAME": "spotY", "TYPE": "float", "DEFAULT": 0.0, "MIN": -5.0, "MAX": 5.0 },
    { "NAME": "spotSize", "TYPE": "float", "DEFAULT": 0.8, "MIN": 0.0, "MAX": 10.0 },
    { "NAME": "coreSize", "TYPE": "float", "DEFAULT": 0.3, "MIN": 0.0, "MAX": 10.0 },
    { "NAME": "edgeBrightness", "TYPE": "float", "DEFAULT": 0.35, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "edgeSoftness", "TYPE": "float", "DEFAULT": 0.15, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "spotColor", "TYPE": "color", "DEFAULT": [0.1, 0.85, 1.0, 1.0] },
    { "NAME": "glassStyle", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "rippleSize", "TYPE": "float", "DEFAULT": 0.35, "MIN": 0.01, "MAX": 2.0 },
    { "NAME": "sharpness", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "flowSpeed", "TYPE": "float", "DEFAULT": 0.5, "MIN": 0.0, "MAX": 10.0 },
    { "NAME": "flowDirection", "TYPE": "float", "DEFAULT": 270.0, "MIN": 0.0, "MAX": 360.0 },
    { "NAME": "rotationSpeed", "TYPE": "float", "DEFAULT": 0.0, "MIN": -10.0, "MAX": 10.0 },
    { "NAME": "rippleSpeed", "TYPE": "float", "DEFAULT": 0.1, "MIN": 0.0, "MAX": 10.0 }
  ],
  "PASSES": [
    { "TARGET": "state", "PERSISTENT": true, "FLOAT": true, "WIDTH": "3", "HEIGHT": "1" },
    { "TARGET": "caus", "FLOAT": true, "WIDTH": "$WIDTH*min($HEIGHT,2160.0)/$HEIGHT", "HEIGHT": "min($HEIGHT,2160.0)" },
    { "TARGET": "caus1", "FLOAT": true, "WIDTH": "max($WIDTH*min($HEIGHT,2160.0)/$HEIGHT/2.0,1.0)", "HEIGHT": "max(min($HEIGHT,2160.0)/2.0,1.0)" },
    { "TARGET": "caus2", "FLOAT": true, "WIDTH": "max($WIDTH*min($HEIGHT,2160.0)/$HEIGHT/4.0,1.0)", "HEIGHT": "max(min($HEIGHT,2160.0)/4.0,1.0)" },
    { "TARGET": "caus3", "FLOAT": true, "WIDTH": "max($WIDTH*min($HEIGHT,2160.0)/$HEIGHT/8.0,1.0)", "HEIGHT": "max(min($HEIGHT,2160.0)/8.0,1.0)" },
    { "TARGET": "caus4", "FLOAT": true, "WIDTH": "max($WIDTH*min($HEIGHT,2160.0)/$HEIGHT/16.0,1.0)", "HEIGHT": "max(min($HEIGHT,2160.0)/16.0,1.0)" },
    { "TARGET": "caus5", "FLOAT": true, "WIDTH": "max($WIDTH*min($HEIGHT,2160.0)/$HEIGHT/32.0,1.0)", "HEIGHT": "max(min($HEIGHT,2160.0)/32.0,1.0)" },
    { "TARGET": "caus6", "FLOAT": true, "WIDTH": "max($WIDTH*min($HEIGHT,2160.0)/$HEIGHT/64.0,1.0)", "HEIGHT": "max(min($HEIGHT,2160.0)/64.0,1.0)" },
    { "TARGET": "caus7", "FLOAT": true, "WIDTH": "max($WIDTH*min($HEIGHT,2160.0)/$HEIGHT/128.0,1.0)", "HEIGHT": "max(min($HEIGHT,2160.0)/128.0,1.0)" },
    { "TARGET": "caus8", "FLOAT": true, "WIDTH": "max($WIDTH*min($HEIGHT,2160.0)/$HEIGHT/256.0,1.0)", "HEIGHT": "max(min($HEIGHT,2160.0)/256.0,1.0)" },
    { "TARGET": "caus9", "FLOAT": true, "WIDTH": "max($WIDTH*min($HEIGHT,2160.0)/$HEIGHT/512.0,1.0)", "HEIGHT": "max(min($HEIGHT,2160.0)/512.0,1.0)" },
    { "TARGET": "caus10", "FLOAT": true, "WIDTH": "max($WIDTH*min($HEIGHT,2160.0)/$HEIGHT/1024.0,1.0)", "HEIGHT": "max(min($HEIGHT,2160.0)/1024.0,1.0)" },
    {}
  ]
}*/

// Optics:
// - the pattern is a caustic: two rippled glass wheels refract the light, and where refracted rays converge the light
//   gathers into bright folds. Brightness = original area / refracted area = 1 / |det J| (Evan Wallace, "Rendering
//   Realtime Caustics in WebGL", 2016), J = I + s * hessian(glass height), from analytic second derivatives.
//   Where the glass folds the light over (det J < 0) three sheets of light overlap: that area is filled bright.
// - the light keeps the hue of Spot Color: bright folds saturate to the full colour instead of turning white.
// - Ripple Size = wavelength of the glass ripples, crest to crest (peak of the power spectrum of the rippled caustic:
//   1.15 noise units).
// - Ripple Speed = how fast the two wheels move against each other, in ripple sizes per second. At 1 a shape loses
//   half its correlation after about 0.25 s; the units in two videos (ADJ H2O, LIGHT4ME Water LED) are about 2.
// - Flow Speed = how fast both wheels move together, in ripple sizes per second.
// - out of focus the folds blur into soft blobs; the blur is taken from a chain of half-size copies of the caustic
//   and a cubic B-spline between them.

const float SIG = 0.5;               // marks buffer contents written by this shader
const float P = 256.0;               // period of the noise lattice
const float U_PER_RIPPLE = 1.15;     // noise units per Ripple Size (measured wavelength of the glass ripples)
const float STRENGTH_R = 0.045;      // refraction of the rippled glass (stronger turns the light black and white)
const float STRENGTH_C = 0.03;       // refraction of the crinkled glass
const float CREASE = 0.04;           // crinkled glass: width of a crease, in noise units (a few pixels at 1080p by default)
const vec2 MEAN_R = vec2(0.783, 0.451);    // mean raw caustic brightness = x + y * ln(1 / eps), rippled (fit, eps 0.002-0.06, 0.2 %)
const vec2 MEAN_C = vec2(0.908, 0.185);    // the same, crinkled (0.1 %)
const float FOLD = 2.0;              // brightness added where the light folds over (in units of the mean)
const float EXPOSURE_R = 1.54;       // light per unit of caustic: the core averages 0.5 of full brightness
const float EXPOSURE_C = 0.944;
const float EPS_MIN = 0.002;         // limits the brightness of a fold at very high resolutions
const float EPS_MAX = 0.1;           // the mean fit holds up to here; coarser than this the folds are sub-pixel anyway
const float BLUR = 0.25;             // blur in ripple sizes at Sharpness 0
const int LEVELS = 10;               // smaller copies of the caustic (blur up to about 900 texels)

float safe(float x, float lo, float hi) { return (x == x) ? clamp(x, lo, hi) : lo; }
float safeDef(float x, float lo, float hi, float d) { return (x == x) ? clamp(x, lo, hi) : d; }

// ---------- noise: 2D simplex noise, periodic, with second derivatives ----------
// Simplex rather than gradient noise: gradient noise has no curvature along its lattice lines, and a caustic made
// from it shows the lattice as a grid. Derivatives checked against finite differences.
const float F2 = 0.36602540378;      // (sqrt(3) - 1) / 2
const float G2 = 0.21132486540;      // (3 - sqrt(3)) / 6
float hash2(vec2 i, float seed) {
    i = mod(i, P);
    vec3 p = fract(vec3(i, seed) * vec3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}
vec2 skew(vec2 z) { return z + (z.x + z.y) * F2; }
void corner(vec2 ci, vec2 d, float seed, inout float n, inout vec2 gr, inout vec3 h) {
    float a = hash2(ci, seed) * 6.2831853;
    vec2 g = vec2(cos(a), sin(a));
    float t = max(0.5 - dot(d, d), 0.0);
    float t2 = t * t, t3 = t2 * t, gd = dot(g, d);
    n += t2 * t2 * gd;
    gr += t2 * t2 * g - 8.0 * t3 * gd * d;
    h += vec3(-16.0 * t3 * g.x * d.x + 48.0 * t2 * gd * d.x * d.x - 8.0 * t3 * gd,
              -16.0 * t3 * g.y * d.y + 48.0 * t2 * gd * d.y * d.y - 8.0 * t3 * gd,
              -8.0 * t3 * (g.x * d.y + g.y * d.x) + 48.0 * t2 * gd * d.x * d.y);
}
// value, gradient and hessian (xx, yy, xy) of the noise, with respect to the unskewed position; s = skewed lattice coordinates
void snoise(vec2 s, float seed, out float n, out vec2 gr, out vec3 h) {
    vec2 i = floor(s), f = s - i;
    vec2 d0 = f - (f.x + f.y) * G2;
    vec2 o1 = f.x > f.y ? vec2(1.0, 0.0) : vec2(0.0, 1.0);
    n = 0.0; gr = vec2(0.0); h = vec3(0.0);
    corner(i, d0, seed, n, gr, h);
    corner(i + o1, d0 - o1 + G2, seed, n, gr, h);
    corner(i + 1.0, d0 - 1.0 + 2.0 * G2, seed, n, gr, h);
    n *= 70.0; gr *= 70.0; h *= 70.0;
}
// the four octaves of the two glass wheels (octaves 0 and 1 = wheel A, 2 and 3 = wheel B): scale, rotation, amplitude
const vec4 L_SC = vec4(0.5, 1.065, 0.655, 1.355);
const vec4 L_ROT = vec4(0.0, 0.9, 2.1, 4.0);
const vec4 L_AMP = vec4(1.0, 0.3, 0.8, 0.24);
// crinkled glass: each octave folds into creases; -1 = a valley, which gathers the light into a bright line,
// +1 = a ridge, which spreads it into a dark line (as on crumpled foil, where both meet in facets)
const vec4 L_CRK = vec4(-1.0, 1.0, 1.0, -1.0);
// adds one octave's hessian in u space; off = its position in its own skewed lattice
// crinkle != 0: the octave becomes crinkle * smoothed |n|, a fold with a sharp crease
void layer(vec2 u, vec2 off, float sc, float rot, float seed, float amp, float crinkle, inout vec3 H) {
    float c = cos(rot), s = sin(rot);
    vec2 z = vec2(c * u.x - s * u.y, s * u.x + c * u.y) * sc;
    float n; vec2 g; vec3 h;
    snoise(skew(z) + off, seed, n, g, h);
    if (crinkle != 0.0) {
        float q = sqrt(n * n + CREASE * CREASE);
        float d1 = n / q, d2 = CREASE * CREASE / (q * q * q);
        h = crinkle * (d2 * vec3(g.x * g.x, g.y * g.y, g.x * g.y) + d1 * h);
    }
    H += amp * sc * sc * vec3(c * c * h.x + 2.0 * c * s * h.z + s * s * h.y,
                              s * s * h.x - 2.0 * c * s * h.z + c * c * h.y,
                              -c * s * h.x + (c * c - s * s) * h.z + c * s * h.y);
}
// how far an octave's lattice moves when its wheel moves by m in u space
vec2 latticeMove(vec2 m, float sc, float rot) {
    float c = cos(rot), s = sin(rot);
    return skew(vec2(c * m.x - s * m.y, s * m.x + c * m.y) * sc);
}

// ---------- reading float buffers (not filtered by Wire): manual bilinear and cubic B-spline ----------
float texel(int lvl, vec2 ij) {
    vec2 s;
    if (lvl == 0) { s = IMG_SIZE(caus); return IMG_NORM_PIXEL(caus, (clamp(ij, vec2(0.0), s - 1.0) + 0.5) / s).r; }
    if (lvl == 1) { s = IMG_SIZE(caus1); return IMG_NORM_PIXEL(caus1, (clamp(ij, vec2(0.0), s - 1.0) + 0.5) / s).r; }
    if (lvl == 2) { s = IMG_SIZE(caus2); return IMG_NORM_PIXEL(caus2, (clamp(ij, vec2(0.0), s - 1.0) + 0.5) / s).r; }
    if (lvl == 3) { s = IMG_SIZE(caus3); return IMG_NORM_PIXEL(caus3, (clamp(ij, vec2(0.0), s - 1.0) + 0.5) / s).r; }
    if (lvl == 4) { s = IMG_SIZE(caus4); return IMG_NORM_PIXEL(caus4, (clamp(ij, vec2(0.0), s - 1.0) + 0.5) / s).r; }
    if (lvl == 5) { s = IMG_SIZE(caus5); return IMG_NORM_PIXEL(caus5, (clamp(ij, vec2(0.0), s - 1.0) + 0.5) / s).r; }
    if (lvl == 6) { s = IMG_SIZE(caus6); return IMG_NORM_PIXEL(caus6, (clamp(ij, vec2(0.0), s - 1.0) + 0.5) / s).r; }
    if (lvl == 7) { s = IMG_SIZE(caus7); return IMG_NORM_PIXEL(caus7, (clamp(ij, vec2(0.0), s - 1.0) + 0.5) / s).r; }
    if (lvl == 8) { s = IMG_SIZE(caus8); return IMG_NORM_PIXEL(caus8, (clamp(ij, vec2(0.0), s - 1.0) + 0.5) / s).r; }
    if (lvl == 9) { s = IMG_SIZE(caus9); return IMG_NORM_PIXEL(caus9, (clamp(ij, vec2(0.0), s - 1.0) + 0.5) / s).r; }
    s = IMG_SIZE(caus10); return IMG_NORM_PIXEL(caus10, (clamp(ij, vec2(0.0), s - 1.0) + 0.5) / s).r;
}
vec2 levelSize(int lvl) {
    if (lvl == 0) return IMG_SIZE(caus);
    if (lvl == 1) return IMG_SIZE(caus1);
    if (lvl == 2) return IMG_SIZE(caus2);
    if (lvl == 3) return IMG_SIZE(caus3);
    if (lvl == 4) return IMG_SIZE(caus4);
    if (lvl == 5) return IMG_SIZE(caus5);
    if (lvl == 6) return IMG_SIZE(caus6);
    if (lvl == 7) return IMG_SIZE(caus7);
    if (lvl == 8) return IMG_SIZE(caus8);
    if (lvl == 9) return IMG_SIZE(caus9);
    return IMG_SIZE(caus10);
}
float bilinear(int lvl, vec2 st) {                  // st: texel coordinates, texel centres at integers
    vec2 i = floor(st), f = st - i;
    return mix(mix(texel(lvl, i), texel(lvl, i + vec2(1.0, 0.0)), f.x),
               mix(texel(lvl, i + vec2(0.0, 1.0)), texel(lvl, i + vec2(1.0, 1.0)), f.x), f.y);
}
float bspline(int lvl, vec2 uv) {                   // smooth cubic B-spline, from four bilinear reads
    vec2 st = uv * levelSize(lvl) - 0.5;
    vec2 i = floor(st), f = st - i;
    vec2 f2 = f * f, f3 = f2 * f;
    vec2 w0 = (1.0 - 3.0 * f + 3.0 * f2 - f3) / 6.0;
    vec2 w1 = (4.0 - 6.0 * f2 + 3.0 * f3) / 6.0;
    vec2 w2 = (1.0 + 3.0 * f + 3.0 * f2 - 3.0 * f3) / 6.0;
    vec2 w3 = f3 / 6.0;
    vec2 s0 = w0 + w1, s1 = w2 + w3;
    vec2 o0 = i - 1.0 + w1 / s0, o1 = i + 1.0 + w3 / s1;
    return s0.y * (s0.x * bilinear(lvl, vec2(o0.x, o0.y)) + s1.x * bilinear(lvl, vec2(o1.x, o0.y)))
         + s1.y * (s0.x * bilinear(lvl, vec2(o0.x, o1.y)) + s1.x * bilinear(lvl, vec2(o1.x, o1.y)));
}

vec2 rot2(vec2 v, float a) { float c = cos(a), s = sin(a); return vec2(c * v.x - s * v.y, s * v.x + c * v.y); }

void main() {
    vec2 uv = isf_FragNormCoord;
    vec2 inSize = IMG_SIZE(inputImage);
    // in a pass, RENDERSIZE is the size of the pass; the input has the output's size
    vec2 res = max(inSize.x > 0.5 && inSize.y > 0.5 ? inSize : RENDERSIZE, vec2(1.0));
    float aspect = res.x / res.y;
    float safeScale = clamp(scale, 0.001, 1000.0);
    float A = aspect / safeScale, H = 1.0 / safeScale;     // half width and height of the frame in scene units
    vec2 p = (uv - 0.5) * vec2(A, H) * 2.0;                 // scene units, origin in the frame centre

    float R = safe(spotSize, 0.0, 1000.0);                  // spot radius (half brightness of the edge), scene units
    float core = safe(coreSize, 0.0, 1000.0);               // radius of the fully bright core, scene units
    float eb = safeDef(edgeBrightness, 0.0, 1.0, 0.35);
    float es = safeDef(edgeSoftness, 0.0, 1.0, 0.15);
    float rs = safeDef(rippleSize, 0.001, 1000.0, 0.35);    // ripple size, scene units
    float sh = safeDef(sharpness, 0.0, 1.0, 1.0);
    bool crinkled = safe(glassStyle, 0.0, 1.0) > 0.5;       // 0 = rippled, 1 = crinkled
    float sigmaScene = (1.0 - sh) * BLUR * rs;              // blur, scene units

    // ---------- pass 0: time, the positions of the wheels and the angle of the pattern ----------
    if (PASSINDEX == 0) {
        // pixel 0: time, frame time, pattern angle; pixels 1 and 2: where the four glass octaves are
        vec4 s0 = IMG_NORM_PIXEL(state, vec2(0.5 / 3.0, 0.5));
        vec4 s1 = IMG_NORM_PIXEL(state, vec2(1.5 / 3.0, 0.5));
        vec4 s2 = IMG_NORM_PIXEL(state, vec2(2.5 / 3.0, 0.5));
        bool fresh = !(abs(s0.a - SIG) < 0.01);
        float now = clockH * 3600.0 + clockM * 60.0 + clockS + clockMs * 0.001;
        if (fresh) { s0 = vec4(now, 0.0, 0.0, SIG); s1 = vec4(0.0); s2 = vec4(0.0); }
        float raw = clamp(now - safe(s0.r, -1e6, 1e6), 0.0, 0.1);   // 0 after midnight or a pause; at most 0.1 s
        float dt = fresh ? 0.0 : raw;
        // the pattern turns about the spot centre; one turn per minute at Rotation Speed 1, counter-clockwise
        float theta = mod(safe(s0.b, 0.0, 6.2831853) + safe(rotationSpeed, -1000.0, 1000.0) * 6.2831853 / 60.0 * dt, 6.2831853);
        // the wheels move in the picture along Flow Direction; in the turned pattern that direction is turned back
        float fa = radians(safeDef(flowDirection, -1e5, 1e5, 270.0));
        vec2 fd = rot2(vec2(cos(fa), sin(fa)), -theta);
        float flow = safe(flowSpeed, 0.0, 1000.0), rel = safe(rippleSpeed, 0.0, 1000.0);
        vec2 mA = -fd * (flow + 0.5 * rel) * U_PER_RIPPLE * dt;     // wheel A, noise units this frame
        vec2 mB = -fd * (flow - 0.5 * rel) * U_PER_RIPPLE * dt;     // wheel B
        vec4 o1 = vec4(safe(s1.r, 0.0, P), safe(s1.g, 0.0, P), safe(s1.b, 0.0, P), safe(s1.a, 0.0, P));
        vec4 o2 = vec4(safe(s2.r, 0.0, P), safe(s2.g, 0.0, P), safe(s2.b, 0.0, P), safe(s2.a, 0.0, P));
        o1 = mod(o1 + vec4(latticeMove(mA, L_SC.x, L_ROT.x), latticeMove(mA, L_SC.y, L_ROT.y)), P);
        o2 = mod(o2 + vec4(latticeMove(mB, L_SC.z, L_ROT.z), latticeMove(mB, L_SC.w, L_ROT.w)), P);
        gl_FragColor = uv.x < 1.0 / 3.0 ? vec4(now, dt, theta, SIG) : uv.x < 2.0 / 3.0 ? o1 : o2;
        return;
    }
    vec4 s0 = IMG_NORM_PIXEL(state, vec2(0.5 / 3.0, 0.5));
    vec4 s1 = IMG_NORM_PIXEL(state, vec2(1.5 / 3.0, 0.5));
    vec4 s2 = IMG_NORM_PIXEL(state, vec2(2.5 / 3.0, 0.5));
    bool valid = abs(s0.a - SIG) < 0.01;
    vec4 o1 = valid ? vec4(safe(s1.r, 0.0, P), safe(s1.g, 0.0, P), safe(s1.b, 0.0, P), safe(s1.a, 0.0, P)) : vec4(0.0);
    vec4 o2 = valid ? vec4(safe(s2.r, 0.0, P), safe(s2.g, 0.0, P), safe(s2.b, 0.0, P), safe(s2.a, 0.0, P)) : vec4(0.0);
    float theta = valid ? safe(s0.b, 0.0, 6.2831853) : 0.0;

    // the spot: centre relative to the frame (as Deco Fan); d = offset from the centre, scene units
    vec2 c = vec2(safe(spotX, -1000.0, 1000.0) * A, safe(spotY, -1000.0, 1000.0) * H);
    vec2 d = p - c;
    float r = length(d);
    float rOut = R * (1.0 + 0.5 * es);                      // where the light ends

    // ---------- pass 1: the caustic, sharp ----------
    if (PASSINDEX == 1) {
        // outside the light the caustic is not needed; the mean (1) keeps the blur from darkening the edge
        if (R <= 0.0 || r > rOut + 4.0 * sigmaScene + 0.02 * H) { gl_FragColor = vec4(1.0, 0.0, 0.0, 1.0); return; }
        vec2 u = rot2(d, -theta) * U_PER_RIPPLE / rs;         // noise units, turned with the pattern
        vec3 Hs = vec3(0.0);
        vec4 crk = crinkled ? L_CRK : vec4(0.0);
        layer(u, o1.xy, L_SC.x, L_ROT.x, 1.0, L_AMP.x, crk.x, Hs);
        layer(u, o1.zw, L_SC.y, L_ROT.y, 2.0, L_AMP.y, crk.y, Hs);
        layer(u, o2.xy, L_SC.z, L_ROT.z, 3.0, L_AMP.z, crk.z, Hs);
        layer(u, o2.zw, L_SC.w, L_ROT.w, 4.0, L_AMP.w, crk.w, Hs);
        float s = crinkled ? STRENGTH_C : STRENGTH_R;
        float det = (1.0 + s * Hs.x) * (1.0 + s * Hs.y) - s * s * Hs.z * Hs.z;
        // a fold thinner than a texel would flicker: limit it to the size of a texel
        float ppuC = 0.5 * IMG_SIZE(caus).y * safeScale;     // texels per scene unit in this pass
        float eps = clamp(0.6 * U_PER_RIPPLE / (rs * ppuC), EPS_MIN, EPS_MAX);
        vec2 mn = crinkled ? MEAN_C : MEAN_R;
        // at a crease det can change by far more than eps within one texel: smooth over what it changes per texel
        float w = max(eps, 0.5 * fwidth(det));
        float I = 1.0 / sqrt(det * det + w * w) / (mn.x + mn.y * log(1.0 / eps));
        I += FOLD * clamp(0.5 - det / (2.0 * w), 0.0, 1.0);      // the light folded over: three sheets overlap
        gl_FragColor = vec4(I, 0.0, 0.0, 1.0);
        return;
    }

    // ---------- passes 2-11: each a half-size copy of the one before ----------
    if (PASSINDEX >= 2 && PASSINDEX <= 1 + LEVELS) {
        int src = PASSINDEX - 2;
        vec2 st = uv * levelSize(src) - 0.5;               // the four texels under this one
        gl_FragColor = vec4(bilinear(src, st), 0.0, 0.0, 1.0);
        return;
    }

    // ---------- pass 12: spot, colour, output ----------
    vec4 srcCol = IMG_NORM_PIXEL(inputImage, uv);
    vec3 L = vec3(0.0);
    vec3 col = clamp(spotColor.rgb, 0.0, 1.0) * clamp(spotColor.a, 0.0, 1.0);
    if (!(col.r == col.r && col.g == col.g && col.b == col.b)) col = vec3(0.0);
    if (R > 0.0 && r < rOut) {
        // sharpness: blur in texels of the caustic, then the copy that has that blur
        float ppuC = 0.5 * IMG_SIZE(caus).y * safeScale;
        float sigma = sigmaScene * ppuC;
        float lv = clamp(log2(max(sigma, 1e-4) / 0.9), 0.0, float(LEVELS) - 0.001);
        int l0 = int(floor(lv));
        float I = max(mix(bspline(l0, uv), bspline(l0 + 1, uv), lv - float(l0)), 0.0);

        // beam: fully bright core, falling to Edge Brightness at the edge, then the soft edge (half brightness at R)
        float prof = eb + (1.0 - eb) * (1.0 - smoothstep(core, max(R, core + 1e-5), r));
        float mask = es > 0.0 ? 1.0 - smoothstep(R * (1.0 - 0.5 * es), rOut, r) : step(r, R);

        // light: keeps the hue of Spot Color; the brightest folds saturate to the full colour
        vec3 lin = col * I * (crinkled ? EXPOSURE_C : EXPOSURE_R);
        float m = max(lin.r, max(lin.g, lin.b));
        L = m > 1e-6 ? lin * (1.0 - exp(-m)) / m : lin;
        // the beam scales the visible brightness, so Edge Brightness 0.35 shows the edge at 35 % of the core
        L *= prof * mask;
    }
    // the light adds to the picture below
    float sa = clamp(srcCol.a, 0.0, 1.0);
    vec3 P_ = srcCol.rgb * sa + L;
    float a = clamp(max(sa, max(P_.r, max(P_.g, P_.b))), 0.0, 1.0);
    gl_FragColor = a > 0.0 ? vec4(clamp(P_ / a, 0.0, 1.0), a) : vec4(0.0);
}
