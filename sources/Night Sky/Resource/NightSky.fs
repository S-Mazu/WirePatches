/*{
    "DESCRIPTION": "Night Sky - a realistic-looking fantasy night sky (stars, bright stars, Milky Way, nebulae, moon, comet, aurora, heat lightning, shooting stars, horizon glow). Follows the surface model: height is the reference, Scale multiplies all sizes; the visible area is y +-1/scale, x +-aspect/scale scene units. stateImage = output of NightSkyAnalysis.fs (wall clock and surge phase in pixel 0, 16 band levels in pixels 1-16, current flash in pixel 19, shooting star slots in pixels 20-27).",
    "CREDIT": "Stefan Mazur - https://github.com/S-Mazu/WirePatches. Moon: NASA's Scientific Visualization Studio, CGI Moon Kit.",
    "ISFVSN": "2",
    "CATEGORIES": ["Generator"],
    "INPUTS": [
        {"NAME": "stateImage", "TYPE": "image"},
        {"NAME": "moonColorImage", "TYPE": "image"},
        {"NAME": "moonSlopeImage", "TYPE": "image"},
        {"NAME": "scale", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1000.0},
        {"NAME": "clock", "TYPE": "float", "DEFAULT": 0.0, "MIN": -1000000.0, "MAX": 1000000.0},
        {"NAME": "seed", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1000.0},

        {"NAME": "starDensity", "TYPE": "float", "DEFAULT": 1500.0, "MIN": 0.0, "MAX": 20000.0},
        {"NAME": "starSize", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 5.0},
        {"NAME": "starTwinkle", "TYPE": "float", "DEFAULT": 0.3, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "starColor", "TYPE": "color", "DEFAULT": [1.0, 1.0, 1.0, 1.0]},
        {"NAME": "hueVariation", "TYPE": "float", "DEFAULT": 15.0, "MIN": 0.0, "MAX": 180.0},

        {"NAME": "brightStarDensity", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 20.0},
        {"NAME": "brightStarSize", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 5.0},
        {"NAME": "brightStarTwinkle", "TYPE": "float", "DEFAULT": 0.2, "MIN": 0.0, "MAX": 1.0},

        {"NAME": "milkyWayX", "TYPE": "float", "DEFAULT": -0.6, "MIN": -10.0, "MAX": 10.0},
        {"NAME": "milkyWayY", "TYPE": "float", "DEFAULT": 0.0, "MIN": -10.0, "MAX": 10.0},
        {"NAME": "milkyWayWidth", "TYPE": "float", "DEFAULT": 0.35, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "milkyWayRotation", "TYPE": "float", "DEFAULT": 60.0, "MIN": -180.0, "MAX": 180.0},
        {"NAME": "milkyWayBrightness", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 4.0},
        {"NAME": "milkyWayColor", "TYPE": "color", "DEFAULT": [1.0, 1.0, 1.0, 1.0]},
        {"NAME": "dustOpacity", "TYPE": "float", "DEFAULT": 0.8, "MIN": 0.0, "MAX": 1.0},

        {"NAME": "nebulaDensity", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 20.0},
        {"NAME": "nebulaSize", "TYPE": "float", "DEFAULT": 0.25, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "nebulaBrightness", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 4.0},
        {"NAME": "nebulaColor", "TYPE": "color", "DEFAULT": [1.0, 0.35, 0.55, 1.0]},

        {"NAME": "moonX", "TYPE": "float", "DEFAULT": 0.95, "MIN": -10.0, "MAX": 10.0},
        {"NAME": "moonY", "TYPE": "float", "DEFAULT": 0.5, "MIN": -10.0, "MAX": 10.0},
        {"NAME": "moonOpacity", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "moonSize", "TYPE": "float", "DEFAULT": 0.16, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "moonPhase", "TYPE": "float", "DEFAULT": 0.4, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "moonRotation", "TYPE": "float", "DEFAULT": -20.0, "MIN": -180.0, "MAX": 180.0},
        {"NAME": "moonColor", "TYPE": "color", "DEFAULT": [1.0, 0.98, 0.94, 1.0]},

        {"NAME": "cometX", "TYPE": "float", "DEFAULT": -1.2, "MIN": -10.0, "MAX": 10.0},
        {"NAME": "cometY", "TYPE": "float", "DEFAULT": 0.25, "MIN": -10.0, "MAX": 10.0},
        {"NAME": "cometSize", "TYPE": "float", "DEFAULT": 0.04, "MIN": 0.0, "MAX": 0.5},
        {"NAME": "cometRotation", "TYPE": "float", "DEFAULT": 115.0, "MIN": -180.0, "MAX": 180.0},
        {"NAME": "tailSize", "TYPE": "float", "DEFAULT": 0.6, "MIN": 0.0, "MAX": 4.0},
        {"NAME": "cometBrightness", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 4.0},
        {"NAME": "cometColor", "TYPE": "color", "DEFAULT": [1.0, 0.93, 0.8, 1.0]},

        {"NAME": "auroraBrightness", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 4.0},
        {"NAME": "auroraY", "TYPE": "float", "DEFAULT": 0.35, "MIN": -2.0, "MAX": 4.0},
        {"NAME": "auroraHeight", "TYPE": "float", "DEFAULT": 0.3, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "auroraCount", "TYPE": "float", "DEFAULT": 2.0, "MIN": 0.0, "MAX": 6.0},
        {"NAME": "auroraTwist", "TYPE": "float", "DEFAULT": 1.5, "MIN": 0.0, "MAX": 4.0},
        {"NAME": "auroraColor", "TYPE": "color", "DEFAULT": [0.35, 1.0, 0.45, 1.0]},
        {"NAME": "auroraTopColor", "TYPE": "color", "DEFAULT": [0.6, 0.25, 0.85, 1.0]},

        {"NAME": "lightningDensity", "TYPE": "float", "DEFAULT": 3.0, "MIN": 0.0, "MAX": 10.0},
        {"NAME": "lightSource", "TYPE": "float", "DEFAULT": 270.0, "MIN": 0.0, "MAX": 360.0},
        {"NAME": "lightningColor", "TYPE": "color", "DEFAULT": [0.8, 0.7, 1.0, 1.0]},

        {"NAME": "shootingStarDirection", "TYPE": "float", "DEFAULT": 225.0, "MIN": 0.0, "MAX": 360.0},
        {"NAME": "spread", "TYPE": "float", "DEFAULT": 30.0, "MIN": 0.0, "MAX": 360.0},
        {"NAME": "shootingStarSize", "TYPE": "float", "DEFAULT": 0.3, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "shootingStarLife", "TYPE": "float", "DEFAULT": 0.8, "MIN": 0.0, "MAX": 5.0},
        {"NAME": "shootingStarColor", "TYPE": "color", "DEFAULT": [1.0, 1.0, 1.0, 1.0]},

        {"NAME": "horizonColor", "TYPE": "color", "DEFAULT": [1.0, 0.75, 0.45, 1.0]},
        {"NAME": "horizonBrightness", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 4.0},

        {"NAME": "backdropOn", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "backdropColor", "TYPE": "color", "DEFAULT": [0.01, 0.014, 0.04, 1.0]}
    ]
}*/

