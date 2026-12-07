/*{
    "DESCRIPTION": "Stud Mosaic - a brick mosaic of 1x1 pieces on a baseplate, laid in square blocks of Cell Count x Cell Count studs. Random Blocks are filled at random; every other block is built by one entry of a library: either a rule that groups the cells by the block's symmetry and fills each group alike, or a motif family (gradient side to side or corner to corner; squares, circles or diamonds inwards; disc; ring; quarter circles from the corners; half circles from the edges; diagonal split; plus cross; frame; stripes; checker; dots) with its own structure parameters. Each block takes two or three colors; gradients run along neighbouring colors of the band (Color 1, 2, 3, ...). Every design has a mirror axis. stateImage holds which design each cell shows (from StudMosaicState.fs); without it every block shows its first design. Follows the surface model: height is the reference, the grid is anchored at the bottom left edge.",
    "CREDIT": "Stefan Mazur - https://github.com/S-Mazu/WirePatches",
    "ISFVSN": "2",
    "CATEGORIES": ["Generator"],
    "INPUTS": [
        {"NAME": "scale", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 10.0},
        {"NAME": "cellCount", "TYPE": "float", "DEFAULT": 6.0, "MIN": 5.0, "MAX": 10.0},
        {"NAME": "randomBlocks", "TYPE": "float", "DEFAULT": 0.1, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "seed", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 999.0},
        {"NAME": "colorCount", "TYPE": "float", "DEFAULT": 4.0, "MIN": 1.0, "MAX": 12.0},
        {"NAME": "color1", "TYPE": "color", "DEFAULT": [0.04, 0.06, 0.16, 1.0]},
        {"NAME": "color2", "TYPE": "color", "DEFAULT": [0.05, 0.25, 0.75, 1.0]},
        {"NAME": "color3", "TYPE": "color", "DEFAULT": [0.40, 0.62, 0.95, 1.0]},
        {"NAME": "color4", "TYPE": "color", "DEFAULT": [0.80, 0.92, 0.96, 1.0]},
        {"NAME": "color5", "TYPE": "color", "DEFAULT": [0.98, 0.62, 0.18, 1.0]},
        {"NAME": "color6", "TYPE": "color", "DEFAULT": [0.18, 0.42, 0.86, 1.0]},
        {"NAME": "color7", "TYPE": "color", "DEFAULT": [0.20, 0.16, 0.45, 1.0]},
        {"NAME": "color8", "TYPE": "color", "DEFAULT": [0.95, 0.96, 0.97, 1.0]},
        {"NAME": "color9", "TYPE": "color", "DEFAULT": [0.10, 0.55, 0.62, 1.0]},
        {"NAME": "color10", "TYPE": "color", "DEFAULT": [0.58, 0.80, 0.98, 1.0]},
        {"NAME": "color11", "TYPE": "color", "DEFAULT": [0.36, 0.45, 0.58, 1.0]},
        {"NAME": "color12", "TYPE": "color", "DEFAULT": [0.98, 0.82, 0.55, 1.0]},
        {"NAME": "lightSource", "TYPE": "float", "DEFAULT": 135.0, "MIN": 0.0, "MAX": 360.0},
        {"NAME": "backdropOn", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "backdropColor", "TYPE": "color", "DEFAULT": [0.80, 0.85, 0.90, 1.0]},
        {"NAME": "squaresOn", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "circlesOn", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "halfCirclesOn", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "quarterCirclesOn", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "trianglesOn", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "openStudsOn", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "stateImage", "TYPE": "image"}
    ]
}*/

// Pieces as in a real brick mosaic: one 1x1 piece per stud, in world orientation.
// Shapes: 0 empty (the stud of the baseplate shows), 1 square tile, 2 round tile, 3 half round tile (D shape),
// 4 quarter round tile (radius = one cell), 5 triangle tile (half of the cell, split corner to corner).
// Orientation k (0..3) turns the base shape counter-clockwise in 90 degree steps.
//   D shape: k = direction of the round side (0 right, 1 up, 2 left, 3 down).
//   Quarter and triangle: k = the corner the piece grows from (0 bottom left, 1 bottom right, 2 top right, 3 top left).

#define SIG 0.73            // marks a valid state texture (StudMosaicState.fs)
#define TILE 10.0           // state pixels per block side (largest Cell Count)
#define ST_BX 128.0         // blocks kept in the state, per row; further blocks repeat these states
#define ST_BY 71.0          // block rows kept in the state
#define GAP 0.08            // joint between two pieces, in cells
#define CORNER 0.06         // corner radius of square tiles
#define STUD_R 0.30         // stud radius (4.8 mm on an 8 mm pitch)
#define BEVEL 0.07          // width of the lit edge of a piece
#define SHADOW 0.035        // how far a piece casts its shadow onto the baseplate (stays inside its own cell)
#define SQ2 1.41421356

float hash3(vec3 p) {
    p = fract(p * vec3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.x + p.y) * p.z);
}

// NaN-safe clamp
float sf(float x, float lo, float hi, float def) {
    return (x >= lo || x < lo) ? clamp(x, lo, hi) : def;
}

float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash3(vec3(i, 5.1)), b = hash3(vec3(i + vec2(1.0, 0.0), 5.1));
    float c = hash3(vec3(i + vec2(0.0, 1.0), 5.1)), d = hash3(vec3(i + vec2(1.0, 1.0), 5.1));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

vec3 pal(float i) {
    if (i < 0.5) return color1.rgb;
    if (i < 1.5) return color2.rgb;
    if (i < 2.5) return color3.rgb;
    if (i < 3.5) return color4.rgb;
    if (i < 4.5) return color5.rgb;
    if (i < 5.5) return color6.rgb;
    if (i < 6.5) return color7.rgb;
    if (i < 7.5) return color8.rgb;
    if (i < 8.5) return color9.rgb;
    if (i < 9.5) return color10.rgb;
    if (i < 10.5) return color11.rgb;
    return color12.rgb;
}

