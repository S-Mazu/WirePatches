/*{
    "DESCRIPTION": "Night Sky - sound analysis for the aurora (feedback state; learned range, gate and fade as in Bass Strings, plus adaptive gain). inputImage = last state, specImage = Spectrum In as 1024 x 1 texture (learned range), melImage = 16 Mel filter bands over the learned range as 16 x 1 texture (band levels). Pixel (0,0): R/G = learned range low/high edge (log2 Hz), B = surge phase of the aurora (advanced when the music gets louder than it just was), A = wall clock of the last frame. Pixels (1..16,0): R = band level (glow of the band's own average plus accent above it, then soft gate and fade), G = raw band level, B = the band's own peak memory, A = the band's own average (raw / peak memory, 2.5 s). Pixel (17,0): R = reference level of all bands (floor for the band references), G = fast and B = slow envelope of the overall level, A = start of this run (wall clock s). Events: pixel (18,0) = last Shooting Star value, next free slot, last Lightning value, flash number; pixel (19,0) = start of the current flash (wall clock s), Lightning Brightness (live), flash number, 0; pixels (20..27,0) = shooting star slots: R = start (wall clock s), G/B = random values for path and colour. Pixel (28,0): R/G = learned range low/high edge as log2 Hz / 16, for the Mel filter range read back by Sample Texture.",
    "CREDIT": "Stefan Mazur - https://github.com/S-Mazu/WirePatches",
    "ISFVSN": "2",
    "CATEGORIES": ["Effect"],
    "INPUTS": [
        {"NAME": "inputImage", "TYPE": "image"},
        {"NAME": "specImage", "TYPE": "image"},
        {"NAME": "melImage", "TYPE": "image"},
        {"NAME": "clockH", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 24.0},
        {"NAME": "clockM", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 60.0},
        {"NAME": "clockS", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 60.0},
        {"NAME": "clockMs", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1000.0},
        {"NAME": "boost", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 20.0},
        {"NAME": "gate", "TYPE": "float", "DEFAULT": 0.05, "MIN": 0.0, "MAX": 1.0},
        {"NAME": "fade", "TYPE": "float", "DEFAULT": 0.5, "MIN": 0.0, "MAX": 5.0},
        {"NAME": "shootingStar", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "lightning", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 2.0},
        {"NAME": "lightningBrightness", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 4.0}
    ]
}*/

// The learned frequency range, the soft gate and the fade are taken from Bass Strings (tested there):
// the range follows what is actually playing, so 16 bands always spread over the music, not over silence.
const float BINS = 1024.0;
const float HZ_PER_BIN = 23.4375;     // 48 kHz; at 44.1 kHz the band edges shift slightly
const float RANGE_DEPTH_DB = -40.0;   // how far below the loudest content still counts as used range
const float RANGE_SHRINK = 20.0;      // seconds until the learned range narrows again
const float NOISE_GATE = 0.001;
const float MIN_LO_HZ = 100.0;        // the learned range never gets narrower than this
const float MIN_HI_HZ = 5000.0;
const float BANDS = 16.0;
// Adaptive gain, so any music drives the aurora, quiet acoustic songs as well as loud ones: every band is measured
// against a reference level of all bands. The reference rises with ENV_FAST (one beat), so a single drum hit or
// cymbal does not set it, and falls back with this time constant, about one musical phrase (4 bars at 100 BPM =
// 9.6 s). The ratio between the bands is kept.
const float PEAK_RELEASE = 10.0;
// Below this raw level the input counts as silence and is not amplified. Measured in Arena with seven songs of
// different kinds (piano ballad, post-punk, blues, soul, singer-songwriter, synth pop, minimal electronic): the
// reference settled between about 0.4 and 0.7; silence stays below 0.0001.
const float PEAK_FLOOR = 0.02;
// Floor of each band's own reference, so a band that is nearly empty in a song is not blown up from noise. The ratio
// follows Lye Swing's tested floor (0.01) against the shared reference measured here with music (0.4 to 0.7): about
// 1/50. The minimum keeps silence (below 0.0001) under the default Gate (0.05): 0.0001 / 0.002 = 0.05.
const float BAND_FLOOR_RATIO = 0.02;
const float BAND_FLOOR_MIN = 0.002;
// Each band shows a calm glow of its own average plus an accent when it gets louder than that average.
// BAND_AVG follows Lye Swing's "Band Average" (2.5 s). GLOW_WEIGHT (share of the glow) has no published value and was
// set by test in Arena (post-punk, soul, synth pop, piano ballad): at 0.3 percussive music went nearly dark between
// the hits; at 0.5 the glow stays and entries still stand out.
const float BAND_AVG = 2.5;
const float GLOW_WEIGHT = 0.5;
// Dynamics: a fast envelope (0.5 s, about one beat) compared with a slow one (8 s, a few bars). The curtains fold
// faster only while the music is louder than it just was (an entry, a crescendo, a tutti), in any style.
const float ENV_FAST = 0.5;
const float ENV_SLOW = 8.0;
// After a fresh start the spectrum delivers invalid high values for a frame or two (measured in Arena: the aurora
// flared up when the clip started). For WARMUP seconds nothing is learned and all levels stay 0.
const float WARMUP = 0.3;

