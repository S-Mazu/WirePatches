/*{
    "DESCRIPTION": "Unknown Pleasure - sound analysis (feedback state, two rows). inputImage = last state, specImage = Spectrum In as 1024 x 1 texture. Pixel (0,0): R/G = learned range low/high edge (log2 Hz), A = wall clock of the last frame. Pixels (1..64,0): R = band level (own average plus accent, soft gate, fade), G = raw band level, B = the band's own peak memory, A = the band's own average. Pixels (1..64,1): R = B of the last frame, B = the band level smoothed (one-pole low-pass, time constant Smoothing); the history stores it. Pixel (67,0): G = R of the last frame, R = the floor across the bands (mean of the lowest quarter of the smoothed band levels of the last frame), for Base Hill: spectral contrast after Jiang et al., ICME 2002 (peak against valley). Pixel (65,0): R = reference level of all bands (floor for the band references), G = start of this run (wall clock s), B = band count of the last frame, A = start of the current band layout (wall clock s). Pixel (66,0): R = last history column written in the previous frame, G = history column of this frame (60 per second, counted within the hour; ring of 7200 columns), B = exact history position of this frame (columns, with fraction), A = 1.",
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
        {"NAME": "lineCount", "TYPE": "float", "DEFAULT": 48.0, "MIN": 1.0, "MAX": 64.0},
        {"NAME": "boost", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 20.0},
        {"NAME": "gate", "TYPE": "float", "DEFAULT": 0.05, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "fade", "TYPE": "float", "DEFAULT": 0.3, "MIN": 0.01, "MAX": 5.0},
        {"NAME": "smoothing", "TYPE": "float", "DEFAULT": 0.2, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "bandBalance", "TYPE": "float", "DEFAULT": 0.5, "MIN": 0.0, "MAX": 1.0}
    ]
}*/

// The method and its values are taken from Night Sky (sources/Night Sky/Resource/NightSkyAnalysis.fs), where they
// were tested with seven songs of different kinds. Only the Mel filters are computed here instead of in Wire's
// Mel Filters node, because the node takes its size only as a fixed attribute and Line Count has to set it.
const float BINS = 1024.0;
const float HZ_PER_BIN = 23.4375;     // 48 kHz; at 44.1 kHz the band edges shift slightly
const float RANGE_DEPTH_DB = -40.0;   // how far below the loudest content still counts as used range
const float RANGE_SHRINK = 20.0;      // seconds until the learned range narrows again
const float NOISE_GATE = 0.001;
const float MIN_LO_HZ = 100.0;        // the learned range never gets narrower than this
const float MIN_HI_HZ = 5000.0;
const float MAX_BANDS = 64.0;         // with 23.4 Hz per step every band of 100 Hz-5 kHz keeps a step of its own
const float PEAK_RELEASE = 10.0;      // reference levels fall back over about one musical phrase
const float PEAK_FLOOR = 0.02;
const float ENV_FAST = 0.5;
const float BAND_FLOOR_RATIO = 0.02;  // floor of each band's own reference: 1/50 of the shared reference
const float BAND_FLOOR_MIN = 0.002;
const float BAND_AVG = 2.5;           // own average (Lye Swing "Band Average")
const float GLOW_WEIGHT = 0.5;        // share of the average in the level; the rest is the accent above it
// The shown level rises with this time constant instead of jumping. The eye integrates light over about 100 ms
// (Bloch's law), so a faster rise reads as a jump; a vertical wall in the line becomes a flank.
const float RISE = 0.1;
const float WARMUP = 0.3;             // after a fresh start the spectrum delivers invalid values for a frame or two
const float COLS_PER_S = 60.0;        // history columns per second
const float HIST_COLS = 7200.0;       // 120 s: twice the longest History, so the back line of a flow never runs out
const float PX_SHARED = 65.0;
const float PX_HIST = 66.0;
const float PX_FLOOR = 67.0;

float spec(float i) {
    return IMG_NORM_PIXEL(specImage, vec2((i + 0.5) / BINS, 0.5)).r;
}

vec4 stateAt(float i) {
    return IMG_NORM_PIXEL(inputImage, vec2(i + 0.5, 0.5) / IMG_SIZE(inputImage));
}

vec4 stateAt1(float i) {                       // row 1: accent-only fade state
    return IMG_NORM_PIXEL(inputImage, vec2(i + 0.5, 1.5) / IMG_SIZE(inputImage));
}

float hzToMel(float f) { return 2595.0 * log(1.0 + f / 700.0) / log(10.0); }   // HTK Mel scale
float melToHz(float m) { return 700.0 * (pow(10.0, m / 2595.0) - 1.0); }