float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }

// ---------------------------------------------------------------------------------------------------------------
// Block design. Everything about a block follows from (block, generation, Seed).
// A block is either filled at random (Random Blocks) or built by one entry of the library:
//   0       rule: the cells are grouped by the block's symmetry, every group is filled alike
//   1 - 15  motif families, each with its own structure parameters
// Every design has at least one mirror axis.

struct Block {
    vec3 key;
    float rnd;        // 1 = filled completely at random
    float cA;         // background color
    float cB;         // figure color
    float cC;         // accent color, only used when hasAcc = 1
    float hasAcc;
    float cL;         // the lightest color other than the background (dots sprinkled over a background)
    float fam;        // library entry
    vec4 p;           // structure parameters of the entry (0..1)
    vec4 q;
};

float hb(Block b, float s) { return hash3(b.key + vec3(0.0, 0.0, s)); }

float pickOther(float h, float avoid, float C) {
    float i = floor(h * C);
    if (C > 1.5 && abs(i - avoid) < 0.5) i = mod(i + 1.0, C);
    return i;
}

Block makeBlock(vec2 blk, float gen, float sd, float N, float C, float rndShare) {
    Block b;
    b.key = vec3(blk + vec2(gen * 17.31, gen * 5.77), sd + gen * 0.131);
    b.rnd = hb(b, 1.0) < rndShare ? 1.0 : 0.0;

    // colors: most blocks share a ground color, so the blocks run into each other. The ground is one of the two
    // colors nearest to the middle brightness of the palette; a slow field over the blocks switches between them.
    // A few blocks take another color as their background. The figure takes the color that stands out most
    // from the background, the accent is a third color.
    float lo = 10.0, hi = -10.0;
    for (int i = 0; i < 12; i++) {
        if (float(i) < C) { float l = luma(pal(float(i))); lo = min(lo, l); hi = max(hi, l); }
    }
    float mid = 0.5 * (lo + hi);
    float g1 = 0.0, g2 = 0.0, d1 = 1e9, d2 = 1e9;
    for (int i = 0; i < 12; i++) {
        if (float(i) < C) {
            float d = abs(luma(pal(float(i))) - mid);
            if (d < d1) { d2 = d1; g2 = g1; d1 = d; g1 = float(i); }
            else if (d < d2) { d2 = d; g2 = float(i); }
        }
    }
    if (C < 1.5) g2 = g1;
    float z = vnoise(blk * 0.13 + vec2(sd * 1.37, sd * 0.71));
    b.cA = z < 0.5 ? g1 : g2;
    if (C > 2.5 && hb(b, 2.0) < 0.15) b.cA = pickOther(hb(b, 3.0), b.cA, C);
    float lA = luma(pal(b.cA));
    float best = -1.0;
    b.cB = b.cA;
    for (int i = 0; i < 3; i++) {
        float c = pickOther(hb(b, 6.0 + float(i)), b.cA, C);
        float e = abs(luma(pal(c)) - lA);
        if (e > best) { best = e; b.cB = c; }
    }
    b.cC = b.cB;
    b.hasAcc = 0.0;
    if (C > 2.5) {
        float st = floor(hb(b, 10.0) * C);
        for (int i = 0; i < 12; i++) {
            float c = mod(st + float(i), C);
            if (abs(c - b.cA) > 0.5 && abs(c - b.cB) > 0.5) { b.cC = c; b.hasAcc = 1.0; break; }
        }
    }
    b.cL = b.cB;
    best = -1.0;
    for (int i = 0; i < 12; i++) {
        if (float(i) < C && abs(float(i) - b.cA) > 0.5) { float l = luma(pal(float(i))); if (l > best) { best = l; b.cL = float(i); } }
    }

    // library entry: the rule, or one of 15 motif families
    float f = hb(b, 12.0);
    b.fam = f < 0.16 ? 0.0 : min(1.0 + floor((f - 0.16) / 0.84 * 15.0), 15.0);
    if (C < 2.5 && b.fam > 0.5 && b.fam < 2.5) b.fam = b.fam < 1.5 ? 13.0 : 10.0;   // gradients need three colors
    b.p = vec4(hb(b, 20.0), hb(b, 21.0), hb(b, 22.0), hb(b, 23.0));
    b.q = vec4(hb(b, 24.0), hb(b, 25.0), hb(b, 26.0), hb(b, 27.0));
    return b;
}

// ---------------------------------------------------------------------------------------------------------------
// Orientation of a piece after mirroring it (x -> -x, y -> -y) or swapping x and y (see the shape list above)

float mirX(float s, float k) {
    if (abs(s - 3.0) < 0.5) return (abs(k - 1.0) < 0.5 || abs(k - 3.0) < 0.5) ? k : 2.0 - k;
    if (s > 3.5) return k < 0.5 ? 1.0 : k < 1.5 ? 0.0 : k < 2.5 ? 3.0 : 2.0;
    return k;
}

float mirY(float s, float k) {
    if (abs(s - 3.0) < 0.5) return abs(k - 1.0) < 0.5 ? 3.0 : abs(k - 3.0) < 0.5 ? 1.0 : k;
    if (s > 3.5) return 3.0 - k;
    return k;
}

float swapXY(float s, float k) {
    if (abs(s - 3.0) < 0.5) return k < 0.5 ? 1.0 : k < 1.5 ? 0.0 : k < 2.5 ? 3.0 : 2.0;
    if (s > 3.5) return abs(k - 1.0) < 0.5 ? 3.0 : abs(k - 3.0) < 0.5 ? 1.0 : k;
    return k;
}

// a piece laid out for the upper right quadrant of the block, mirrored into the quadrant of the cell
float toQuadrant(float s, float k, vec2 ci) {
    if (ci.x < 0.0) k = mirX(s, k);
    if (ci.y < 0.0) k = mirY(s, k);
    return k;
}

