/*{
  "DESCRIPTION": "Droste Spiral - the clip below winds into itself: its edge never closes but runs on as a spiral into the next, smaller copy of the same clip, endlessly inwards and outwards. Scale sizes the spiral relative to the output height. Spiral: Spiral Rotation (turns the whole spiral, counter-clockwise), Spiral Zoom (flies into the spiral; 1 = exactly one picture deeper and identical to 0, so it loops seamlessly), Spiral Reverse (winds the other way), Arm Count (1 or 2 arms of the seam; with Copy Count 2, two arms lie exactly opposite each other). Picture: Picture Shape (Rectangle = the whole clip, Round = a circle as large as the shorter side of the clip), Border Width (black bar along the seam, 0 = none). Copy: Copy Size (size of the next picture relative to the one before), Copy X and Copy Y (the point of the clip the spiral vanishes into; 0 = centre, -1 and 1 = edges), Copy Rotation (tilt of the next picture inside the one before), Copy Count (pictures per turn). Nothing moves by itself: animate Spiral Rotation and Spiral Zoom in Arena. Shader: Resource/DrosteSpiral.fs.",
  "CREDIT": "Stefan Mazur - https://github.com/S-Mazu/WirePatches",
  "ISFVSN": "2",
  "CATEGORIES": [
    "Effect"
  ],
  "INPUTS": [
    { "NAME": "inputImage", "TYPE": "image" },
    { "NAME": "scale", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 10.0 },
    { "NAME": "spiralRotation", "TYPE": "float", "DEFAULT": 0.0, "MIN": -180.0, "MAX": 180.0 },
    { "NAME": "spiralZoom", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "spiralReverse", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "armCount", "TYPE": "float", "DEFAULT": 1.0, "MIN": 1.0, "MAX": 2.0 },
    { "NAME": "pictureShape", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "borderWidth", "TYPE": "float", "DEFAULT": 0.04, "MIN": 0.0, "MAX": 0.5 },
    { "NAME": "copySize", "TYPE": "float", "DEFAULT": 0.5, "MIN": 0.05, "MAX": 0.9 },
    { "NAME": "copyX", "TYPE": "float", "DEFAULT": 0.3, "MIN": -1.0, "MAX": 1.0 },
    { "NAME": "copyY", "TYPE": "float", "DEFAULT": 0.0, "MIN": -1.0, "MAX": 1.0 },
    { "NAME": "copyRotation", "TYPE": "float", "DEFAULT": 0.0, "MIN": -180.0, "MAX": 180.0 },
    { "NAME": "copyCount", "TYPE": "float", "DEFAULT": 1.0, "MIN": 1.0, "MAX": 8.0 }
  ],
  "PASSES": [
    { "TARGET": "half1", "WIDTH": "max($WIDTH/2.0,1.0)", "HEIGHT": "max($HEIGHT/2.0,1.0)" },
    { "TARGET": "half2", "WIDTH": "max($WIDTH/4.0,1.0)", "HEIGHT": "max($HEIGHT/4.0,1.0)" },
    { "TARGET": "half3", "WIDTH": "max($WIDTH/8.0,1.0)", "HEIGHT": "max($HEIGHT/8.0,1.0)" },
    { "TARGET": "half4", "WIDTH": "max($WIDTH/16.0,1.0)", "HEIGHT": "max($HEIGHT/16.0,1.0)" },
    { "TARGET": "half5", "WIDTH": "max($WIDTH/32.0,1.0)", "HEIGHT": "max($HEIGHT/32.0,1.0)" },
    { "TARGET": "half6", "WIDTH": "max($WIDTH/64.0,1.0)", "HEIGHT": "max($HEIGHT/64.0,1.0)" },
    { "TARGET": "half7", "WIDTH": "max($WIDTH/128.0,1.0)", "HEIGHT": "max($HEIGHT/128.0,1.0)" },
    {}
  ]
}*/

// The bending follows B. de Smit and H. W. Lenstra, "The Mathematical Structure of Escher's Print Gallery",
// Notices of the AMS 50 (2003): a picture that contains itself is raised to a complex power, so that one turn
// around the centre ends one copy deeper (two copies with Arm Count 2). That is why the edge of the picture can never
// close. Never allow more than 2 arms: 3 and 4 arms can form pinwheels that look like forbidden symbols.

