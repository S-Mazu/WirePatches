/*{
    "DESCRIPTION": "Unknown Pleasure - draws the stacked lines. Flow (Front to Back, Back to Front): every line is one moment, across each mountain lie the bands. Scrolling (Left to Right, Right to Left): every line is one band, across each mountain runs its history. The line is a Catmull-Rom curve through the values. stateImage = the analysis (two rows), histImage = the band history (7200 x 64, 60 columns per second; R = full level, G = accent-only level). Every line is a curtain from its baseline to its curve; walked from the nearest line to the farthest, the first curtain that reaches a pixel hides everything behind it (floating horizon).",
    "CREDIT": "Stefan Mazur - https://github.com/S-Mazu/WirePatches",
    "ISFVSN": "2",
    "CATEGORIES": ["Generator"],
    "INPUTS": [
        {"NAME": "stateImage", "TYPE": "image"},
        {"NAME": "histImage", "TYPE": "image"},
        {"NAME": "scale", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1000.0},
        {"NAME": "lineCount", "TYPE": "float", "DEFAULT": 48.0, "MIN": 1.0, "MAX": 64.0},
        {"NAME": "lineWidth", "TYPE": "float", "DEFAULT": 0.005, "MIN": 0.0, "MAX": 0.2},
        {"NAME": "lineJitter", "TYPE": "float", "DEFAULT": 0.003, "MIN": 0.0, "MAX": 0.2},
        {"NAME": "amplitude", "TYPE": "float", "DEFAULT": 0.3, "MIN": 0.0, "MAX": 4.0},
        {"NAME": "baseHill", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "timeAxis", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 3.0},
        {"NAME": "bandLayout", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "history", "TYPE": "float", "DEFAULT": 20.0, "MIN": 0.5, "MAX": 60.0},
        {"NAME": "backEdgeStutter", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 64.0},
        {"NAME": "mountainCount", "TYPE": "float", "DEFAULT": 1.0, "MIN": 1.0, "MAX": 32.0},
        {"NAME": "mountainSpacing", "TYPE": "float", "DEFAULT": 0.3, "MIN": -20.0, "MAX": 20.0},
        {"NAME": "mountainWidth", "TYPE": "float", "DEFAULT": 0.9, "MIN": 0.0, "MAX": 20.0},
        {"NAME": "mountainEdge", "TYPE": "float", "DEFAULT": 0.4, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "stackCount", "TYPE": "float", "DEFAULT": 1.0, "MIN": 1.0, "MAX": 8.0},
        {"NAME": "stackHeight", "TYPE": "float", "DEFAULT": 1.4, "MIN": 0.0, "MAX": 20.0},
        {"NAME": "stackSpacing", "TYPE": "float", "DEFAULT": 0.2, "MIN": 0.0, "MAX": 10.0},
        {"NAME": "stackTilt", "TYPE": "float", "DEFAULT": 0.0, "MIN": -180.0, "MAX": 180.0},
        {"NAME": "lineColor", "TYPE": "color", "DEFAULT": [1.0, 1.0, 1.0, 1.0]},
        {"NAME": "peakColor", "TYPE": "color", "DEFAULT": [1.0, 1.0, 1.0, 1.0]},
        {"NAME": "hueVariation", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 180.0},
        {"NAME": "backdropOn", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "backdropColor", "TYPE": "color", "DEFAULT": [0.0, 0.0, 0.0, 1.0]}
    ]
}*/

const float HIST_COLS = 7200.0;       // ring of the history: 120 s, twice the longest History
const float COLS_PER_S = 60.0;
const float MAX_AGE = 119.9;
const float MAX_BANDS = 64.0;
const float PX_HIST = 66.0;
// Perspective of a normal lens: 50 mm on full frame sees 27 degrees vertically. Camera distance in scene units,
// so that the visible height at the stack centre stays 2 (y +-1) at Scale 1.
const float CAM_D = 4.1653;           // 1 / tan(13.5 deg)
const int MAX_STEPS = 520;            // cheap line tests per pixel: all lines of 8 stacks x 64 lines, plus the fading one
// Full evaluations of a line per pixel. Only the nearest lines that reach a pixel need one; the cap keeps the GPU load
// bounded at extreme settings (huge Amplitude, all lines reaching every pixel), so the host never stalls. Lines beyond
// the cap count as hidden.
const int MAX_SHAPES = 128;
// Jitter: two octaves of smooth noise, coarse features about 10 px and fine ones about 4 px at 1080p and Scale 1, the
// fine octave at a quarter of the strength (a steeper, single fine octave looked too nervous on the swings)
const float JITTER_FREQ = 54.0;
const float PI = 3.14159265;

