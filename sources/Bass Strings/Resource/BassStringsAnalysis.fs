/*{
    "DESCRIPTION": "Bass Strings - adaptive sound analysis (feedback state). inputImage = last state, specImage = Spectrum In as 1024 x 1 texture. Pixel (0,0): R/G = learned range low/high edge (log2 Hz), A = clock of the last frame. Pixels (1..4,0): R = string level after soft gate and fade, G = raw band level, B = swing phase of the string in cycles. Pixels (5..8,0): R = the band's own peak memory, G = the band's own average (raw / peak memory, 2.5 s). Pixel (9,0): R = reference level of all bands (floor for the band references), A = start of this run (wall clock s).",
    "CREDIT": "Stefan Mazur - https://github.com/S-Mazu/WirePatches",
    "ISFVSN": "2",
    "CATEGORIES": ["Effect"],
    "INPUTS": [
        {"NAME": "inputImage", "TYPE": "image"},
        {"NAME": "specImage", "TYPE": "image"},
        {"NAME": "clockH", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 24.0},
        {"NAME": "clockM", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 60.0},
        {"NAME": "clockS", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 60.0},
        {"NAME": "clockMs", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1000.0},
        {"NAME": "boost", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 20.0},
        {"NAME": "gate", "TYPE": "float", "DEFAULT": 0.05, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "fade", "TYPE": "float", "DEFAULT": 0.3, "MIN": 0.01, "MAX": 5.0},
        {"NAME": "vibeSpeed", "TYPE": "float", "DEFAULT": 9.0, "MIN": 0.0, "MAX": 60.0}
    ]
}*/

const float BINS = 1024.0;
const float HZ_PER_BIN = 23.4375;     // 48 kHz; at 44.1 kHz the band edges shift slightly
const float RANGE_DEPTH_DB = -40.0;   // how far below the loudest content still counts as used range
const float RANGE_SHRINK = 20.0;      // seconds until the learned range narrows again
const float NOISE_GATE = 0.001;
const float MIN_LO_HZ = 100.0;        // the learned range never gets narrower than this
const float MIN_HI_HZ = 5000.0;

// Each string is measured against its own range, as in Night Sky (the same method and values): a plucked double bass
// string swings out at once, as far as it was plucked, and then dies away; a bowed one swings steadily while the bow
// draws. So an entry in the string's range swings it wide, a held note keeps it in calm motion.
// Own peak memory (adaptive whitening, Stowell & Plumbley 2007; Boeck et al. 2012): instant rise, falls back over a
// phrase (time constant 10 s). Own average over 2.5 s (Lye Swing "Band Average"). Level = half the own average (the
// calm motion) plus half the amount above it (the pluck); the weight 0.5 was set by test in Night Sky.
const float PEAK_RELEASE = 10.0;
const float BAND_AVG = 2.5;
const float CALM_WEIGHT = 0.5;
// Floor of each band's reference, so a band that is nearly empty is not blown up from noise (values from Night Sky):
// 1/50 of the reference level of all bands, at least 0.002, which keeps silence (below 0.0001) under the default Gate.
const float PEAK_FLOOR = 0.02;
const float BAND_FLOOR_RATIO = 0.02;
const float BAND_FLOOR_MIN = 0.002;
const float ENV_FAST = 0.5;           // the reference of all bands rises within about one beat
// After a fresh start the spectrum delivers invalid high values for a frame or two (measured in Night Sky): for
// WARMUP seconds nothing is learned and all levels stay 0.
const float WARMUP = 0.3;
const float PX_SHARED = 9.0;

float spec(float i) {
    return IMG_NORM_PIXEL(specImage, vec2((i + 0.5) / BINS, 0.5)).r;
}

vec4 stateAt(float i) {
    return IMG_NORM_PIXEL(inputImage, vec2(i + 0.5, 0.5) / IMG_SIZE(inputImage));
}

// loudest note in band b (0..3) of the learned range lo..hi (log2 Hz)
float bandRaw(int b, float lo, float hi) {
    float c0 = b == 0 ? 0.0 : (b == 1 ? 0.20 : (b == 2 ? 0.45 : 0.70));  // band edges, share of the log range
    float c1 = b == 0 ? 0.20 : (b == 1 ? 0.45 : (b == 2 ? 0.70 : 1.00));
    float e0 = exp2(lo + (hi - lo) * c0) / HZ_PER_BIN;                   // band edges in bins
    float e1 = exp2(lo + (hi - lo) * c1) / HZ_PER_BIN;
    if (e1 - e0 < 1.0) { float m = 0.5 * (e0 + e1); e0 = m - 0.5; e1 = m + 0.5; }
    float pk = 0.0;
    for (int k = 1; k < 1024; k++) {
        float f = float(k);
        if (min(f + 1.0, e1) - max(f, e0) > 0.0) pk = max(pk, spec(f));
    }
    if (!(pk >= 0.0 && pk < 1e6)) pk = 0.0;                              // NaN guard
    return pk;
}