// ---------------------------------------------------------------------------------------------------------
// Look: measured against the agreed feature lists (Unsplash references "Polarlichter", "Milchstraße").
// Physical numbers and their sources:
// - star counts grow by about 3x per magnitude, flux falls by 2.512 per magnitude (Pogson);
//   perceived brightness ~ flux^0.4 (Stevens' power law for brightness, exponent 0.33 to 0.5)
// - star colours by spectral class: Mitchell Charity, "What color are the stars?" (vendian.org)
// - aurora: green 557.7 nm at the lower edge, red/violet higher up, pink N2 fringe below the edge in strong
//   displays; rays follow the magnetic field lines, which look vertical from the ground
// - moon: lunar-Lambert photometry with McEwen's phase polynomial (L(0) = 1, pure Lommel-Seeliger at full moon)
// - bright stars flash in colours because turbulent air refracts each colour differently, at least several times a
//   second, most of all low over the horizon (Sky & Telescope, "Sirius-ly scintillating"; Chandra FAQ)
// - comet: a curved, fanning dust tail with fine streamers and a separate straight, faint blue ion tail
//   (reference: C/2020 F3 NEOWISE, Wikimedia Commons)
// - heat lightning: a distant storm; a flash lasts about 0.2 s and is made of several strokes (HyperPhysics;
//   NWS); the cells light up from inside, the anvil and the air around spread the light (Commons and Unsplash
//   references; wetter.de)
// - shooting stars glow for a fraction of a second to a few seconds (Britannica); colours: sodium yellow, nickel
//   green, magnesium blue-white (American Meteor Society), slow ones reddish (Astronomy)
// Everything else is a design choice, named as such.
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
// a soft round light: flux-conserving, so points smaller than a pixel get dimmer instead of disappearing
float glow(float d, float sigma, float pix) {
    float s = max(sigma, 0.6 * pix);
    return exp(-0.5 * d * d / (s * s)) * (sigma * sigma) / (s * s);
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
void over(inout vec3 col, inout float a, vec3 c, float ca) { col = c * ca + col * (1.0 - ca); a = ca + a * (1.0 - ca); }
void addLight(inout vec3 col, inout float a, vec3 c) { col += c; a = min(1.0, a + max(max(c.r, c.g), c.b)); }

// aurora warp: a slow, smooth displacement field that folds the ribbon into S-curves and curls
vec2 auroraWarp(vec2 q, float sk, float t) {
    // two smooth octaves only: finer octaves make the edge jagged like a mountain ridge
    vec2 a = vec2(vnoise(q * 0.7 + vec2(sk, t * 0.5)), vnoise(q * 0.7 + vec2(sk + 31.7, 5.1 - t * 0.4)));
    vec2 b = vec2(vnoise(q * 1.5 + vec2(sk + 5.3, -t * 0.7)), vnoise(q * 1.5 + vec2(sk + 47.1, 2.3 + t * 0.6)));
    return (a - 0.5) + 0.3 * (b - 0.5);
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
    // real time from the analysis (wall clock, seconds of the day): flashes and events run in seconds, not with Clock
    vec2 stS2 = IMG_SIZE(stateImage);
    float now = IMG_NORM_PIXEL(stateImage, vec2(0.5) / stS2).a;
    if (!(now >= 0.0 && now < 100000.0)) now = 0.0;
    float nowM = mod(now, 1000.0);                                       // keeps noise inputs small (float precision)

    // horizon: the bottom edge of the output (a shifted horizon would only repeat Arena's Transform);
    // close above it the sky is dimmed by the long path through the air (extinction).
    float hy = bottom;
    float above = smoothstep(hy - pix, hy + pix, p.y);
    float ext = above * (0.25 + 0.75 * smoothstep(hy, hy + 0.15, p.y));

    vec3 col = vec3(0.0);
    float alpha = 0.0;
    if (backdropOn > 0.5) { col = backdropColor.rgb; alpha = 1.0; }

    // ----- Milky Way: a band through (X, Y) along Rotation; granular star clouds, sharp dust lanes, a warm core -----
    float band = 0.0, dust = 0.0;
    float mwB = clamp(milkyWayBrightness, 0.0, 4.0);
    float hw = clamp(milkyWayWidth, 0.0, 2.0);
    if (mwB > 0.0 && hw > 0.0) {
        float ra = radians(clamp(milkyWayRotation, -180.0, 180.0));
        vec2 dir = vec2(cos(ra), sin(ra));
        vec2 q = p - vec2(clamp(milkyWayX, -10.0, 10.0), clamp(milkyWayY, -10.0, 10.0));
        float u = dot(q, dir), v = dot(q, vec2(-dir.y, dir.x));
        float bulge = exp(-(u * u) / (6.0 * hw * hw));
        v += 0.25 * hw * (fbm3(vec2(u / (2.5 * hw), sd)) - 0.5);        // the band meanders a little
        float hwl = hw * (1.0 + 0.7 * bulge);
        float haze = exp(-1.2 * (v * v) / (hwl * hwl));                    // broad faint glow
        vec2 bq = vec2(u, v) / hw;
        float clouds = fbm(bq * 1.8 + vec2(sd, 3.0) + 0.7 * vec2(fbm3(bq * 0.9 + 11.0), fbm3(bq * 0.9 + 23.0)));
        float grain = vnoise(bq * 18.0 + sd) * 0.5 + vnoise(bq * 41.0 + 7.0) * 0.5;   // star clouds are granular
        band = haze * (0.15 + 1.2 * clouds * clouds) * (0.4 + 1.2 * grain * grain) * (1.0 + 1.6 * bulge);
        // dust: sharp, fibrous lanes (ridges of noise) and the great rift along the middle, strongest at the core
        float ridge = 1.0 - abs(2.0 * fbm(bq * vec2(1.0, 2.2) + vec2(41.0, sd)) - 1.0);
        float patches = smoothstep(0.45, 0.75, fbm3(bq * 1.3 + vec2(sd, 61.0)));      // dark clouds come in patches
        float lanes = pow(clamp(ridge, 0.0, 1.0), 4.0) * patches;
        float rift = exp(-pow((v - 0.12 * hw * (fbm3(vec2(u / hw, 7.0 + sd)) - 0.5)) / (0.16 * hwl), 2.0));
        dust = clamp(dustOpacity, 0.0, 1.0) * clamp((rift * (0.5 + 0.5 * bulge) * smoothstep(0.35, 0.7, fbm3(bq * 2.0 + 5.0)) + lanes) * haze * 1.4, 0.0, 1.0);
        vec3 arms = milkyWayColor.rgb * vec3(0.78, 0.82, 1.0);             // bluish-violet arms
        vec3 core = milkyWayColor.rgb * vec3(1.0, 0.9, 0.7);               // cream-yellow core
        vec3 mw = mix(arms, core, bulge) * band * 0.11;
        // red emission nebulae embedded in the band
        float pink = smoothstep(0.62, 0.82, fbm(bq * 2.6 + vec2(sd + 70.0, 13.0))) * haze;
        mw += vec3(1.0, 0.3, 0.45) * pink * 0.12;
        mw *= (1.0 - dust) * mwB;
        // dust also takes light from the faint sky glow behind it, so lanes look darker than their surroundings
        if (alpha > 0.0) col *= 1.0 - 0.5 * dust;
        addLight(col, alpha, mw * ext);
    }

    // ----- nebulae: glowing clouds, Density per reference area -----
    float nbD = clamp(nebulaDensity, 0.0, 20.0), nbB = clamp(nebulaBrightness, 0.0, 4.0);
    float nbR = clamp(nebulaSize, 0.0, 2.0);
    if (nbD > 0.0 && nbB > 0.0 && nbR > 0.0) {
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
            if (length(d) > 1.6 * r) continue;
            vec2 nq = rot(d, hash12(id + 5.0) * TAU) / r;
            float w = fbm(nq * 1.4 + id * 3.1 + 0.5 * vec2(fbm3(nq * 2.0 + 7.0), fbm3(nq * 2.0 + 13.0)));
            float shape = exp(-2.2 * dot(nq, nq)) * pow(clamp(w * 1.25 - 0.2, 0.0, 1.0), 2.0);
            float hv = (hash12(id + sd + 8.8) - 0.5) * 2.0 * clamp(hueVariation, 0.0, 180.0);
            vec3 c1 = hueRotate(nebulaColor.rgb, hv);
            float lum = max(max(c1.r, c1.g), c1.b);
            vec3 c2 = mix(c1, vec3(0.45, 0.55, 1.0) * lum, 0.6);              // bluish reflection fringe; never turns green
            nb += mix(c2, c1, smoothstep(0.1, 0.5, shape)) * shape;
        }
        addLight(col, alpha, max(nb, 0.0) * 0.35 * nbB * (1.0 - 0.7 * dust) * ext);
    }

    // ----- stars: five magnitude classes, about 3x more stars per class, 2.512x less flux; plus the
    // dense faint stars that make up the Milky Way -----
    float stD = clamp(starDensity, 0.0, 20000.0);
    float stS = clamp(starSize, 0.0, 5.0);
    float tw = clamp(starTwinkle, 0.0, 1.0);
    if (stS > 0.0) {
        vec3 st = vec3(0.0);
        for (int k = 0; k < 6; k++) {
            float fk = float(k);
            // class k holds 3^k / 121 of the stars; class 5 is the dust of stars inside the Milky Way
            float dens = k < 5 ? stD * pow(3.0, fk) / 121.0 : max(stD, 500.0) * 4.0;
            if (dens <= 0.0) continue;
            float cs = sqrt(4.0 / dens);
            float flux = pow(2.512, -min(fk, 5.0));
            float bright = 1.4 * pow(flux, 0.4);
            float sigma = 0.0012 * stS * (0.3 + 0.7 * pow(flux, 0.35));       // Star Size is a factor; 1 = the default look
            vec2 cell = floor(p / cs);
            for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
                vec2 id = cell + vec2(float(i), float(j)) + fk * 1000.0;
                vec2 h = hash22(id + sd);
                vec2 c = (cell + vec2(float(i), float(j)) + 0.1 + 0.8 * h) * cs;
                float d = length(p - c);
                if (d > 12.0 * max(sigma, pix)) continue;
                float hk = hash12(id + 17.0 + sd);
                if (k == 5) {                                                // Milky Way stars only where the band is
                    if (hk > clamp(band * 0.9, 0.0, 1.0) * min(mwB, 1.0)) continue;
                }
                // twinkle: every star on its own curve, with its own rate (0.8 to 2 cycles per clock unit),
                // so the sky never flickers as a whole
                float rate = 0.8 + 1.2 * hash12(id + 31.0);
                float nS = noise1(clk * rate + hash12(id + 47.0) * 100.0);
                float nT = clamp((nS - 0.5) * 1.4 + 0.5, 0.0, 1.0);
                float twinkle = 1.0 + tw * (2.0 * nT - 1.0);
                float var = 0.55 + 0.9 * hash12(id + 61.0);
                vec3 sc = starClassColor(hash12(id + 73.0 + sd));
                sc = mix(vec3(1.0), sc, k < 2 ? 0.85 : 0.25);               // only the brightest show their colour
                // Hue Variation as in Galaxy: a fixed random turn per star, up to this many degrees; white stays white
                sc = hueRotate(sc * starColor.rgb, (hash12(id + 89.0) - 0.5) * 2.0 * clamp(hueVariation, 0.0, 180.0));
                if (k == 5) sc *= milkyWayColor.rgb;                          // the band's own stars carry Milky Way Color
                float g = glow(d, sigma * (0.7 + 0.5 * var), pix);
                if (k < 2) g += 0.05 * exp(-d / (6.0 * max(sigma, pix))) * (sigma * sigma) / max(sigma * sigma, pix * pix);
                st += sc * g * bright * var * twinkle;
            }
        }
        st *= 1.0 - 0.85 * dust;
        addLight(col, alpha, max(st, 0.0) * ext);
    }

    // ----- bright stars: a few white stars, clearly brighter than the rest. Bright Star Twinkle lets them flash in
    // colours: red, green and blue flicker on their own, about 8 times a second, stronger near the horizon -----
    float bsD = clamp(brightStarDensity, 0.0, 20.0), bsS = clamp(brightStarSize, 0.0, 5.0);
    float bsT = clamp(brightStarTwinkle, 0.0, 1.0);
    if (bsD > 0.0 && bsS > 0.0) {
        float cs = sqrt(4.0 / bsD);
        vec2 cell = floor(p / cs);
        float sigma = 0.0028 * bsS;
        vec3 bs = vec3(0.0);
        for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
            vec2 id = cell + vec2(float(i), float(j)) + 7000.0;
            vec2 c = (cell + vec2(float(i), float(j)) + 0.15 + 0.7 * hash22(id + sd + 3.3)) * cs;
            float d = length(p - c);
            if (d > 40.0 * max(sigma, pix)) continue;
            vec3 base = mix(vec3(0.8, 0.86, 1.0), vec3(1.0), hash12(id + 5.1));   // B to F class: white to blue-white
            float near = 0.5 + exp(-max(c.y - hy, 0.0) / 0.6);              // more air near the horizon (design: 1.5 to 0.5)
            float k = bsT * near;
            float tt = nowM * 8.0 + hash12(id + 9.0) * 100.0;
            vec3 n = vec3(noise1(tt), noise1(tt + 31.7), noise1(tt + 67.1));
            vec3 chroma = (n - dot(n, vec3(1.0 / 3.0))) * 3.0;               // which colour the air sends to the eye
            float amp = 1.0 + k * (2.0 * noise1(tt * 0.7 + 11.0) - 1.0) * 0.8;  // brightness jumps
            vec3 sc = max(base * amp + k * chroma, 0.0);
            float g = glow(d, sigma, pix) + 0.06 * exp(-d / (8.0 * max(sigma, pix))) * (sigma * sigma) / max(sigma * sigma, pix * pix);
            bs += sc * g * 6.0;
        }
        addLight(col, alpha, max(bs, 0.0) * (1.0 - 0.85 * dust) * ext);
    }

    // ----- horizon glow: a narrow warm band just above the horizon that fades quickly; light, not backdrop -----
    float hzB = clamp(horizonBrightness, 0.0, 4.0);
    if (hzB > 0.0) {
        float hd = max(p.y - hy, 0.0);
        float hg = (0.7 * exp(-hd / 0.06) + 0.3 * exp(-hd / 0.25)) * above;
        addLight(col, alpha, horizonColor.rgb * hg * 0.12 * hzB);
    }

    // ----- comet: a bright head, a curved dust tail that fans out with fine streamers, and a straight blue ion
    // tail a little off the dust tail. Comet Rotation is where the tail points; Tail Size its length -----
    float cB = clamp(cometBrightness, 0.0, 4.0), cR = clamp(cometSize, 0.0, 0.5);
    if (cB > 0.0 && cR > 0.0) {
        vec2 q = p - vec2(clamp(cometX, -10.0, 10.0), clamp(cometY, -10.0, 10.0));
        float ang = radians(clamp(cometRotation, -180.0, 180.0));
        vec2 ax = vec2(cos(ang), sin(ang));
        float a = dot(q, ax), b = dot(q, vec2(-ax.y, ax.x));
        float L = 2.0 * clamp(tailSize, 0.0, 4.0);                         // tail length in scene units
        float r = length(q);
        float head = glow(r, 0.06 * cR, pix) * 3.0 + exp(-r / (0.35 * cR)) * 0.5 + exp(-r / (1.2 * cR)) * 0.1;
        float dustT = 0.0, ionT = 0.0;
        if (L > 0.0 && a > -cR) {
            float an = max(a, 0.0) / L;
            float bc = 0.32 * L * an * an;                                 // the dust tail bends to one side
            float w = 0.6 * cR + 0.42 * max(a, 0.0);                       // and fans out
            float across = (b - bc) / w;
            float prof = exp(-1.2 * across * across) * (across > 0.0 ? exp(-1.6 * across * across) : 1.0);   // sharper outer edge
            float streak = 0.86 + 0.28 * vnoise(vec2(across * 9.0 + sd, an * 1.2 + 3.0));   // fine streamers along the tail
            float along = smoothstep(-cR, cR, a) * (0.25 + 0.75 * exp(-max(a, 0.0) / (0.12 * L))) * exp(-max(a, 0.0) / (0.5 * L)) * (1.0 - smoothstep(0.7 * L, 1.1 * L, a));
            dustT = prof * streak * along * 1.0;
            vec2 ai = rot(ax, -0.17);                                      // ion tail about 10 degrees off, straight
            float aI = dot(q, ai), bI = dot(q, vec2(-ai.y, ai.x));
            float wI = 0.3 * cR + 0.05 * max(aI, 0.0);
            float knots = 0.6 + 0.8 * vnoise(vec2(aI / max(L, 1e-4) * 6.0 - clk * 0.05, sd + 5.0));
            float alongI = smoothstep(-cR, cR, aI) * exp(-max(aI, 0.0) / (0.7 * L)) * (1.0 - smoothstep(0.9 * L, 1.4 * L, aI));
            ionT = exp(-2.0 * (bI / wI) * (bI / wI)) * knots * alongI * 0.07;
        }
        vec3 cl = cometColor.rgb * (head + dustT) + vec3(0.5, 0.7, 1.0) * ionT;
        addLight(col, alpha, max(cl, 0.0) * cB * ext * (1.0 - 0.6 * dust));
    }

    // ----- moon: NASA texture on a sphere, lunar-Lambert light, relief from the slope map, earthshine;
    // it sets behind the horizon -----
    float mO = clamp(moonOpacity, 0.0, 1.0), mR = clamp(moonSize, 0.0, 2.0);
    if (mO > 0.0 && mR > 0.0) {
        vec2 mc = vec2(clamp(moonX, -10.0, 10.0), clamp(moonY, -10.0, 10.0));
        vec2 q = rot(p - mc, -radians(clamp(moonRotation, -180.0, 180.0))) / mR;
        float r = length(q);
        float ph = clamp(moonPhase, 0.0, 1.0);
        float lit = 0.5 - 0.5 * cos(TAU * ph);                               // illuminated fraction
        float pixR = pix / mR;
        // glow of the atmosphere around the bright moon (design)
        float gl = lit * 0.22 * exp(-max(r - 1.0, 0.0) / 1.2) + lit * 0.08 * exp(-max(r - 1.0, 0.0) / 5.0);
        if (r > 1.0) addLight(col, alpha, moonColor.rgb * vec3(0.85, 0.9, 1.0) * gl * mO * smoothstep(1.0 - pixR, 1.0 + pixR, r) * ext);
        if (r < 1.0 + pixR) {
            vec3 L = vec3(sin(TAU * ph), 0.0, -cos(TAU * ph));
            float alphaDeg = degrees(acos(clamp(L.z, -1.0, 1.0)));            // phase angle
            float Lw = clamp(1.0 - 0.019 * alphaDeg + 0.000242 * alphaDeg * alphaDeg - 0.00000146 * alphaDeg * alphaDeg * alphaDeg, 0.0, 1.0);
            float earthshine = 0.025 * (1.0 - lit);                            // design: visible on the crescent
            // the texture has no mipmaps: supersample the pixel when the map is shrunk (texels per pixel / 2 per axis)
            float zc = sqrt(max(1.0 - r * r, 0.0));
            float tpp = IMG_SIZE(moonColorImage).x * pixR / TAU / max(zc, 0.25);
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
                    vec2 sl = IMG_NORM_PIXEL(moonSlopeImage, uv).rg - 0.5;    // slopes east and north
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
            float edge = (1.0 - smoothstep(1.0 - pixR, 1.0 + pixR, r)) * mO * above;
            over(col, alpha, mcol * (0.6 + 0.4 * ext / max(above, 1e-4)), edge);
        }
    }

    // ----- aurora: ribbons across the sky. Each ribbon has a sharp lower edge along a curve that a slow warp field
    // folds into S-curves and curls (Aurora Twist); rays stand vertically on the edge, as field lines look from
    // the ground. Where the ribbon folds, it is seen edge-on and looks brighter. The spectrum lifts and brightens
    // the ribbons over the width (low tones left, high tones right); the folds move faster while the music swells. -----
    float auB = clamp(auroraBrightness, 0.0, 4.0), auH = clamp(auroraHeight, 0.0, 2.0);
    int nBands = int(clamp(floor(auroraCount + 0.5), 0.0, 6.0));
    if (auB > 0.0 && auH > 0.0 && nBands > 0) {
        float xn = clamp((p.x + halfExt.x) / max(2.0 * halfExt.x, 1e-6), 0.0, 1.0);
        float bf = xn * 15.0;
        float lsum = 0.0, wsum = 0.0;
        for (int b = 0; b < 16; b++) {                                       // Gaussian over neighbouring bands (sigma 1.5)
            float db = float(b) - bf;
            float w = exp(-0.5 * db * db / 2.25);
            lsum += w * IMG_NORM_PIXEL(stateImage, (vec2(float(b) + 1.0, 0.0) + 0.5) / IMG_SIZE(stateImage)).r;
            wsum += w;
        }
        float surge = IMG_NORM_PIXEL(stateImage, vec2(0.5) / IMG_SIZE(stateImage)).b;
        float lvl = clamp(lsum / max(wsum, 1e-6), 0.0, 1.5);
        if (!(lvl >= 0.0)) lvl = 0.0;
        if (!(surge >= 0.0 && surge < 1000.0)) surge = 0.0;
        float t = clk * 0.015 + surge * 0.5;
        float twist = clamp(auroraTwist, 0.0, 4.0);
        vec3 au = vec3(0.0);
        for (int k = 0; k < 6; k++) {
            if (k >= nBands) break;
            float fk = float(k);
            float sk = sd * 3.1 + fk * 17.3;
            float depth = 1.0 - 0.15 * fk;                                    // further ribbons lower and smaller
            vec2 q = vec2(p.x, p.y - hy) / depth;
            // the lower edge: a gentle meander across the width, then folded by the warp field
            vec2 w = auroraWarp(q, sk, t);
            vec2 qw = q + twist * 1.0 * w;
            // the ribbon swings across the sky in large arcs and S-curves (design: up to 1.1 scene units; larger humps read as hills)
            float baseY = 2.0 * clamp(auroraY, -2.0, 4.0) + 0.25 * fk + 1.1 * (vnoise(vec2(qw.x * 0.13 + sk, t * 0.1)) - 0.5)
                        + 0.5 * (vnoise(vec2(qw.x * 0.4 + sk + 9.0, t * 0.15)) - 0.5);
            float H = 2.0 * auH * (0.55 + 0.8 * lvl) * (0.7 + 0.6 * fbm3(vec2(qw.x * 0.6 + sk, 3.0)));
            float d = (qw.y - baseY) / max(H, 1e-4);
            if (d < -0.6 || d > 1.6) continue;
            // fold brightness: how much the warped along-coordinate is compressed on screen
            float e = 0.02;
            vec2 w2 = auroraWarp(q + vec2(e, 0.0), sk, t);
            float dux = 1.0 + twist * 1.0 * (w2.x - w.x) / e;
            float fold = clamp(1.0 / max(abs(dux), 0.2), 0.6, 3.0);
            // profile: sharp lower edge, a bright rim, rays fading upwards; a faint glow below the edge
            // where the curtain is seen edge-on (folds) its lower edge is sharp; where it faces us it is a soft glow
            float soft = clamp(0.12 / (fold * fold), 0.012, 0.25);
            float edge = smoothstep(-soft, 0.3 * soft, d);
            float prof = edge * (0.5 * exp(-50.0 * max(d, 0.0)) + exp(-3.5 * max(d, 0.0))) * (1.0 - smoothstep(0.4, 0.9, d))
                       + 0.12 * exp(-max(-d, 0.0) * 18.0) * (1.0 - edge);
            // rays: vertical streaks in screen space, finer the closer the ribbon (depth)
            float rx = p.x / depth / (1.0 + 0.35 * max(p.y - hy, 0.0));      // rays lean towards the zenith (perspective)
            float rays = 0.6 * vnoise(vec2(rx * 26.0 + t * 3.0, p.y * 0.6 + fk * 5.0)) + 0.4 * vnoise(vec2(rx * 77.0 - t * 5.0, p.y * 1.2 + fk * 7.0));
            float rr = 0.03 + 2.2 * pow(clamp(rays, 0.0, 1.0), 3.0);      // the light is carried by the rays, with dark gaps between them
            // the ribbon is not equally bright along its length
            float along = 0.08 + 0.92 * smoothstep(0.35, 0.72, fbm3(vec2(qw.x * 0.5 - t * 0.3, fk * 9.0 + sk)));   // bright stretches and gaps
            vec3 c = mix(auroraColor.rgb, auroraTopColor.rgb, smoothstep(0.2, 1.0, d));
            c = mix(c, vec3(1.0, 0.35, 0.65), (1.0 - smoothstep(-0.02, 0.05, d)) * clamp(lvl, 0.0, 1.0) * 0.7);   // N2 fringe
            float rim = 0.6 * edge * exp(-40.0 * max(d, 0.0));                // a continuous bright rim: the lower edge is the brightest part
            au += c * (prof * rr * along + rim * (0.35 + 0.65 * along)) * mix(1.0, fold, 0.75) * (1.0 - 0.15 * fk);
            // diffuse veil on both sides of the edge, no rays (one-sided glow reads as a backlit ridge)
            au += auroraColor.rgb * 0.035 * exp(-abs(d) * 7.0) * along;
        }
        addLight(col, alpha, max(au, 0.0) * 1.0 * auB * (0.45 + 1.1 * lvl) * above);
    }

    // ----- shooting stars: started by the analysis (pixels 20-27). Each crosses Shooting Star Size in its life, brightens
    // towards the end and goes out abruptly, with a short fading trail -----
    float ssL = clamp(shootingStarLife, 0.0, 5.0), ssS = clamp(shootingStarSize, 0.0, 2.0);
    if (ssL > 0.0 && ssS > 0.0) {
        vec3 ms = vec3(0.0);
        float wcore = 0.008 * ssS;                                           // design: width grows with the size
        for (int k = 0; k < 8; k++) {
            vec4 sl = IMG_NORM_PIXEL(stateImage, (vec2(20.0 + float(k), 0.0) + 0.5) / stS2);
            float age = now - sl.r;
            if (sl.r <= 0.0 || age < 0.0 || age > ssL) continue;
            float u = age / ssL;
            float da = radians(clamp(shootingStarDirection, 0.0, 360.0) + (sl.g - 0.5) * clamp(spread, 0.0, 360.0));
            vec2 dir = vec2(cos(da), sin(da));
            float path = 2.0 * ssS;
            vec2 mid = (vec2(sl.b, sl.a) * 2.0 - 1.0) * halfExt * 0.85;
            vec2 hp = mid + dir * path * (u - 0.5);
            vec2 q = p - hp;
            float a = -dot(q, dir), bb = dot(q, vec2(-dir.y, dir.x));
            float tl = path * 0.45 * min(1.0, u * 3.0);
            float trail = a >= 0.0 ? glow(bb, wcore * (1.0 - 0.6 * clamp(a / max(tl, 1e-4), 0.0, 1.0)), pix) * exp(-a / max(0.4 * tl, 1e-4)) * (1.0 - smoothstep(0.8 * tl, tl + 1e-4, a)) : 0.0;
            float hg = glow(length(q), wcore, pix) * 0.6;
            float lifeB = smoothstep(0.0, 0.08, u) * (0.5 + 0.9 * u) * (1.0 - smoothstep(0.94, 1.0, u));
            float sel = fract(sl.g * 7.31 + sl.b * 3.17);
            vec3 tint = sel < 0.3 ? vec3(1.0, 0.85, 0.45) : (sel < 0.5 ? vec3(0.6, 1.0, 0.6) : (sel < 0.75 ? vec3(0.8, 0.88, 1.0) : vec3(1.0, 0.55, 0.4)));
            vec3 c = shootingStarColor.rgb * mix(vec3(1.0), tint, 0.35);
            ms += c * (trail + hg) * lifeB * 1.6;
        }
        addLight(col, alpha, max(ms, 0.0) * ext);
    }

    // ----- heat lightning: a distant storm beyond the frame edge that Light Source points to. On every flash (pixel 19)
    // one of its cells lights up from inside, with 3 to 5 strokes within 0.2 s; the anvil veil and the air spread the
    // light into the sky, fading with the distance from the cell. Between flashes nothing is drawn -----
    float lgD = clamp(lightningDensity, 0.0, 10.0);
    vec4 fl = IMG_NORM_PIXEL(stateImage, (vec2(19.0, 0.0) + 0.5) / stS2);
    float fage = now - fl.r;
    if (lgD > 0.0 && fl.g > 0.0 && fl.r > 0.0 && fage >= 0.0 && fage < 0.8) {
        float fno = fl.b;
        float nStr = 3.0 + floor(hash11(fno * 3.7 + 0.3) * 3.0);
        float fi = 0.0;
        for (int s = 0; s < 5; s++) {
            if (float(s) >= nStr) break;
            float ts = s == 0 ? 0.0 : 0.02 + 0.18 * hash11(fno * 11.0 + float(s) * 1.7);
            float am = s == 0 ? 1.0 : 0.4 + 0.6 * hash11(fno * 5.0 + float(s) * 2.3);
            if (fage >= ts) fi += am * exp(-(fage - ts) / 0.06);         // design: the eye keeps each stroke about 60 ms
        }
        fi += 0.15 * exp(-fage / 0.15);                                       // afterglow of the cloud
        fi *= clamp(fl.g, 0.0, 4.0);
        float th = radians(clamp(lightSource, 0.0, 360.0));
        vec2 uL = vec2(cos(th), sin(th)), vL = vec2(-uL.y, uL.x);
        float aMax = halfExt.x * abs(uL.x) + halfExt.y * abs(uL.y);
        float e = aMax - dot(p, uL);                                          // distance from the storm edge
        float bp = dot(p, vL);
        float edgeHalf = halfExt.x * abs(uL.y) + halfExt.y * abs(uL.x);
        float csp = 2.0 / lgD;                                               // cell spacing: Density cells per output height of edge
        float nCells = max(floor(2.0 * edgeHalf / csp), 1.0);
        float ci = floor(hash11(fno * 5.3 + 1.7) * nCells);
        float cb = -edgeHalf + (ci + 0.2 + 0.6 * hash11(fno * 2.1 + 0.9)) * (2.0 * edgeHalf / nCells);
        float cw = 0.45 * min(csp, 1.4);
        float H = 0.45;                                                       // design: about a fifth of the output height
        vec2 cq = vec2(bp, e) + ci * 13.1 + sd;
        // cauliflower: round bulges at two scales (puffy noise: 1 - |2n - 1| turned into lumps), dark folds between them
        float puffL = 1.0 - abs(2.0 * fbm3(cq * 5.0) - 1.0);
        float puffS = 1.0 - abs(2.0 * fbm3(cq * 14.0 + 3.1) - 1.0);
        float puffs = 0.65 * puffL + 0.35 * puffS;
        // cloud body: an envelope that is wide at the base and widens again into a flat anvil at the top (reference
        // photos); puffy noise eats into every edge, so the outline is lumpy everywhere
        float y = e / H;
        float wy = cw * (0.85 - 0.15 * y + 1.3 * smoothstep(0.6, 0.95, y));   // tower narrows a little, then the anvil spreads
        float sideD = 1.0 - abs(bp - cb) / wy;
        float xr = (bp - cb) / (2.3 * cw);
        float topD = (1.0 - 0.15 * xr * xr - y) * 4.0;                      // flat, slightly domed top, thinner at its ends
        float dens = min(sideD, topD) + 0.45 * (puffs - 0.55);
        float inside = smoothstep(0.0, 0.12, dens);
        float shade = (0.25 + 0.75 * smoothstep(0.35, 0.85, puffs)) * (0.5 + 0.5 * smoothstep(0.0, 0.5, dens));   // lit lumps and thick parts bright, folds dark
        float cloud = inside * shade;
        vec2 fp = vec2(cb + (hash11(fno * 9.1) - 0.5) * 0.4 * cw, H * 0.35);
        float dist = length(vec2(bp, e) - fp);
        float lit = 0.4 + 0.6 * exp(-dist / 0.18);                            // the light scatters through the whole cloud
        vec3 core = mix(lightningColor.rgb, vec3(0.9, 0.95, 1.0), exp(-dist / 0.05));   // bluish-white near the stroke
        float veilN = fbm(vec2(bp, e) * 1.6 + vec2(sd, ci * 3.3) + 0.4 * vec2(fbm3(vec2(bp, e) * 3.0 + 7.0), fbm3(vec2(bp, e) * 3.0 + 19.0)));
        float veil = smoothstep(0.35, 0.7, veilN) * exp(-e / 0.9) * exp(-abs(bp - cb) / 1.2) * 0.5;   // anvil: a flat, billowy veil spreading from the storm
        float air = exp(-dist / 0.45) * 0.5 + exp(-e / 1.2) * exp(-abs(bp - cb) / 2.0) * 0.12;      // light scattered by the air
        vec3 lg = core * cloud * lit * 0.9 + lightningColor.rgb * (veil + air);
        // the lit cloud hides the stars behind it, but only where it is brighter than them: it never shows as a
        // dark silhouette (agreed: nothing visible between flashes)
        float cloudL = cloud * lit * 0.9 * fi * 1.2;
        col *= 1.0 - inside * clamp(cloudL / 0.08, 0.0, 1.0) * 0.95;
        addLight(col, alpha, max(lg, 0.0) * fi * 1.2);
    }

    col = max(col, 0.0);
    if (!(col.r >= 0.0 && col.g >= 0.0 && col.b >= 0.0)) col = vec3(0.0);
    if (!(alpha >= 0.0)) alpha = 0.0;
    if (backdropOn > 0.5) gl_FragColor = vec4(col, 1.0);
    else gl_FragColor = vec4(col, clamp(alpha, 0.0, 1.0));
}