// Events, as agreed with the user: Shooting Star and Lightning are controls from 0 to 2 that trigger at 1, so Arena's
// FFT, BPM sync, a timeline or MIDI can play them and the user fits the point of triggering in Arena. Every rise
// through 1 starts one event; nothing else in the patch decides when. Shooting stars: up to SLOTS fly at once, the
// oldest is reused. Lightning: one flash per rise; Lightning Brightness only sets how bright it is.
const float SLOTS = 8.0;
const float PX_EVENT = 18.0;
const float PX_FLASH = 19.0;
const float PX_SLOT0 = 20.0;
const float PX_RANGE = 28.0;    // learned range for the Mel filters, normalised (log2 Hz / 16)

float hashA(float p) {                        // hash without sine (Dave Hoskins)
    p = fract(p * 0.1031);
    p *= p + 33.33;
    p *= p + p;
    return fract(p);
}

float spec(float i) {
    return IMG_NORM_PIXEL(specImage, vec2((i + 0.5) / BINS, 0.5)).r;
}

float mel(float b) {                          // Mel filter band b (0..15), triangular-weighted over the learned range
    return IMG_NORM_PIXEL(melImage, vec2((b + 0.5) / BANDS, 0.5)).r;
}

vec4 stateAt(float i) {
    return IMG_NORM_PIXEL(inputImage, vec2(i + 0.5, 0.5) / IMG_SIZE(inputImage));
}