// Triangular Mel filter b of n over [loHz, hiHz], normalised to unit gain on a flat spectrum (as Wire's Mel Filters).
float melBand(float b, float n, float loHz, float hiHz) {
    float mLo = hzToMel(loHz), mHi = hzToMel(hiHz);
    float step = (mHi - mLo) / (n + 1.0);
    float fL = melToHz(mLo + step * b);
    float fC = melToHz(mLo + step * (b + 1.0));
    float fR = melToHz(mLo + step * (b + 2.0));
    float sum = 0.0, wsum = 0.0;
    for (int k = 1; k < 1024; k++) {
        float f = float(k) * HZ_PER_BIN;
        if (f <= fL) continue;
        if (f >= fR) break;
        float w = f < fC ? (f - fL) / max(fC - fL, 1e-3) : (fR - f) / max(fR - fC, 1e-3);
        sum += w * spec(float(k));
        wsum += w;
    }
    if (wsum > 1e-4) return sum / wsum;
    // narrower than one spectrum step (cannot happen up to 64 bands over the minimum range): read the centre
    float x = fC / HZ_PER_BIN, k0 = floor(x);
    return mix(spec(k0), spec(k0 + 1.0), x - k0);
}

void main() {
    vec2 px = floor(isf_FragNormCoord * IMG_SIZE(inputImage));
    if (px.y > 1.5 || px.x > PX_FLOOR + 0.5) { gl_FragColor = vec4(0.0); return; }
    bool row1 = px.y > 0.5;

    float clock = clockH * 3600.0 + clockM * 60.0 + clockS + clockMs * 0.001;   // wall clock, seconds of the day
    vec4 head = stateAt(0.0);
    // a fresh start (first frame, clip restarted, clock wrapped at midnight): the last state holds no valid timestamp
    bool fresh = !(head.a > 0.0 && clock - head.a >= 0.0 && clock - head.a < 1.0);
    if (fresh) head = vec4(0.0);
    float dt = fresh ? 0.0 : clamp(clock - head.a, 0.0, 0.2);
    vec4 sh = fresh ? vec4(0.0) : stateAt(PX_SHARED);
    float startT = fresh ? clock : sh.g;
    if (!(startT > 0.0 && clock - startT >= 0.0)) startT = clock;
    float n = clamp(floor(lineCount + 0.5), 1.0, MAX_BANDS);
    if (!(n >= 1.0)) n = 1.0;                                            // NaN guard
    // a new band count gives every band a new frequency: its memory starts again, with its own warm-up
    bool relayout = fresh || abs(sh.b - n) > 0.5;
    float layoutT = relayout ? clock : sh.a;
    if (!(layoutT > 0.0 && clock - layoutT >= 0.0)) layoutT = clock;
    bool warm = clock - startT < WARMUP;
    bool bandWarm = warm || clock - layoutT < WARMUP;
    float lo = head.r, hi = head.g;
    float minLo = log2(MIN_LO_HZ), minHi = log2(MIN_HI_HZ);
    if (hi <= 0.0) { lo = minLo; hi = minHi; }

    if (row1 && (px.x < 0.5 || px.x > n + 0.5)) { gl_FragColor = vec4(0.0); return; }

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
        lo = clamp(min(lo, minLo), 3.0, minLo);
        hi = clamp(max(hi, minHi), minHi, log2(23900.0));
        if (!(lo > 0.0)) lo = minLo;                                       // NaN guards
        if (!(hi > 0.0)) hi = minHi;
        gl_FragColor = vec4(lo, hi, 0.0, clock);
        return;
    }

    // ----- pixel 67: the floor across the bands (valley of the spectral contrast, Jiang et al. 2002): the mean of the
    // lowest quarter of the band levels. A steady tone stands out of it and stays; a broad floor across all bands is
    // what Base Hill 0 removes. Read from the last frame's smoothed levels (one frame late, invisible). -----
    if (px.x > PX_FLOOR - 0.5) {
        float v[64];
        for (int k = 0; k < 64; k++) {
            float x = float(k) < n && !bandWarm ? stateAt1(float(k) + 1.0).b : 0.0;
            v[k] = (x >= 0.0 && x < 10.0) ? x : 0.0;
        }
        float q = max(1.0, floor(n * 0.25 + 0.5));               // how many of the lowest levels count
        float sum = 0.0, cnt = 0.0;
        for (int k = 0; k < 64; k++) {
            if (float(k) >= n) break;
            float below = 0.0;                                     // rank of v[k] (ties broken by index)
            for (int j = 0; j < 64; j++) {
                if (float(j) >= n) break;
                if (v[j] < v[k] || (v[j] == v[k] && j < k)) below += 1.0;
            }
            if (below < q) { sum += v[k]; cnt += 1.0; }
        }
        float fl = cnt > 0.0 ? sum / cnt : 0.0;
        if (!(fl >= 0.0 && fl < 10.0)) fl = 0.0;
        float flPrev = fresh ? fl : stateAt(PX_FLOOR).r;                  // for the history to interpolate between
        if (!(flPrev >= 0.0 && flPrev < 10.0)) flPrev = fl;
        gl_FragColor = vec4(fl, flPrev, 0.0, 1.0);
        return;
    }

    // ----- pixel 66: history columns (the history shader writes all columns from R exclusive to G inclusive) -----
    if (px.x > PX_HIST - 0.5) {
        // time within the hour: a float holds it to 0.25 ms (the time of day only to 8 ms, half a column). An hour is
        // 216000 columns, a whole number of rings (30 x 7200), so the ring runs on without a step at the full hour.
        float tHour = clockM * 60.0 + clockS + clockMs * 0.001;
        float exact = tHour * COLS_PER_S;
        float now = floor(exact);
        float last = stateAt(PX_HIST).g;
        if (now < last) last -= 3600.0 * COLS_PER_S;                       // the hour wrapped
        // after a fresh start or a new band layout every column is written once, so no old history shows
        if (relayout || !(last >= 0.0 && now - last >= 0.0 && now - last < HIST_COLS)) last = now - HIST_COLS;
        gl_FragColor = vec4(last, now, exact, 1.0);
        return;
    }

    // ----- pixel 65: reference level of all bands -----
    if (px.x > PX_SHARED - 0.5) {
        float mx = 0.0;
        for (int k = 1; k <= 64; k++) {
            if (float(k) > n) break;
            mx = max(mx, fresh ? 0.0 : stateAt(float(k)).g);
        }
        float ref = max(sh.r, PEAK_FLOOR);
        if (mx > ref) ref += (mx - ref) * min(1.0, dt / ENV_FAST);           // sustained loudness lifts it
        else ref *= exp(-dt / PEAK_RELEASE);                                // falls back over a phrase
        float peak = warm ? PEAK_FLOOR : max(ref, PEAK_FLOOR);
        if (!(peak < 1e6)) peak = PEAK_FLOOR;                               // NaN guard
        gl_FragColor = vec4(peak, startT, n, layoutT);
        return;
    }

    // ----- pixels 1-64: band levels, each measured against its own recent level (Night Sky D) -----
    float b = px.x - 1.0;
    if (b > n - 0.5) { gl_FragColor = vec4(0.0); return; }
    float raw = melBand(b, n, exp2(lo), exp2(hi));
    if (!(raw >= 0.0 && raw < 1e6)) raw = 0.0;                           // NaN guard
    vec4 prev = relayout ? vec4(0.0) : stateAt(b + 1.0);
    float shared = fresh ? PEAK_FLOOR : max(sh.r, PEAK_FLOOR);
    float floorB = max(shared * BAND_FLOOR_RATIO, BAND_FLOOR_MIN);
    // adaptive whitening (Stowell & Plumbley 2007; Boeck et al., ISMIR 2012): own peak memory, instant attack
    float refB = max(max(raw, floorB), prev.b * exp(-dt / PEAK_RELEASE));
    if (bandWarm || !(refB < 1e6)) refB = floorB;
    // Band Balance: 0 = against the band's own peak memory (all bands move alike), 1 = against the shared peak of all
    // bands (the loud bands of the moment stand out, quiet ones stay low). Both are the music's own recent level.
    float bal = clamp(bandBalance, 0.0, 1.0);
    if (!(bal >= 0.0)) bal = 0.5;                                        // NaN guard
    float w = clamp(mix(raw / refB, raw / shared, bal), 0.0, 1.0);
    if (!(w >= 0.0)) w = 0.0;
    float avg = prev.a + (w - prev.a) * min(1.0, dt / BAND_AVG);
    if (bandWarm || !(avg >= 0.0 && avg <= 1.0)) avg = 0.0;
    float accent = max(w - avg, 0.0);
    // the level: a calm base of the band's own average plus the accent when it gets louder than that average
    float g = clamp(gate, 0.0, 1.0);
    float bst = clamp(boost, 0.0, 20.0);
    vec4 prev1 = relayout ? vec4(0.0) : stateAt1(b + 1.0);
    float prevL = prev.r;
    if (bandWarm) { prevL = 0.0; prev = vec4(0.0); prev1 = vec4(0.0); }
    float lvl = min(max((GLOW_WEIGHT * avg + (1.0 - GLOW_WEIGHT) * accent) * bst - g, 0.0) / max(1.0 - g, 0.05), 1.5);
    if (bandWarm) lvl = 0.0;
    // rises within about RISE seconds and falls back to 0 within Fade seconds
    float outL = lvl > prevL ? prevL + (lvl - prevL) * min(1.0, dt / RISE) : max(lvl, prevL - dt / max(fade, 0.01));
    outL = clamp(outL, 0.0, 1.5);
    if (!(outL >= 0.0)) outL = 0.0;                                      // NaN guard
    if (!row1) { gl_FragColor = vec4(outL, raw, refB, avg); return; }
    // row 1, Smoothing: one-pole low-pass of what is shown, independent of the frame rate; 0 = off
    float tau = clamp(smoothing, 0.0, 2.0);
    float k = tau > 0.001 ? 1.0 - exp(-dt / tau) : 1.0;
    if (!(k >= 0.0 && k <= 1.0)) k = 1.0;
    float sm = prev1.b + (outL - prev1.b) * k;
    if (bandWarm || !(sm >= 0.0 && sm <= 1.5)) sm = outL;
    // R keeps the last frame's value: when a frame spans several history columns (below 60 fps), the history
    // interpolates between both instead of repeating one value (that showed as steps in the lines)
    float smPrev = bandWarm || !(prev1.b >= 0.0 && prev1.b <= 1.5) ? sm : prev1.b;
    gl_FragColor = vec4(smPrev, 0.0, sm, 1.0);
}