// shared by the helpers below, set once in main()
float nLines, amp, hist, bandSide, hill, nowS, exactCol, nowCol, mCount, mSpacing, mHalf, jitter, axis, taper;

float histCol(float band, float col) {        // shown level in one history column
    vec4 t = IMG_NORM_PIXEL(histImage, (vec2(mod(col, HIST_COLS), band) + 0.5) / IMG_SIZE(histImage));
    // Base Hill: 1 = the full level; 0 = minus the floor across all bands at that moment (spectral contrast), so only
    // what stands out rises and a steady tone stays up. One texel read gives both (unfiltered: read texel centres).
    float v = max(t.r - (1.0 - hill) * t.g, 0.0);
    return (v >= 0.0 && v < 10.0) ? v : 0.0;  // NaN guard
}

float histLevel(float band, float ageS) {     // level of a band ageS seconds ago, between two columns
    float pos = min(exactCol - clamp(ageS, 0.0, MAX_AGE) * COLS_PER_S, nowCol);
    float c0 = floor(pos);
    return mix(histCol(band, c0), histCol(band, c0 + 1.0), pos - c0);
}

float catmull(float p0, float p1, float p2, float p3, float t) {   // passes through p1 (t = 0) and p2 (t = 1)
    return 0.5 * (2.0 * p1 + (p2 - p0) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t * t
                  + (3.0 * (p1 - p2) + p3 - p0) * t * t * t);
}

float histCurve(float band, float ageS) {     // scrolling: smooth curve through the history columns
    float pos = min(exactCol - clamp(ageS, 0.0, MAX_AGE) * COLS_PER_S, nowCol);
    float c1 = floor(pos), t = pos - c1;
    return max(catmull(histCol(band, c1 - 1.0), histCol(band, c1), histCol(band, min(c1 + 1.0, nowCol)),
                       histCol(band, min(c1 + 2.0, nowCol)), t), 0.0);
}

float bandCurve(float bf, float ageS) {       // flow: smooth curve through the band values of one moment
    float b1 = floor(bf), t = bf - b1;
    float top = nLines - 1.0;
    return max(catmull(histLevel(max(b1 - 1.0, 0.0), ageS), histLevel(b1, ageS), histLevel(min(b1 + 1.0, top), ageS),
                       histLevel(min(b1 + 2.0, top), ageS), t), 0.0);
}

float hashA(float p) {                        // hash without sine (Dave Hoskins)
    p = fract(p * 0.1031);
    p *= p + 33.33;
    p *= p + p;
    return fract(p);
}

float noise1(float x, float seed) {           // smooth value noise, -1..1
    float i = floor(x), f = x - i;
    float a = hashA(i + seed * 157.31), b = hashA(i + 1.0 + seed * 157.31);
    return mix(a, b, f * f * (3.0 - 2.0 * f)) * 2.0 - 1.0;
}

vec3 hueShift(vec3 c, float deg) {            // rotate the hue around the grey axis (Rodrigues), keeps brightness
    float a = radians(deg);
    vec3 k = vec3(0.57735);
    float ca = cos(a);
    return c * ca + cross(k, c) * sin(a) + k * dot(k, c) * (1.0 - ca);
}

float tukey(float au) {                       // Mountain Edge: share of the mountain half used for its soft edge
    if (taper < 1e-3) return 1.0;
    return au < 1.0 - taper ? 1.0 : 0.5 + 0.5 * cos(PI * (au - 1.0 + taper) / taper);
}