// the piece where a figure ends: n, e, s, w = 1 where the figure goes on to that side
vec2 rounded(float n, float e, float s, float w) {
    float cnt = n + e + s + w;
    if (cnt < 0.5) return vec2(2.0, 0.0);                                    // alone: round tile
    if (cnt < 1.5) return vec2(3.0, w > 0.5 ? 0.0 : s > 0.5 ? 1.0 : e > 0.5 ? 2.0 : 3.0);   // end: round side outwards
    if (cnt < 2.5 && n + s > 0.5 && e + w > 0.5)                             // outer corner
        return vec2(4.0, (s > 0.5 && w > 0.5) ? 0.0 : (s > 0.5 && e > 0.5) ? 1.0 : (n > 0.5 && e > 0.5) ? 2.0 : 3.0);
    return vec2(1.0, 0.0);
}

// background of a block; h picks the style. Square and round tiles mix on a fixed grid, mirrored about the
// block centre, as in a real mosaic.
vec3 bgPiece(Block b, vec2 c, float N, float h) {
    float rmax = 0.5 * (N - 1.0), base = mod(rmax, 1.0);
    vec2 a = abs(c - rmax);
    vec2 g = floor(a + base + 0.01);
    bool sub = mod(g.x, 2.0) > 0.5 && mod(g.y, 2.0) > 0.5;          // every second cell in both directions
    bool chk = mod(g.x + g.y, 2.0) > 0.5;                            // every second cell, as a checker
    if (h < 0.3) return vec3(1.0, 0.0, b.cA);                        // square tiles
    if (h < 0.5) return vec3(chk ? 2.0 : 1.0, 0.0, b.cA);            // square and round tiles alternating
    if (h < 0.7) return sub ? vec3(2.0, 0.0, b.cL) : vec3(1.0, 0.0, b.cA);   // light dots sprinkled over squares
    if (h < 0.85) return vec3(2.0, 0.0, b.cA);                       // round tiles
    return vec3(0.0, 0.0, b.cA);                                     // the bare baseplate
}

// ornament on the background of a compact motif: dots in the corners, a dotted edge, or quarter circles in the
// corners, which form whole circles where four such blocks meet
vec3 ornament(Block b, vec2 c, float N, vec3 bg) {
    float rmax = 0.5 * (N - 1.0), base = mod(rmax, 1.0);
    vec2 ci = c - rmax;
    vec2 a = abs(ci);
    float t = b.q.z;
    float col = b.hasAcc > 0.5 ? b.cC : b.cB;
    bool corner = a.x > rmax - 0.01 && a.y > rmax - 0.01;
    bool edge = max(a.x, a.y) > rmax - 0.01;
    if (t < 0.4) return bg;
    if (t < 0.6) return corner ? vec3(2.0, 0.0, col) : bg;
    if (t < 0.8) return (edge && mod(floor(min(a.x, a.y) + base + 0.01), 2.0) > 0.5) ? vec3(2.0, 0.0, col) : bg;
    return corner ? vec3(4.0, toQuadrant(4.0, 2.0, ci), col) : bg;
}

// ---------------------------------------------------------------------------------------------------------------
// Entry 0: the rule. The cells are grouped by the block's symmetry (fourfold mirrored, or mirrored on both axes);
// each group gets one piece, color and orientation, mirrored into every cell of the group.

vec3 rulePiece(Block b, vec2 c, float N) {
    float rmax = 0.5 * (N - 1.0);
    vec2 ci = c - rmax;
    vec2 a = abs(ci);
    bool d4 = b.p.x < 0.7;
    bool sw = d4 && a.y > a.x;
    vec2 g = sw ? a.yx : a;                                          // the group's cell in the upper right quadrant
    vec3 hk = b.key + vec3(g * vec2(3.17, 5.13) + 0.37, 31.0);
    float hc = hash3(hk), hs = hash3(hk + vec3(0.0, 0.0, 7.0)), ho = hash3(hk + vec3(0.0, 0.0, 13.0));
    float col = hc < 0.5 ? b.cA : (hc < 0.85 || b.hasAcc < 0.5) ? b.cB : b.cC;
    float mainS = b.p.y < 0.5 ? 1.0 : 2.0;                          // each block uses a main piece and a second one
    float si = floor(b.p.z * 5.0);
    float secS = si < 0.5 ? 3.0 : si < 1.5 ? 4.0 : si < 2.5 ? 5.0 : si < 3.5 ? 3.0 - mainS : 0.0;
    float shape = hs < 0.6 ? mainS : secS;
    float k = floor(ho * 4.0);

    // a cell on a mirror axis only takes pieces that are symmetric to that axis
    bool onDiag = d4 && abs(g.x - g.y) < 0.25;
    bool onX = g.x < 0.25, onY = g.y < 0.25;
    if (onX && onY) {
        if (shape > 2.5) shape = mainS;
    } else if (onDiag) {
        if (abs(shape - 3.0) < 0.5) shape = mainS;
        else if (shape > 3.5) k = k < 1.5 ? 0.0 : 2.0;
    } else {
        if (onY) { if (shape > 3.5) shape = mainS; else if (abs(shape - 3.0) < 0.5) k = k < 1.5 ? 0.0 : 2.0; }
        if (onX) { if (shape > 3.5) shape = mainS; else if (abs(shape - 3.0) < 0.5) k = k < 1.5 ? 1.0 : 3.0; }
    }
    if (sw) k = swapXY(shape, k);
    k = toQuadrant(shape, k, ci);
    return vec3(shape, k, col);
}

// ---------------------------------------------------------------------------------------------------------------
// Entries 1 - 15: motif families