void main() {
    vec2 px = floor(isf_FragNormCoord * IMG_SIZE(inputImage));
    if (px.y > 0.5 || px.x > PX_RANGE + 0.5) { gl_FragColor = vec4(0.0); return; }

    float clock = clockH * 3600.0 + clockM * 60.0 + clockS + clockMs * 0.001;   // wall clock, seconds of the day
    vec4 head = stateAt(0.0);
    // a fresh start (first frame, clip restarted, clock wrapped at midnight): the last state holds no valid timestamp,
    // so nothing of it is used; otherwise undefined memory shows as a flash of the aurora when the clip starts
    bool fresh = !(head.a > 0.0 && clock - head.a >= 0.0 && clock - head.a < 1.0);
    if (fresh) head = vec4(0.0);
    float dt = clamp(clock - head.a, 0.0, 0.2);
    if (fresh) dt = 0.0;
    float startT = fresh ? clock : stateAt(BANDS + 1.0).a;                 // when this run started (pixel 17, alpha)
    if (!(startT > 0.0 && clock - startT >= 0.0)) startT = clock;
    bool warm = clock - startT < WARMUP;
    float lo = head.r, hi = head.g;
    float minLo = log2(MIN_LO_HZ), minHi = log2(MIN_HI_HZ);
    if (hi <= 0.0) { lo = minLo; hi = minHi; }                         // first frame

    // ----- pixel 0: learn the used frequency range, advance the surge phase -----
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
        // surge: the curtains fold faster while the music is louder than it just was; integrated, so it never jumps
        vec4 env = fresh ? vec4(0.0) : stateAt(BANDS + 1.0);
        float rise = clamp((env.g - env.b) / max(env.b, 0.1), 0.0, 2.0);
        float surge = mod(head.b + dt * 1.5 * rise, 1000.0);
        if (!(surge >= 0.0 && surge < 1000.0)) surge = 0.0;                // NaN guard
        gl_FragColor = vec4(lo, hi, surge, clock);
        return;
    }

    // ----- pixel 28: learned range of the last frame, normalised for Sample Texture (Mel filter Min/Max) -----
    if (px.x > PX_RANGE - 0.5) {
        gl_FragColor = vec4(clamp(lo / 16.0, 0.0, 1.0), clamp(hi / 16.0, 0.0, 1.0), 0.0, 1.0);
        return;
    }

    // ----- pixels 18-27: events (every pixel derives the same edges from the last state) -----
    if (px.x > BANDS + 1.5) {
        vec4 ev = fresh ? vec4(0.0) : stateAt(PX_EVENT);
        float shoot = clamp(shootingStar, 0.0, 2.0);
        float trig = clamp(lightning, 0.0, 2.0);
        float bright = clamp(lightningBrightness, 0.0, 4.0);
        if (!(shoot >= 0.0)) shoot = 0.0;                                   // NaN guards
        if (!(trig >= 0.0)) trig = 0.0;
        if (!(bright >= 0.0)) bright = 0.0;
        bool rise = ev.r < 1.0 && shoot >= 1.0;
        bool flash = ev.b < 1.0 && trig >= 1.0;
        float slot = mod(floor(ev.g + 0.5), SLOTS);
        float flashNo = mod(floor(ev.a + 0.5) + (flash ? 1.0 : 0.0), 1000.0);
        if (px.x < PX_EVENT + 0.5) {
            gl_FragColor = vec4(shoot, rise ? mod(slot + 1.0, SLOTS) : slot, trig, flashNo);
            return;
        }
        if (px.x < PX_FLASH + 0.5) {
            vec4 f = fresh ? vec4(0.0) : stateAt(PX_FLASH);
            if (flash) f.rb = vec2(clock, flashNo);
            f.g = bright;                                                     // live: Lightning Brightness is a plain brightness
            f.a = 0.0;
            gl_FragColor = f;
            return;
        }
        vec4 sl = fresh ? vec4(0.0) : stateAt(px.x);
        if (rise && abs(px.x - PX_SLOT0 - slot) < 0.5) {
            float k = clock * 7.31 + slot * 13.7;
            sl = vec4(clock, hashA(k), hashA(k + 17.3), hashA(k + 41.9));
        }
        gl_FragColor = sl;
        return;
    }

    // ----- pixel 17: reference level of all bands and the envelopes of the overall level -----
    if (px.x > BANDS + 0.5) {
        vec4 me = fresh ? vec4(0.0) : stateAt(BANDS + 1.0);
        float mx = 0.0, sum = 0.0;
        for (int k = 1; k <= 16; k++) { vec4 sb = fresh ? vec4(0.0) : stateAt(float(k)); mx = max(mx, sb.g); sum += sb.r; }
        float ref = max(me.r, PEAK_FLOOR);
        if (mx > ref) ref += (mx - ref) * min(1.0, dt / ENV_FAST);           // sustained loudness lifts it
        else ref *= exp(-dt / PEAK_RELEASE);                                // falls back over a phrase
        float peak = warm ? PEAK_FLOOR : max(ref, PEAK_FLOOR);
        float e = sum / BANDS;
        float ef = me.g + (e - me.g) * min(1.0, dt / ENV_FAST);
        float es = me.b + (e - me.b) * min(1.0, dt / ENV_SLOW);
        if (!(peak < 1e6)) peak = PEAK_FLOOR;                               // NaN guards
        if (!(ef >= 0.0 && ef < 10.0)) ef = 0.0;
        if (!(es >= 0.0 && es < 10.0)) es = 0.0;
        if (warm) { ef = 0.0; es = 0.0; }
        gl_FragColor = vec4(peak, ef, es, startT);
        return;
    }

    // ----- pixels 1-16: band levels -----
    // Every band is measured against its own recent level (as the shapes in Lye Swing), so a quiet band in a song
    // moves as much as a loud one and no single band sets the scale for the others. Sustained sound settles at a calm
    // glow; the band lights up when it gets louder than it just was.
    float b = px.x - 1.0;
    float raw = mel(b);                                                  // Mel band over the learned range
    if (!(raw >= 0.0 && raw < 1e6)) raw = 0.0;                           // NaN guard
    vec4 prev = fresh ? vec4(0.0) : stateAt(b + 1.0);
    float shared = fresh ? PEAK_FLOOR : max(stateAt(BANDS + 1.0).r, PEAK_FLOOR);            // reference level of all bands (last frame)
    float floorB = max(shared * BAND_FLOOR_RATIO, BAND_FLOOR_MIN);
    // adaptive whitening (Stowell & Plumbley 2007; Boeck et al., ISMIR 2012): own peak memory, instant attack
    float refB = max(max(raw, floorB), prev.b * exp(-dt / PEAK_RELEASE));
    if (warm || !(refB < 1e6)) refB = floorB;                            // warm-up and NaN guard
    float w = clamp(raw / refB, 0.0, 1.0);                               // 1 = as loud as this band was recently
    // own average (Lye Swing "Band Average", 2.5 s); accent = how far the band is above it (MilkDrop: steady sound is
    // no spike). Not divided by the room above the average: then a steady tone would stay at full accent until the
    // average is nearly 1 (about 6 s, measured in Arena); unscaled, an entry fades evenly within about 2.5 s.
    float avg = prev.a + (w - prev.a) * min(1.0, dt / BAND_AVG);
    if (warm || !(avg >= 0.0 && avg <= 1.0)) avg = 0.0;
    float accent = max(w - avg, 0.0);
    float norm = (GLOW_WEIGHT * avg + (1.0 - GLOW_WEIGHT) * accent) * boost;
    float lvl = min(max(norm - gate, 0.0) / max(1.0 - gate, 0.05), 1.5); // soft gate: fades in from the threshold
    if (warm) { lvl = 0.0; prev = vec4(0.0); }
    float outL = max(lvl, prev.r - dt / max(fade, 0.01));                // falls back to 0 within Fade seconds
    outL = clamp(outL, 0.0, 1.5);
    if (!(outL >= 0.0)) outL = 0.0;

    gl_FragColor = vec4(outL, raw, refB, avg);
}