// Shape of one line at world x - dx, x and x + dx (for the slope), in one pass: lv = level x envelope (before
// Amplitude), jit = jitter offset in scene units, env = envelope at x.
// flowAge >= 0, flow: the line shows that moment; across each mountain lie the bands, low to high from left to right,
// or mirrored with the low bands in the middle (Band Layout).
// flowAge < 0, scrolling: the line shows band `band`; across each mountain runs its history, the newest moment at the
// start side. holdS > 0: the history stands still and jumps on every holdS seconds (Back Edge Stutter).
void lineShape(float band, float x, float dx, float flowAge, float holdS, float seed,
               out vec3 lv, out vec3 jit, out float env) {
    vec3 sum = vec3(0.0), wsum = vec3(0.0), envs = vec3(0.0);
    bool scroll = flowAge < 0.0;
    float held = holdS > 0.0 ? nowS - floor(nowS / holdS) * holdS : 0.0;
    if (mHalf > 1e-4) {
        float ms = max(mSpacing, 1e-4);
        float c0 = 0.5 * (mCount - 1.0);
        float mA = mSpacing > 1e-4 ? clamp(ceil((x - dx - mHalf) / ms + c0), 0.0, mCount - 1.0) : 0.0;
        float mB = mSpacing > 1e-4 ? clamp(floor((x + dx + mHalf) / ms + c0), 0.0, mCount - 1.0) : 0.0;
        float mNear = clamp(floor(x / ms + c0 + 0.5), 0.0, mCount - 1.0);
        if (mSpacing > 1e-4) mA = max(mA, mNear - 1.0);                        // the 4 nearest mountains at most
        mB = min(mB, mA + 3.0);
        for (int j = 0; j < 4; j++) {         // every mountain within reach (up to 4), blended by its window: no seam
            float m = mA + float(j);
            if (m > mB + 0.5) break;
            vec3 u = (vec3(x - dx, x, x + dx) - (m - c0) * mSpacing) / mHalf;
            vec3 au = abs(u);
            vec3 win = vec3(au.x < 1.0 ? tukey(au.x) : 0.0, au.y < 1.0 ? tukey(au.y) : 0.0, au.z < 1.0 ? tukey(au.z) : 0.0);
            if (win.x + win.y + win.z <= 0.0) continue;
            vec3 lvl;
            if (scroll) {
                vec3 age = (axis < 2.5 ? 0.5 * (u + 1.0) : 0.5 * (1.0 - u)) * hist + held;
                lvl = vec3(histCurve(band, age.x), histCurve(band, age.y), histCurve(band, age.z));
            } else {
                vec3 pos = bandSide > 0.5 ? au : 0.5 * (u + 1.0);              // 0 = lowest band, 1 = highest
                vec3 bf = clamp(pos * (nLines - 1.0), 0.0, nLines - 1.0);
                lvl = vec3(bandCurve(bf.x, flowAge), bandCurve(bf.y, flowAge), bandCurve(bf.z, flowAge));
            }
            sum += win * lvl;
            wsum += win;
            envs = max(envs, win);
        }
    }
    lv = vec3(wsum.x > 1e-5 ? sum.x / wsum.x * envs.x : 0.0,
              wsum.y > 1e-5 ? sum.y / wsum.y * envs.y : 0.0,
              wsum.z > 1e-5 ? sum.z / wsum.z * envs.z : 0.0);
    env = envs.y;
    // jitter: fine trembling, never a perfectly straight line, the same along the whole line. Scrolling: it runs with
    // the time axis at the speed of the history; flow: it belongs to the line's moment and moves back with the line.
    jit = vec3(0.0);
    if (jitter > 0.0) {
        float drift = scroll ? (axis < 2.5 ? -1.0 : 1.0) * 2.0 * mHalf / hist * nowS : 0.0;
        vec3 c = (vec3(x - dx, x, x + dx) + drift) * JITTER_FREQ;
        jit = jitter * (vec3(noise1(c.x, seed), noise1(c.y, seed), noise1(c.z, seed))
                        + 0.25 * vec3(noise1(c.x * 2.5, seed + 7.0), noise1(c.y * 2.5, seed + 7.0), noise1(c.z * 2.5, seed + 7.0)))
              / 1.25;
    }
}