float gradSteps(float h, float C) { return 3.0 + floor(h * (min(C, 5.0) - 2.0)); }   // 3 to 5 neighbouring colors of the band
float gradStart(float h, float C, float ks) { return floor(h * (C - ks + 1.0)); }
float band(float t, float n, float ks) { return clamp(floor((t + 0.5) * ks / n), 0.0, ks - 1.0); }

// color of ring u (0 = centre) for the families that grow from the centre: neighbouring colors of the band
// (Color 1, 2, 3, ... in order), or two colors that alternate
float ringColor(Block b, float u, float n, float C) {
    if (C > 2.5 && b.p.x < 0.6) {
        float ks = min(gradSteps(b.p.y, C), n);
        float s = gradStart(b.p.z, C, ks);
        float j = band(u, n, ks);
        if (b.q.x < 0.5) j = ks - 1.0 - j;
        return s + j;
    }
    float w = 1.0 + floor(b.p.y * 2.0);
    bool even = mod(floor(u / w), 2.0) < 0.5;
    return (even == (b.q.x < 0.5)) ? b.cA : b.cB;
}

float discR(Block b, float rmax) { return max(rmax - 0.5 * floor(b.p.x * 3.0), 1.0); }
float ringR(Block b, float rmax) { return rmax - 0.5 * floor(b.p.x * 2.0); }
float ringW(Block b, float rmax) { float w = 1.0 + floor(b.p.y * 2.0); return ringR(b, rmax) - w < 0.75 ? 1.0 : w; }
float cqMode(Block b) { return floor(b.p.y * 3.0); }          // 0 one corner, 1 two opposite corners, 2 all four
float cqR(Block b, float N) {
    float m = cqMode(b);
    return m < 0.5 ? N * (0.4 + 0.3 * b.p.x) : m < 1.5 ? N * (0.35 + 0.2 * b.p.x) : N * (0.25 + 0.15 * b.p.x);
}
float cqDist(Block b, vec2 c, float N) {                      // distance to the nearest chosen block corner
    float m = cqMode(b), idx = floor(b.p.z * 4.0), d = 1e3;
    for (int i = 0; i < 4; i++) {
        float fi = float(i);
        if (m > 1.5 || abs(fi - idx) < 0.5 || (m > 0.5 && abs(fi - (3.0 - idx)) < 0.5)) {
            vec2 P = vec2(mod(fi, 2.0) > 0.5 ? N - 0.5 : -0.5, fi > 1.5 ? N - 0.5 : -0.5);
            d = min(d, length(c - P));
        }
    }
    return d;
}
float ehMode(Block b) { return floor(b.p.y * 2.0); }          // 0 one edge, 1 two opposite edges
float ehR(Block b, float N) { return ehMode(b) < 0.5 ? N * (0.3 + 0.25 * b.p.x) : N * (0.25 + 0.15 * b.p.x); }
float ehDist(Block b, vec2 c, float N) {                      // distance to the middle of the nearest chosen block edge
    float rmax = 0.5 * (N - 1.0), idx = floor(b.p.z * 4.0), d = 1e3;
    float opp = idx < 1.5 ? 1.0 - idx : 5.0 - idx;            // 0 bottom - 1 top, 2 left - 3 right
    for (int i = 0; i < 4; i++) {
        float fi = float(i);
        if (abs(fi - idx) < 0.5 || (ehMode(b) > 0.5 && abs(fi - opp) < 0.5)) {
            vec2 P = fi < 0.5 ? vec2(rmax, -0.5) : fi < 1.5 ? vec2(rmax, N - 0.5) : fi < 2.5 ? vec2(-0.5, rmax) : vec2(N - 0.5, rmax);
            d = min(d, length(c - P));
        }
    }
    return d;
}
float plusHW(Block b, float rmax) { return mod(rmax, 1.0) + (rmax > 2.9 ? floor(b.p.x * 2.0) : 0.0); }
float plusL(Block b, float rmax) {
    float L = rmax - 1.0;
    return (b.p.y < 0.3 || L < plusHW(b, rmax) + 0.75) ? 1e3 : L;      // arms to the block edge, or shorter
}

// figure cells of the families with a rounded outline; also valid outside the block, so a figure
// that runs on to the block edge does not round off there
float figOcc(Block b, vec2 c, float N) {
    float rmax = 0.5 * (N - 1.0);
    vec2 ci = c - rmax;
    vec2 a = abs(ci);
    float d = length(ci);
    float f = b.fam;
    if (abs(f - 6.0) < 0.5) return d <= discR(b, rmax) + 0.01 ? 1.0 : 0.0;
    if (abs(f - 7.0) < 0.5) {
        float R = ringR(b, rmax);
        return (d <= R + 0.01 && d > R - ringW(b, rmax) + 0.01) ? 1.0 : 0.0;
    }
    if (abs(f - 8.0) < 0.5) return cqDist(b, c, N) <= cqR(b, N) + 0.01 ? 1.0 : 0.0;
    if (abs(f - 9.0) < 0.5) return ehDist(b, c, N) <= ehR(b, N) + 0.01 ? 1.0 : 0.0;
    if (abs(f - 11.0) < 0.5) {
        float hw = plusHW(b, rmax);
        return ((a.x <= hw + 0.01 || a.y <= hw + 0.01) && max(a.x, a.y) <= plusL(b, rmax) + 0.01) ? 1.0 : 0.0;
    }
    return 0.0;
}

vec2 figShape(Block b, vec2 c, float N, bool doRound) {
    if (!doRound) return vec2(1.0, 0.0);
    return rounded(figOcc(b, c + vec2(0.0, 1.0), N), figOcc(b, c + vec2(1.0, 0.0), N),
                   figOcc(b, c + vec2(0.0, -1.0), N), figOcc(b, c + vec2(-1.0, 0.0), N));
}