void main() {
    vec2 px = floor(isf_FragNormCoord * IMG_SIZE(inputImage));
    if (px.y > 0.5 || px.x > PX_SHARED + 0.5) { gl_FragColor = vec4(0.0); return; }

    float clock = clockH * 3600.0 + clockM * 60.0 + clockS + clockMs * 0.001;   // wall clock, seconds of the day
    vec4 head = stateAt(0.0);
    // a fresh start (first frame, clip restarted, clock wrapped at midnight): the last state holds no valid timestamp,
    // so nothing of it is used
    bool fresh = !(head.a > 0.0 && clock - head.a >= 0.0 && clock - head.a < 1.0);
    if (fresh) head = vec4(0.0);
    float dt = fresh ? 0.0 : clamp(clock - head.a, 0.0, 0.2);
    float startT = fresh ? clock : stateAt(PX_SHARED).a;
    if (!(startT > 0.0 && clock - startT >= 0.0)) startT = clock;
    bool warm = clock - startT < WARMUP;
    float lo = head.r, hi = head.g;
    float minLo = log2(MIN_LO_HZ), minHi = log2(MIN_HI_HZ);
    if (hi <= 0.0) { lo = minLo; hi = minHi; }                         // first frame

    // ----- pixel 0: learn the used frequency range -----
    if (px.x < 0.5) {
        float peak = 0.0;
        for (int k = 1; k < 1024; k++) peak = max(peak, spec(float(k)));
        float thr = max(peak * pow(10.0, RANGE_DEPTH_DB / 20.0), NOISE_GATE);
        float first = -1.0, last = -1.0;
        for (int k = 1; k < 1024; k++) {
            if (spec(float(k)) > thr) { if (first < 0.0) first = float(k); last = float(k); }
        }
        if (peak > NOISE_GATE && first > 0.0 && !warm) {
            float tLo = min(log2(first * HZ_PER_BIN), minLo);
            float tHi = max(log2((last + 1.0) * HZ_PER_BIN), minHi);
            float fast = min(1.0, dt / 0.3), slow = min(1.0, dt / RANGE_SHRINK);
            lo += (tLo - lo) * (tLo < lo ? fast : slow);                     // widen fast, narrow slowly
            hi += (tHi - hi) * (tHi > hi ? fast : slow);
        }
        lo = min(lo, minLo);
        hi = max(hi, minHi);
        if (!(lo > -100.0 && lo < 100.0)) lo = minLo;                       // NaN guards
        if (!(hi > -100.0 && hi < 100.0)) hi = minHi;
        gl_FragColor = vec4(lo, hi, 0.0, clock);
        return;
    }

    // ----- pixel 9: reference level of all bands (floor for the band references) and the start of this run -----
    if (px.x > PX_SHARED - 0.5) {
        float mx = 0.0;
        for (int k = 1; k <= 4; k++) mx = max(mx, fresh ? 0.0 : stateAt(float(k)).g);
        float ref = max(fresh ? 0.0 : stateAt(PX_SHARED).r, PEAK_FLOOR);
        if (mx > ref) ref += (mx - ref) * min(1.0, dt / ENV_FAST);           // sustained loudness lifts it
        else ref *= exp(-dt / PEAK_RELEASE);                                // falls back over a phrase
        ref = max(ref, PEAK_FLOOR);
        if (warm || !(ref < 1e6)) ref = PEAK_FLOOR;                         // warm-up and NaN guard
        gl_FragColor = vec4(ref, 0.0, 0.0, startT);
        return;
    }

    // ----- pixels 1-8: band b, its own peak memory and average (pixels 5-8 store them, pixels 1-4 use them) -----
    int b = int(px.x + 0.5) - 1;
    if (b > 3) b -= 4;
    float raw = bandRaw(b, lo, hi);
    vec4 mem = fresh ? vec4(0.0) : stateAt(float(b + 5));
    float shared = fresh ? PEAK_FLOOR : max(stateAt(PX_SHARED).r, PEAK_FLOOR);
    float floorB = max(shared * BAND_FLOOR_RATIO, BAND_FLOOR_MIN);
    float refB = max(max(raw, floorB), mem.r * exp(-dt / PEAK_RELEASE));
    if (warm || !(refB < 1e6)) refB = floorB;                            // warm-up and NaN guard
    float w = clamp(raw / refB, 0.0, 1.0);                               // 1 = as loud as this band was recently
    float avg = mem.g + (w - mem.g) * min(1.0, dt / BAND_AVG);
    if (warm || !(avg >= 0.0 && avg <= 1.0)) avg = 0.0;

    if (px.x > 4.5) { gl_FragColor = vec4(refB, avg, 0.0, 1.0); return; }

    float accent = max(w - avg, 0.0);                                    // louder than it just was: the pluck
    float norm = (CALM_WEIGHT * avg + (1.0 - CALM_WEIGHT) * accent) * boost;
    float bandFade = max(fade, 0.01) * (b == 3 ? 0.667 : 1.0);           // the highest string rings shorter
    float lvl = min(max(norm - gate, 0.0) / max(1.0 - gate, 0.05), 1.5);  // soft gate: fades in from the threshold
    vec4 prev = fresh ? vec4(0.0) : stateAt(float(b + 1));
    if (warm) { lvl = 0.0; prev.r = 0.0; }
    float outL = max(lvl, prev.r - dt / bandFade);                       // falls back to 0 within Fade seconds
    outL = clamp(outL, 0.0, 1.5);
    if (!(outL >= 0.0)) outL = 0.0;

    // swing phase in cycles, advanced per frame: changing Vibe Speed never jumps. Strings are a fourth apart.
    float hz = vibeSpeed * pow(4.0 / 3.0, float(b));
    float phase = fract(prev.b + hz * dt);
    if (!(phase >= 0.0 && phase < 1.0)) phase = 0.0;

    gl_FragColor = vec4(outL, raw, phase, 1.0);
}