void main() {
    float safeScale = clamp(scale, 0.001, 1000.0);
    if (!(safeScale > 0.0)) safeScale = 1.0;
    float ppu = 0.5 * RENDERSIZE.y * safeScale;
    vec2 p = (gl_FragCoord.xy - 0.5 * RENDERSIZE) / ppu;

    // ----- controls, NaN-safe -----
    nLines = clamp(floor(lineCount + 0.5), 1.0, MAX_BANDS);  if (!(nLines >= 1.0)) nLines = 1.0;
    float w = clamp(lineWidth, 0.0, 0.2);                    if (!(w >= 0.0)) w = 0.005;
    jitter = clamp(lineJitter, 0.0, 0.2);                    if (!(jitter >= 0.0)) jitter = 0.0;
    amp = clamp(amplitude, 0.0, 4.0);                        if (!(amp >= 0.0)) amp = 0.3;
    hill = clamp(baseHill, 0.0, 1.0);                        if (!(hill >= 0.0)) hill = 1.0;
    axis = clamp(floor(timeAxis + 0.5), 0.0, 3.0);           if (!(axis >= 0.0)) axis = 0.0;
    bandSide = clamp(floor(bandLayout + 0.5), 0.0, 1.0);       if (!(bandSide >= 0.0)) bandSide = 0.0;
    hist = clamp(history, 0.5, 60.0);                        if (!(hist > 0.0)) hist = 20.0;
    float stutter = clamp(floor(backEdgeStutter + 0.5), 0.0, 64.0); if (!(stutter >= 0.0)) stutter = 0.0;
    mCount = clamp(floor(mountainCount + 0.5), 1.0, 32.0);   if (!(mCount >= 1.0)) mCount = 1.0;
    mHalf = 0.5 * clamp(mountainWidth, 0.0, 20.0);           if (!(mHalf >= 0.0)) mHalf = 0.45;
    // Mountain Spacing is the gap between neighbouring mountains, edge to edge: 0 = touching, negative = overlapping
    float mGap = clamp(mountainSpacing, -20.0, 20.0);         if (!(mGap >= -20.0)) mGap = 0.3;
    mSpacing = max(2.0 * mHalf + mGap, 0.0);                 // distance between the mountain centres
    taper = clamp(mountainEdge, 0.0, 1.0);                   if (!(taper >= 0.0)) taper = 0.4;
    float sCount = clamp(floor(stackCount + 0.5), 1.0, 8.0); if (!(sCount >= 1.0)) sCount = 1.0;
    float height = clamp(stackHeight, 0.0, 20.0);            if (!(height >= 0.0)) height = 1.4;
    float gap = clamp(stackSpacing, 0.0, 10.0);              if (!(gap >= 0.0)) gap = 0.2;
    float tilt = clamp(stackTilt, -180.0, 180.0);            if (!(tilt >= -180.0)) tilt = 0.0;
    float hueVar = clamp(hueVariation, 0.0, 180.0);          if (!(hueVar >= 0.0)) hueVar = 0.0;
    bool backdrop = backdropOn > 0.5;
    float sp = nLines > 1.5 ? height / (nLines - 1.0) : 0.0;  // Stack Height spreads the lines, whatever their count

    vec4 hp = IMG_NORM_PIXEL(stateImage, vec2(PX_HIST + 0.5, 0.5) / IMG_SIZE(stateImage));
    nowCol = hp.g;
    exactCol = hp.b;
    if (!(nowCol >= 0.0 && exactCol >= nowCol && exactCol < nowCol + 2.0)) { nowCol = 0.0; exactCol = 0.0; }
    nowS = exactCol / COLS_PER_S;

    // ----- time axis. Flow: every line is one moment; slot k counts the moments from the newest (age (k + f) x dt),
    // the slot sits at line position q = i + shift, from the front (Front to Back) or from the back (Back to Front).
    // Scrolling: every line is one band, low at the front -----
    bool flow = axis < 1.5;
    bool backToFront = axis > 0.5 && flow;
    float flowDt = hist / nLines;
    float flowT = nowS / flowDt;
    float flowF = flow ? fract(flowT) : 0.0;
    float flowId = floor(flowT);
    float shift = flow ? (backToFront ? -1.0 - flowF : flowF) : 0.0;
    float iMax = flow ? nLines : nLines - 1.0;               // flow: one more line, which fades out
    // Back Edge Stutter: the given number of lines at the back edge shows the moment at the edge of that zone, so their
    // content keeps changing while they move (the back edge is where lines leave, or appear in Back to Front)
    float edgeAge = (backToFront ? stutter : nLines - stutter) * flowDt;

    // ----- tilt: 0..90 the ground tilts back; beyond 90 the stack is seen from behind (order reversed).
    // Below 0 the mountains hang down like a landscape on a ceiling that tilts away above the viewer: the mirror
    // image of the standing view, so the near lines are at the top and hide the far ones below them. -----
    float aT = abs(tilt);
    bool behind = aT > 90.0;
    float phi = behind ? 180.0 - aT : aT;
    if (tilt < 0.0) p.y = -p.y;
    float hDir = 1.0;
    float sTilt = sin(radians(phi)), cTilt = cos(radians(phi));
    float order = behind ? -1.0 : 1.0;                       // depth = order x position: behind, the top line is near

    // ----- layout: positions of the lines on the ground, centred -----
    float stackDepth = (nLines - 1.0) * sp;
    float pitch = stackDepth + sp + gap;                     // Stack Spacing 0: the next stack goes on at line spacing
    float total = sCount * stackDepth + (sCount - 1.0) * (sp + gap);
    float aMax = amp * 1.5 + jitter;
    float yShift = -0.25 * amp * hDir;                       // centre the block with its mountains in the frame
    float ys = p.y - yShift;

    // range of depths that can reach this pixel: closed form for standing mountains (baseline and top rise with
    // depth towards the horizon D cos / sin); otherwise all lines are tested
    float margin = w + 2.0 / ppu;
    float eLo = -1e6, eHi = 1e6;
    if (hDir > 0.0 && cTilt > 0.01 && CAM_D * cTilt - aMax * sTilt > 0.0) {
        float y1 = ys - margin, y2 = ys + margin;
        float den1 = CAM_D * cTilt - y1 * sTilt;             // <= 0: the pixel is above every top
        float den2 = CAM_D * cTilt - y2 * sTilt;             // <= 0: every baseline lies below the pixel
        eLo = den1 > 1e-5 ? CAM_D * (y1 - aMax) / den1 : 1e6;
        eHi = den2 > 1e-5 ? CAM_D * y2 / den2 : 1e6;
    }
    // the same range as line positions (depth = order x position)
    float posLo = order > 0.0 ? eLo : -eHi;
    float posHi = order > 0.0 ? eHi : -eLo;

    vec3 outC = vec3(0.0);
    float outA = 0.0, trans = 1.0;
    int steps = 0, shapes = 0;
    for (int sj = 0; sj < 8; sj++) {
        if (float(sj) >= sCount || trans < 0.002 || steps >= MAX_STEPS) break;
        float s = order > 0.0 ? float(sj) : sCount - 1.0 - float(sj);   // nearest stack first
        float base0 = s * pitch - 0.5 * total;               // position of line 0 of this stack
        float iA = clamp(floor((posLo - base0) / max(sp, 1e-5) - shift) - 1.0, 0.0, iMax);
        float iB = clamp(ceil((posHi - base0) / max(sp, 1e-5) - shift) + 1.0, 0.0, iMax);
        if (sp <= 1e-5) { iA = 0.0; iB = iMax; }
        for (int ij = 0; ij < 66; ij++) {
            float i = order > 0.0 ? iA + float(ij) : iB - float(ij);    // nearest line first
            if (i > iB + 0.5 || i < iA - 0.5 || trans < 0.002 || steps >= MAX_STEPS) break;
            steps++;
            float q = i + shift;                             // line position from the front of the stack
            float e = order * (base0 + q * sp);
            float z = e * sTilt;
            if (CAM_D + z < 0.05 * CAM_D) continue;          // behind the camera
            float k = CAM_D / (CAM_D + z);
            float yBase = k * e * cTilt;
            float yTop = k * (e * cTilt + hDir * aMax);
            float wk = 0.5 * w * k + 1.0 / ppu;              // half the stroke plus anti-aliasing, in scene units
            if (ys < min(yBase, yTop) - wk - k * jitter || ys > max(yBase, yTop) + wk + k * jitter) continue;
            // the line: band (history modes) or moment (flow), its opacity and the stutter
            float slot = backToFront ? nLines - i : i;       // flow: moments from the newest
            float alpha = 1.0;
            if (flow && nLines > 1.5) {
                if (slot < 0.5) alpha = flowF;                           // the newest fades in
                if (slot > nLines - 0.5) alpha = 1.0 - flowF;            // the oldest fades out
            }
            if (alpha <= 0.001) continue;
            float flowAge = -1.0, hold = 0.0;
            if (flow) {
                flowAge = (slot + flowF) * flowDt;
                bool stut = stutter > 0.5 && (backToFront ? slot < stutter - 0.5 : slot > nLines - stutter - 0.5);
                if (stut) flowAge = edgeAge;
            } else if (stutter > 0.5 && i > nLines - stutter - 0.5) {
                hold = flowDt;                               // scrolling: the top lines' history stands still, then jumps
            }
            float id = flow ? flowId - slot + s * 977.0 : s * 64.0 + i;   // stable per moment, or per band
            if (shapes >= MAX_SHAPES) { trans = 0.0; break; }
            shapes++;
            float x = p.x / k;
            float dx = 1.0 / ppu;
            vec3 lv, jt; float env;
            lineShape(i, x, dx / k, flowAge, hold, id, lv, jt, env);
            float yc = k * (e * cTilt + hDir * (amp * lv.y + jt.y));
            bool inside = ys >= yBase && ys <= yc;
            // distance to the curve, corrected for its slope (screen slope; samples are one pixel apart on screen)
            float slope = k * (amp * (lv.z - lv.x) + jt.z - jt.x) / (2.0 * dx);
            float slopeLen = sqrt(1.0 + slope * slope);
            if (!inside && abs(ys - yc) > wk * slopeLen) continue;      // far from the stroke, at any steepness
            float dist = abs(ys - yc) / slopeLen;
            // thin lines: drawn at least one pixel wide, dimmer by their true width (no flicker at small Scale)
            float wPx = w * k * ppu;
            float cov = clamp(0.5 * max(wPx, 1.0) - dist * ppu + 0.5, 0.0, 1.0) * clamp(wPx, 0.0, 1.0);
            if (!inside && cov <= 0.0) continue;
            // colour: shifts to Peak Color with the swing, then the per-line hue turn (white stays white)
            vec3 lc = mix(lineColor.rgb, peakColor.rgb, clamp(lv.y, 0.0, 1.0));
            lc = clamp(hueShift(lc, (hashA(id * 7.13 + 1.7) * 2.0 - 1.0) * hueVar), 0.0, 1.0);
            vec3 fillC = backdrop ? backdropColor.rgb : vec3(0.0);
            float fillA = backdrop ? 1.0 : 0.0;
            vec3 c; float a, occ;
            if (inside) {                                    // the curtain: stroke over its fill, hides all behind
                c = mix(fillC * fillA, lc, cov);
                a = mix(fillA, 1.0, cov);
                occ = 1.0;
            } else {                                         // anti-aliased rim of the stroke only
                c = lc * cov;
                a = cov;
                occ = cov;
            }
            outC += trans * alpha * c;
            outA += trans * alpha * a;
            trans *= 1.0 - alpha * occ;
        }
    }
    if (backdrop) { outC += trans * backdropColor.rgb; outA += trans; }
    outA = clamp(outA, 0.0, 1.0);
    if (!(outA >= 0.0)) { outA = 0.0; outC = vec3(0.0); }
    gl_FragColor = vec4(clamp(outC, 0.0, 1.0), outA);   // premultiplied, as Arena's Alpha blend expects
}