vec3 famPiece(Block b, vec2 c, float N, float C) {
    float rmax = 0.5 * (N - 1.0);
    vec2 ci = c - rmax;
    vec2 a = abs(ci);
    float f = b.fam;
    vec3 bg = bgPiece(b, c, N, b.q.y);

    if (f < 1.5) {                                   // 1 gradient from one side to the other
        float dir = floor(b.p.x * 4.0);
        float ks = gradSteps(b.p.y, C), s = gradStart(b.p.z, C, ks), st = floor(b.p.w * 4.0);
        float t = mod(dir, 2.0) < 0.5 ? c.x : c.y;
        if (dir > 1.5) t = N - 1.0 - t;
        float j = band(t, N, ks);
        float col = s + j;
        if (st > 1.5 && j > 0.5 && band(t - 1.0, N, ks) < j - 0.5) {      // first row of a step: both colors alternate,
            float u = mod(dir, 2.0) < 0.5 ? a.y : a.x;                      // mirrored about the block centre
            col = mod(floor(u + mod(rmax, 1.0) + 0.01), 2.0) < 0.5 ? s + j : s + j - 1.0;
        }
        return vec3(mod(st, 2.0) < 0.5 ? 1.0 : 2.0, 0.0, col);
    }
    if (f < 2.5) {                                   // 2 gradient from one corner to the opposite one
        float d = floor(b.p.x * 4.0);
        bool fx = mod(d, 2.0) > 0.5, fy = d > 1.5;
        vec2 cp = vec2(fx ? N - 1.0 - c.x : c.x, fy ? N - 1.0 - c.y : c.y);
        float n = 2.0 * N - 1.0, t = cp.x + cp.y;
        float ks = gradSteps(b.p.y, C), s = gradStart(b.p.z, C, ks), st = floor(b.p.w * 3.0);
        float j = band(t, n, ks);
        if (st > 0.5 && st < 1.5 && j > 0.5 && band(t - 1.0, n, ks) < j - 0.5) {   // diagonal step edge in triangles
            float k = 0.0;
            if (fx) k = mirX(5.0, k);
            if (fy) k = mirY(5.0, k);
            return vec3(5.0, k, s + j - 1.0);
        }
        return vec3(st > 1.5 ? 2.0 : 1.0, 0.0, s + j);
    }
    if (f < 3.5) {                                   // 3 squares inwards
        float R = floor(rmax) + 1.0;
        float u = floor(max(a.x, a.y) + 0.01);
        float st = floor(b.p.w * 3.0);
        float sh = st < 0.5 ? 1.0 : st < 1.5 ? 2.0 : (u > R - 1.5 ? 2.0 : 1.0);
        return vec3(sh, 0.0, ringColor(b, u, R, C));
    }
    if (f < 4.5) {                                   // 4 circles inwards
        float u = floor(length(ci) + 0.25), n = floor(rmax * SQ2 + 0.25) + 1.0;
        return vec3(b.p.w < 0.6 ? 2.0 : 1.0, 0.0, ringColor(b, u, n, C));
    }
    if (f < 5.5) {                                   // 5 diamonds inwards
        float u = a.x + a.y - 2.0 * mod(rmax, 1.0), n = 2.0 * floor(rmax) + 1.0;
        float col = ringColor(b, u, n, C);
        if (b.p.w < 0.6 && a.x > 0.25 && a.y > 0.25 && u > 0.5) {         // step edges in triangles
            float cIn = ringColor(b, u - 1.0, n, C);
            if (abs(cIn - col) > 0.5) return vec3(5.0, toQuadrant(5.0, 0.0, ci), cIn);
        }
        return vec3(1.0, 0.0, col);
    }
    if (f < 6.5) {                                   // 6 disc
        if (figOcc(b, c, N) > 0.5) {
            if (b.hasAcc > 0.5 && b.p.y < 0.5 && max(a.x, a.y) < mod(rmax, 1.0) + 0.1) return vec3(2.0, 0.0, b.cC);
            return vec3(figShape(b, c, N, b.p.w < 0.75), b.cB);
        }
        return ornament(b, c, N, bg);
    }
    if (f < 7.5) {                                   // 7 ring
        if (figOcc(b, c, N) > 0.5) return vec3(figShape(b, c, N, true), b.cB);
        if (length(ci) <= ringR(b, rmax) - ringW(b, rmax) + 0.01 && b.hasAcc > 0.5 && b.p.z < 0.5)
            return vec3(b.p.w < 0.5 ? 1.0 : 2.0, 0.0, b.cC);
        return ornament(b, c, N, bg);
    }
    if (f < 8.5) {                                   // 8 quarter circle from one, two or four corners
        float dd = cqDist(b, c, N), R = cqR(b, N);
        if (dd <= R + 0.01) {
            float col = (b.hasAcc > 0.5 && b.p.w < 0.4 && dd <= 0.55 * R) ? b.cC : b.cB;
            return vec3(figShape(b, c, N, true), col);
        }
        return bg;
    }
    if (f < 9.5) {                                   // 9 half circle from one or two opposite edges
        float dd = ehDist(b, c, N), R = ehR(b, N);
        if (dd <= R + 0.01) {
            float col = (b.hasAcc > 0.5 && b.p.w < 0.4 && dd <= 0.55 * R) ? b.cC : b.cB;
            return vec3(figShape(b, c, N, true), col);
        }
        return bg;
    }
    if (f < 10.5) {                                  // 10 split along a diagonal
        float d = floor(b.p.x * 4.0);
        bool fx = mod(d, 2.0) > 0.5, fy = d > 1.5;
        vec2 cp = vec2(fx ? N - 1.0 - c.x : c.x, fy ? N - 1.0 - c.y : c.y);
        float t = cp.x + cp.y - (N - 1.0);
        float cOne = b.p.z < 0.5 ? b.cA : b.cB, cTwo = b.p.z < 0.5 ? b.cB : b.cA;
        float sh = b.p.w < 0.7 ? 1.0 : 2.0;
        if (abs(t) < 0.5) {
            if (b.p.y < 0.6) {
                float k = 0.0;
                if (fx) k = mirX(5.0, k);
                if (fy) k = mirY(5.0, k);
                return vec3(5.0, k, cOne);
            }
            return vec3(sh, 0.0, cOne);
        }
        return vec3(sh, 0.0, t < 0.0 ? cOne : cTwo);
    }
    if (f < 11.5) {                                  // 11 plus cross (equal arms)
        if (figOcc(b, c, N) > 0.5) {
            float hw = plusHW(b, rmax);
            if (max(a.x, a.y) <= hw + 0.01) {                              // centre of the cross
                if (b.p.z > 0.55 && b.p.z < 0.8 && hw > 0.25) return bg;  // hollow
                if (b.p.z >= 0.8 && b.hasAcc > 0.5) return vec3(1.0, 0.0, b.cC);
            }
            return vec3(figShape(b, c, N, b.p.w < 0.5), b.cB);
        }
        return ornament(b, c, N, bg);
    }
    if (f < 12.5) {                                  // 12 frame
        float w = rmax > 2.9 ? 1.0 + floor(b.p.x * 2.0) : 1.0;
        float r = max(a.x, a.y);
        float cs = b.p.z < 0.5 ? 0.0 : b.p.z < 0.85 ? 1.0 : 2.0;    // corners: square, rounded inside, rounded outside
        if (r > rmax - w + 0.01) {
            if (cs > 1.5 && a.x > rmax - 0.01 && a.y > rmax - 0.01) return vec3(4.0, toQuadrant(4.0, 0.0, ci), b.cB);
            return vec3(1.0, 0.0, b.cB);
        }
        if (cs > 0.5 && cs < 1.5 && abs(a.x - (rmax - w)) < 0.01 && abs(a.y - (rmax - w)) < 0.01)
            return vec3(4.0, toQuadrant(4.0, 2.0, ci), b.cB);
        if (b.hasAcc > 0.5) {
            if (b.p.y > 0.4 && b.p.y < 0.75 && r < mod(rmax, 1.0) + 0.1) return vec3(2.0, 0.0, b.cC);   // centre
            if (b.p.y >= 0.75 && r > rmax - w - 1.01) return vec3(2.0, 0.0, b.cC);                     // dotted inner ring
        }
        return bg;
    }
    if (f < 13.5) {                                  // 13 stripes across, up, or both
        float o = floor(b.p.x * 3.0), per = b.p.y < 0.6 ? 2.0 : 3.0, base = mod(rmax, 1.0);
        bool sx = mod(floor(a.x + base + 0.01), per) < 0.5;
        bool sy = mod(floor(a.y + base + 0.01), per) < 0.5;
        bool on = o < 0.5 ? sy : o < 1.5 ? sx : (sx || sy);
        float st = floor(b.p.z * 3.0);
        if (on) {
            if (o > 1.5 && sx && sy && b.hasAcc > 0.5 && b.p.w < 0.5) return vec3(2.0, 0.0, b.cC);
            return vec3(st > 0.5 ? 2.0 : 1.0, 0.0, b.cB);
        }
        return vec3(st > 1.5 ? 2.0 : 1.0, 0.0, b.cA);
    }
    if (f < 14.5) {                                  // 14 checker
        float per = b.p.x < 0.6 ? 1.0 : 2.0;
        bool on = mod(floor(c.x / per) + floor(c.y / per), 2.0) < 0.5;
        if (b.p.z < 0.5) on = !on;
        float st = floor(b.p.y * 3.0);
        float sh = st < 0.5 ? 1.0 : st < 1.5 ? 2.0 : (on ? 2.0 : 1.0);
        return vec3(sh, 0.0, on ? b.cB : b.cA);
    }
    // 15 dots
    float per = b.p.x < 0.6 ? 2.0 : 3.0, base = mod(rmax, 1.0);
    bool isDot = mod(floor(a.x + base + 0.01), per) < 0.5 && mod(floor(a.y + base + 0.01), per) < 0.5;
    if (isDot) return vec3(b.p.w < 0.7 ? 2.0 : 1.0, 0.0, (b.hasAcc > 0.5 && b.p.y < 0.35) ? b.cC : b.cB);
    return bgPiece(b, c, N, b.p.z < 0.4 ? 0.0 : b.p.z < 0.75 ? 0.9 : 0.8);
}