const int LEVELS = 7;               // halved copies of the clip (half1 .. half7), read where the spiral shrinks it
const int MAX_STEPS = 80;           // 65 are needed at the worst slider settings on an 8:1 surface
const float TAU = 6.28318530718;

float safe(float x, float lo, float hi, float def) { return (x == x) ? clamp(x, lo, hi) : def; }
vec2 cmul(vec2 a, vec2 b) { return vec2(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x); }

void main() {
    vec2 uv = isf_FragNormCoord;

    // ---------- halve the clip, pass by pass (Wire delivers premultiplied colours, so transparent parts do not bleed) ----------
    if (PASSINDEX < LEVELS) {
        vec2 o = 0.25 / max(RENDERSIZE, vec2(1.0));
        vec4 sum = vec4(0.0);
        for (int i = 0; i < 4; i++) {
            vec2 t = uv + o * vec2((i == 1 || i == 3) ? 1.0 : -1.0, i > 1 ? 1.0 : -1.0);
            vec4 c;
            if (PASSINDEX == 0) c = IMG_NORM_PIXEL(inputImage, t);
            else if (PASSINDEX == 1) c = IMG_NORM_PIXEL(half1, t);
            else if (PASSINDEX == 2) c = IMG_NORM_PIXEL(half2, t);
            else if (PASSINDEX == 3) c = IMG_NORM_PIXEL(half3, t);
            else if (PASSINDEX == 4) c = IMG_NORM_PIXEL(half4, t);
            else if (PASSINDEX == 5) c = IMG_NORM_PIXEL(half5, t);
            else c = IMG_NORM_PIXEL(half6, t);
            sum += c * 0.25;
        }
        gl_FragColor = sum;
        return;
    }

    // ---------- controls ----------
    vec2 res = max(RENDERSIZE, vec2(1.0));
    vec2 clip = IMG_SIZE(inputImage);
    if (!(clip.x >= 1.0 && clip.y >= 1.0)) clip = res;
    float safeScale = clamp(safe(scale, 0.0, 1000.0, 1.0), 0.001, 1000.0);
    float turn = radians(safe(spiralRotation, -1e5, 1e5, 0.0));
    float zoom = fract(safe(spiralZoom, -1e5, 1e5, 0.0));
    float wind = safe(spiralReverse, 0.0, 1.0, 0.0) > 0.5 ? 1.0 : -1.0;
    float arms = floor(safe(armCount, 1.0, 2.0, 1.0) + 0.5);
    bool isRound = safe(pictureShape, 0.0, 1.0, 0.0) > 0.5;
    float border = safe(borderWidth, 0.0, 10.0, 0.0);
    float size = safe(copySize, 0.05, 0.9, 0.5);
    float tilt = radians(safe(copyRotation, -180.0, 180.0, 0.0));
    float count = floor(safe(copyCount, 1.0, 8.0, 1.0) + 0.5);
    vec2 at = vec2(safe(copyX, -1.0, 1.0, 0.0), safe(copyY, -1.0, 1.0, 0.0));

    // ---------- the picture in scene units: height is the reference, y -1..1 ----------
    vec2 ext = vec2(clip.x / clip.y, 1.0);
    float rad = min(ext.x, ext.y);
    vec2 eye;                                           // the point of the picture the spiral vanishes into, kept inside the edge
    float reach;                                        // distance from there to the farthest point of the picture
    if (isRound) {
        eye = at * rad * 0.98 / max(length(at), 1.0);
        reach = rad + length(eye);
    } else {
        eye = clamp(at, -0.98, 0.98) * ext;
        reach = length(ext + abs(eye));
    }

    // between the edge of a picture and the next copy there is (1 - size) x the distance from the eye to the edge;
    // the bar takes at most 80 % of it at the narrowest place, so it never covers a whole side
    float gap = isRound ? rad - length(eye) : min(ext.x - abs(eye.x), ext.y - abs(eye.y));
    border = min(border, 0.8 * (1.0 - size) * gap);

    // ---------- bend: from the output into the endlessly nested picture ----------
    vec2 p = (uv - 0.5) * vec2(res.x / res.y, 1.0) * 2.0 / safeScale;
    float px = 2.0 / (res.y * safeScale);
    float r = max(length(p), px * 0.01);
    float ang = length(p) > 0.0 ? atan(p.y, p.x) : 0.0;
    vec2 lz = vec2(log(r), ang - turn);
    vec2 period = vec2(-log(size), -tilt);              // from one picture to the next: shrink and tilt, as a logarithm
    vec2 beta = vec2(count, 0.0) + arms * wind * vec2(period.y, -period.x) / TAU;
    vec2 lq = cmul(beta, lz) - period * zoom - vec2(0.0, atan(beta.y, beta.x));
    float stretch = length(beta) / r * px;              // one output pixel, relative to the distance from the eye

    // ---------- the innermost picture that contains this point, and the one behind its edge ----------
    vec2 uvA = vec2(0.5), uvB = vec2(0.5);
    float footA = 0.0, footB = 0.0, weightA = 0.0, weightB = 0.0, barA = 0.0, barB = 0.0;
    float coarse = 0.0;
    int hits = 0;
    float k = floor((log(reach) - lq.x) / period.x);
    for (int i = 0; i < MAX_STEPS; i++) {
        vec2 e = lq + (k - float(i)) * period;
        float dist = exp(e.x);
        vec2 q = dist * vec2(cos(e.y), sin(e.y)) + eye;
        float d = isRound ? rad - length(q) : min(ext.x - abs(q.x), ext.y - abs(q.y));
        if (d < 0.0) continue;
        float foot = max(dist * stretch, 1e-7);         // one output pixel in this picture; the same in every direction
        float bar = clamp((min(d + 0.5 * foot, border) - max(d - 0.5 * foot, 0.0)) / foot, 0.0, 1.0);
        vec2 t = q / (2.0 * ext) + 0.5;
        if (hits == 0) {
            uvA = t; footA = foot; barA = bar;
            weightA = clamp(d / foot, 0.0, 1.0);        // soft over one pixel at the seam
            coarse = smoothstep(0.35, 1.0, foot / rad);
            hits = 1;
            if (weightA >= 1.0) break;
        } else {
            uvB = t; footB = foot; barB = bar;
            weightB = 1.0 - weightA;
            break;
        }
    }

    // ---------- read the clip, at the level that matches how much it is shrunk here ----------
    vec4 col = vec4(0.0);
    for (int i = 0; i < 4; i++) {
        bool second = i > 1;
        bool upper = (i == 1 || i == 3);
        vec2 t = second ? uvB : uvA;
        float weight = second ? weightB : weightA;
        float bar = second ? barB : barA;
        float lod = clamp(log2(max((second ? footB : footA) * 0.5 * clip.y, 1.0)), 0.0, float(LEVELS));
        int level = int(floor(lod)) + (upper ? 1 : 0);
        float part = upper ? fract(lod) : 1.0 - fract(lod);
        if (weight * part <= 0.0) continue;
        vec4 c;
        if (level <= 0) c = IMG_NORM_PIXEL(inputImage, t);
        else if (level == 1) c = IMG_NORM_PIXEL(half1, t);
        else if (level == 2) c = IMG_NORM_PIXEL(half2, t);
        else if (level == 3) c = IMG_NORM_PIXEL(half3, t);
        else if (level == 4) c = IMG_NORM_PIXEL(half4, t);
        else if (level == 5) c = IMG_NORM_PIXEL(half5, t);
        else if (level == 6) c = IMG_NORM_PIXEL(half6, t);
        else c = IMG_NORM_PIXEL(half7, t);
        col += mix(c, vec4(0.0, 0.0, 0.0, 1.0), bar) * weight * part;
    }

    // ---------- at the very centre whole pictures are smaller than a pixel: their mean colour ----------
    if (coarse > 0.0) {
        vec4 mean = vec4(0.0);
        for (int i = 0; i < 16; i++) {
            vec2 g = (vec2(mod(float(i), 4.0), floor(float(i) / 4.0)) + 0.5) / 4.0;
            if (isRound) g = 0.5 + (g - 0.5) * 0.85 * rad / ext;
            mean += IMG_NORM_PIXEL(half7, g) / 16.0;
        }
        vec2 inner = max(1.0 - border / (isRound ? vec2(rad) : ext), vec2(0.0));
        col = mix(col, mix(vec4(0.0, 0.0, 0.0, 1.0), mean, inner.x * inner.y), coarse);
    }

    gl_FragColor = clamp(col, 0.0, 1.0);                // premultiplied
}
