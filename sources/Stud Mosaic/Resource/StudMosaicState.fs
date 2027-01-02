/*{
    "DESCRIPTION": "Stud Mosaic - swap state (feedback; run at 1280 x 720, 32 bit float). inputImage = last state. Pixel (0,0): R = last Swap value, G = trigger count, B = Clock unwrapped (runs on across the jump 1000 -> 0 and back), A = signature. Every block owns a tile of 10 x 10 pixels: x = 10 * (block x mod 128) + cell x, y = 1 + 10 * (block y mod 71) + cell y; further blocks repeat these states. Each pixel holds one cell: R = design before the last swap, G = design after it, B = the Clock time at which the cell is re-laid, A = signature. On every rise of Swap through 1 each block is picked with the probability Swap Blocks, also while it is still being re-laid; each cell of a picked block then changes from what it shows now to the next design at its own random time within Swap Time.",
    "CREDIT": "Stefan Mazur - https://github.com/S-Mazu/WirePatches",
    "ISFVSN": "2",
    "CATEGORIES": ["Effect"],
    "INPUTS": [
        {"NAME": "inputImage", "TYPE": "image"},
        {"NAME": "clock", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1000.0},
        {"NAME": "swap", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "swapBlocks", "TYPE": "float", "DEFAULT": 0.2, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "swapTime", "TYPE": "float", "DEFAULT": 4.0, "MIN": 0.0, "MAX": 100.0},
        {"NAME": "seed", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 999.0}
    ]
}*/

// Layout shared with StudMosaic.fs
#define SIG 0.73            // marks a valid state texture
#define TILE 10.0           // pixels per block side (largest Cell Count)
#define ST_BX 128.0         // blocks kept per row
#define ST_BY 71.0          // block rows kept
#define GENS 4096.0         // designs count up and wrap here
#define CLOCK_LOOP 1000.0   // Clock range; a jump of more than half of it counts as a wrap

float hash3(vec3 p) {
    p = fract(p * vec3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.x + p.y) * p.z);
}

float sf(float v, float lo, float hi, float def) {        // NaN-safe clamp
    return (v >= lo && v <= hi) ? v : (v > hi ? hi : (v < lo ? lo : def));
}

void main() {
    vec2 res = RENDERSIZE;
    vec2 px = floor(isf_FragNormCoord * res);
    vec2 isz = IMG_SIZE(inputImage);
    bool sizeOk = abs(isz.x - res.x) < 0.5 && abs(isz.y - res.y) < 0.5;

    float clk = sf(clock, 0.0, CLOCK_LOOP, 0.0);
    float sw = sf(swap, 0.0, 2.0, 0.0);
    float share = sf(swapBlocks, 0.0, 1.0, 0.2);
    float dur = sf(swapTime, 0.0, 100.0, 4.0);
    float sd = floor(sf(seed, 0.0, 999.0, 1.0));

    // the last header; a fresh start (first frame, size change) uses none of the old state
    vec4 head = sizeOk ? IMG_NORM_PIXEL(inputImage, vec2(0.5, 0.5) / isz) : vec4(0.0);
    bool fresh = !(abs(head.a - SIG) < 0.01) || !(head.b == head.b) || !(head.g == head.g);

    // every pixel derives the same trigger and the same time from the last header
    bool rise = (fresh ? 0.0 : head.r) < 1.0 && sw >= 1.0;
    float trig = fresh ? 0.0 : head.g;
    if (rise) trig = mod(trig + 1.0, GENS);
    float now = clk;
    if (!fresh) {
        float d = clk - mod(head.b, CLOCK_LOOP);
        d -= CLOCK_LOOP * floor(d / CLOCK_LOOP + 0.5);      // the shortest way, also across 1000 -> 0
        now = head.b + d;
    }

    if (px.x < 0.5 && px.y < 0.5) { gl_FragColor = vec4(sw, trig, now, SIG); return; }

    vec2 tile = floor(vec2(px.x, px.y - 1.0) / TILE);
    if (px.y < 0.5 || tile.x > ST_BX - 0.5 || tile.y > ST_BY - 0.5) { gl_FragColor = vec4(0.0); return; }

    // this cell: design before, design after, time of the change
    vec4 s = vec4(0.0, 0.0, 0.0, SIG);
    if (!fresh) {
        vec4 o = IMG_NORM_PIXEL(inputImage, (px + 0.5) / isz);
        if (abs(o.a - SIG) < 0.01 && o.r == o.r && o.g == o.g && o.b == o.b) s = o;
    }

    if (rise) {
        float hb = hash3(vec3(tile * vec2(1.731, 2.417) + 0.5, sd * 0.1373 + 0.5));
        float pick = hash3(vec3(hb * 97.31 + 3.7, trig * 1.6180339 + 0.5, hb * 13.17 + 7.0));
        if (pick < share) {
            float shown = now >= s.b ? s.g : s.r;             // what the cell shows at this moment
            float next = mod(s.g + 1.0, GENS);
            float f = hash3(vec3(px * vec2(1.37, 0.93) + vec2(3.1, 1.7), next * 1.6180339 + sd * 0.0731));
            s = vec4(shown, next, now + f * dur, SIG);
        }
    }
    gl_FragColor = s;
}