// a piece that is switched off is replaced by the first piece of its list that is on, in the same color;
// with every piece off the bare baseplate shows.
//   square: circle, quarter, triangle, half, open stud     circle: square, quarter, half, triangle, open stud
//   half: square, circle, quarter, triangle, open stud     quarter: triangle, square, circle, half, open stud
//   triangle: quarter, square, circle, half, open stud     open stud: square, circle, quarter, triangle, half
// Orientation: quarter and triangle swap in the same corner; otherwise a quarter or triangle grows from the corner
// that faces the block centre and a half circle points away from it, so the blocks keep their symmetry.
bool pieceOn(float t, bool sq, bool cr, bool hf, bool qu, bool tr, bool op) {
    return t < 0.5 ? op : t < 1.5 ? sq : t < 2.5 ? cr : t < 3.5 ? hf : t < 4.5 ? qu : tr;
}

float firstOn(vec3 o1, vec3 o2, bool sq, bool cr, bool hf, bool qu, bool tr, bool op) {
    if (pieceOn(o1.x, sq, cr, hf, qu, tr, op)) return o1.x;
    if (pieceOn(o1.y, sq, cr, hf, qu, tr, op)) return o1.y;
    if (pieceOn(o1.z, sq, cr, hf, qu, tr, op)) return o1.z;
    if (pieceOn(o2.x, sq, cr, hf, qu, tr, op)) return o2.x;
    if (pieceOn(o2.y, sq, cr, hf, qu, tr, op)) return o2.y;
    if (pieceOn(o2.z, sq, cr, hf, qu, tr, op)) return o2.z;
    return -1.0;
}

vec2 pieceAllowed(float s, float k, vec2 ci, bool sq, bool cr, bool hf, bool qu, bool tr, bool op) {
    vec3 o1, o2;
    if (s < 0.5)      { o1 = vec3(0.0, 1.0, 2.0); o2 = vec3(4.0, 5.0, 3.0); }
    else if (s < 1.5) { o1 = vec3(1.0, 2.0, 4.0); o2 = vec3(5.0, 3.0, 0.0); }
    else if (s < 2.5) { o1 = vec3(2.0, 1.0, 4.0); o2 = vec3(3.0, 5.0, 0.0); }
    else if (s < 3.5) { o1 = vec3(3.0, 1.0, 2.0); o2 = vec3(4.0, 5.0, 0.0); }
    else if (s < 4.5) { o1 = vec3(4.0, 5.0, 1.0); o2 = vec3(2.0, 3.0, 0.0); }
    else              { o1 = vec3(5.0, 4.0, 1.0); o2 = vec3(2.0, 3.0, 0.0); }
    float t = firstOn(o1, o2, sq, cr, hf, qu, tr, op);
    if (t < -0.5) return vec2(0.0, 0.0);
    if (abs(t - s) < 0.5 || (t > 3.5 && s > 3.5)) return vec2(t, k);
    if (t > 3.5) return vec2(t, toQuadrant(t, 0.0, ci));
    if (abs(t - 3.0) < 0.5) {
        vec2 a = abs(ci);
        return vec2(3.0, a.x >= a.y ? (ci.x < 0.0 ? 2.0 : 0.0) : (ci.y < 0.0 ? 3.0 : 1.0));
    }
    return vec2(t, 0.0);
}

// the piece on stud c of block b: vec3(shape, orientation, color index)
vec3 cellPiece(Block b, vec2 c, float N, float C) {
    if (b.rnd > 0.5) {
        vec3 kk = b.key + vec3(c * 2.71, 0.0);
        return vec3(floor(hash3(kk + vec3(0.0, 0.0, 71.0)) * 6.0),
                    floor(hash3(kk + vec3(0.0, 0.0, 73.0)) * 4.0),
                    floor(hash3(kk + vec3(0.0, 0.0, 79.0)) * C));
    }
    if (b.fam < 0.5) return rulePiece(b, c, N);
    return famPiece(b, c, N, C);
}

// ---------------------------------------------------------------------------------------------------------------
// Pieces

float sdBox(vec2 uv) {
    vec2 q = abs(uv - 0.5) - (0.5 - 0.5 * GAP - CORNER);
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - CORNER;
}

// turn uv back by k quarter turns, so the base shape (k = 0) can be evaluated
vec2 unturn(vec2 uv, float k) {
    if (k > 0.5) uv = vec2(uv.y, 1.0 - uv.x);
    if (k > 1.5) uv = vec2(uv.y, 1.0 - uv.x);
    if (k > 2.5) uv = vec2(uv.y, 1.0 - uv.x);
    return uv;
}

float sdPiece(float shape, float k, vec2 uv) {
    float i = 0.5 * GAP;
    uv = unturn(uv, k);
    float box = sdBox(uv);
    if (shape < 1.5) return box;
    if (shape < 2.5) return length(uv - 0.5) - (0.5 - i);
    if (shape < 3.5) return max(box, uv.x > 0.5 ? length(uv - 0.5) - (0.5 - i) : -1.0);
    if (shape < 4.5) return max(box, length(uv - vec2(i)) - (1.0 - 2.0 * i));
    return max(box, (uv.x + uv.y - 1.0) / SQ2 + i);
}

float area(float shape) {
    if (shape < 0.5) return 0.0;
    if (shape < 1.5) return 0.84;
    if (shape < 2.5) return 0.66;
    if (shape < 3.5) return 0.75;
    if (shape < 4.5) return 0.71;
    return 0.42;
}

// ---------------------------------------------------------------------------------------------------------------

void main() {
    // surface model (as in Rolling Landscape): height is the reference
    vec2 res = max(RENDERSIZE, vec2(1.0));
    float safeScale = clamp(sf(scale, 0.0, 10.0, 1.0), 0.001, 1000.0);
    float ppu = 0.5 * res.y * safeScale;                 // pixels per scene unit
    vec2 p = (gl_FragCoord.xy - 0.5 * res) / ppu;        // scene coordinates, origin in the frame centre
    vec2 halfExt = 0.5 * res / ppu;
    vec2 q = p + halfExt;                                // anchored at the bottom left edge

    float cellS = 0.04;                                  // stud edge: 2 % of the output height (= 2 units) at Scale 1
    float cellPx = cellS * ppu;
    float N = floor(sf(cellCount, 5.0, 10.0, 6.0) + 0.5);
    float C = floor(sf(colorCount, 1.0, 12.0, 4.0) + 0.5);
    float sd = floor(sf(seed, 0.0, 999.0, 1.0));
    float rndShare = sf(randomBlocks, 0.0, 1.0, 0.1);
    float ang = radians(sf(lightSource, 0.0, 360.0, 135.0));
    vec2 L = vec2(cos(ang), sin(ang));
    bool plate = backdropOn > 0.5;

    vec2 gc = q / cellS;
    vec2 cell = floor(gc);
    vec2 uv = gc - cell;
    vec2 blk = floor(cell / N);
    vec2 c = cell - blk * N;

    // ----- which design this cell shows (state from StudMosaicState.fs; images are read here in main) -----
    vec2 ssz = max(IMG_SIZE(stateImage), vec2(1.0));
    vec4 g0 = IMG_NORM_PIXEL(stateImage, vec2(0.5, 0.5) / ssz);
    vec2 tp = vec2(TILE * mod(blk.x, ST_BX), 1.0 + TILE * mod(blk.y, ST_BY)) + c;
    vec4 sc = IMG_NORM_PIXEL(stateImage, (tp + 0.5) / ssz);
    float gen = 0.0;
    if (ssz.x > TILE * ST_BX - 0.5 && ssz.y > TILE * ST_BY + 0.5 && abs(g0.a - SIG) < 0.01 && abs(sc.a - SIG) < 0.01) {
        // this cell: design before the last swap (r), after it (g), Clock time of the change (b); g0.b = Clock now
        gen = g0.b >= sc.b ? sc.g : sc.r;
        if (!(gen >= 0.0 && gen < 4096.0)) gen = 0.0;
    }

    Block b = makeBlock(blk, gen, sd, N, C, rndShare);

    // ----- the piece on this stud -----
    vec3 pk = cellPiece(b, c, N, C);
    vec2 sk = pieceAllowed(pk.x, pk.y, c - 0.5 * (N - 1.0),
                           !(squaresOn < 0.5), !(circlesOn < 0.5), !(halfCirclesOn < 0.5),   // NaN counts as on
                           !(quarterCirclesOn < 0.5), !(trianglesOn < 0.5), !(openStudsOn < 0.5));
    float shape = sk.x, k = sk.y, ci = pk.z;

    // ----- light and coverage -----
    vec3 baseCol = backdropColor.rgb;
    vec3 col = plate ? baseCol : vec3(0.0);
    float a = plate ? 1.0 : 0.0;
    vec3 pc = pal(ci);

    if (shape < 0.5) {
        // bare stud on the baseplate: a raised cylinder, lit rim towards the light, shadow on the far side
        if (plate) {
            float dS = length(uv - 0.5) - STUD_R;
            float dSh = length(uv + L * SHADOW - 0.5) - STUD_R;
            float sh = clamp(0.5 - dSh * cellPx, 0.0, 1.0);
            col *= 1.0 - 0.28 * sh;
            vec2 nS = (uv - 0.5) / STUD_R;
            float rim = smoothstep(0.55, 1.0, length(nS));
            vec3 top = baseCol * (1.04 + 0.30 * rim * dot(nS, L));
            col = mix(col, top, clamp(0.5 - dS * cellPx, 0.0, 1.0));
        }
    } else {
        // laid by hand: every piece sits slightly turned and shifted on its stud and differs a little in brightness;
        // fixed per piece, small enough that it stays inside its own cell (turn 2 degrees, shift 0.012 cell)
        vec3 jh = vec3(cell * vec2(0.731, 1.379) + 0.5, sd * 0.173 + gen * 0.311 + 0.5);
        float jr = (hash3(jh + vec3(0.0, 0.0, 11.0)) - 0.5) * 0.0698;
        vec2 jo = (vec2(hash3(jh + vec3(0.0, 0.0, 23.0)), hash3(jh + vec3(0.0, 0.0, 37.0))) - 0.5) * 0.024;
        float jb = 1.0 + (hash3(jh + vec3(0.0, 0.0, 41.0)) - 0.5) * 0.12;
        mat2 jm = mat2(cos(jr), -sin(jr), sin(jr), cos(jr));
        vec2 pv = jm * (uv - 0.5 - jo) + 0.5;                          // this pixel in the frame of the laid piece
        vec2 lv = jm * L;                                               // light direction in that frame
        float d = sdPiece(shape, k, pv);
        float cov = clamp(0.5 - d * cellPx, 0.0, 1.0);
        // shadow on the plate: points whose neighbour towards the light lies inside the piece
        float dSh = sdPiece(shape, k, pv + lv * SHADOW);
        float sh = clamp(0.5 - dSh * cellPx, 0.0, 1.0) * (1.0 - cov);
        if (plate) col *= 1.0 - 0.32 * sh;
        else { col = vec3(0.0); a = 0.32 * sh; }
        // lit edge (bevel) from the outward normal of the piece outline
        float eps = 0.01;
        vec2 gr = vec2(sdPiece(shape, k, pv + vec2(eps, 0.0)) - sdPiece(shape, k, pv - vec2(eps, 0.0)),
                       sdPiece(shape, k, pv + vec2(0.0, eps)) - sdPiece(shape, k, pv - vec2(0.0, eps)));
        vec2 nrm = dot(gr, gr) > 1e-10 ? normalize(gr) : vec2(0.0);
        float bev = 1.0 - smoothstep(0.0, BEVEL, -d);
        float shade = 1.0 + 0.42 * bev * dot(nrm, lv) + 0.05 * dot(pv - 0.5, lv);
        vec3 lit = clamp(pc * jb * shade, 0.0, 1.0);
        col = mix(col, lit, cov);
        a = mix(a, 1.0, cov);
    }

    // pieces near pixel size shimmer: blend them into their average color
    float detail = smoothstep(1.5, 4.0, cellPx);
    if (detail < 1.0) {
        float ar = area(shape);
        vec3 avg = plate ? mix(baseCol, pc, ar) : pc;
        float aa = plate ? 1.0 : ar;
        col = mix(avg, col, detail);
        a = mix(aa, a, detail);
        // below one pixel a cell would turn into noise: show the block's average, and below that the palette's
        vec3 blkAvg = pal(b.cA) * 0.55 + pal(b.cB) * 0.3 + pal(b.cC) * 0.15;
        vec3 palAvg = vec3(0.0);
        for (int i = 0; i < 12; i++) { if (float(i) < C) palAvg += pal(float(i)); }
        palAvg /= C;
        float cov = 0.72;                                  // rough share of the plate covered by pieces
        vec3 far = mix(palAvg, blkAvg, smoothstep(0.7, 2.0, cellPx * N));
        if (plate) far = mix(baseCol, far, cov);
        float fa = plate ? 1.0 : cov;
        float cm = smoothstep(0.7, 2.0, cellPx);
        col = mix(far, col, cm);
        a = mix(fa, a, cm);
    }

    gl_FragColor = vec4(col, a);
}
