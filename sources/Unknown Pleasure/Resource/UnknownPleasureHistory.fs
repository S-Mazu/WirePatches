/*{
    "DESCRIPTION": "Unknown Pleasure - band history (feedback state, 7200 x 64). inputImage = last state, stateImage = the analysis of this frame. Row = band, column = moment: a ring buffer with 60 columns per second (120 s, twice the longest History). Each frame writes the band levels into every column from the last column written (exclusive) to the column of this frame (inclusive), so dropped frames leave no gaps; all other columns keep their value. Each pixel reads only itself (neighbour reads of a persistent buffer are unreliable in Wire). R = band level (smoothed, blended with its neighbours by Band Blend), G = the floor across the bands at that moment (for Base Hill).",
    "CREDIT": "Stefan Mazur - https://github.com/S-Mazu/WirePatches",
    "ISFVSN": "2",
    "CATEGORIES": ["Effect"],
    "INPUTS": [
        {"NAME": "inputImage", "TYPE": "image"},
        {"NAME": "stateImage", "TYPE": "image"},
        {"NAME": "bandBlend", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0}
    ]
}*/

const float HIST_COLS = 7200.0;
const float PX_HIST = 66.0;
const float PX_SHARED = 65.0;
const float PX_FLOOR = 67.0;

vec4 stateAt(float i) {
    return IMG_NORM_PIXEL(stateImage, vec2(i + 0.5, 0.5) / IMG_SIZE(stateImage));
}

vec4 stateAt1(float i) {
    return IMG_NORM_PIXEL(stateImage, vec2(i + 0.5, 1.5) / IMG_SIZE(stateImage));
}

void main() {
    vec2 size = RENDERSIZE;                                              // the size of this node, at least 7200 x 64
    vec2 px = floor(isf_FragNormCoord * size);
    if (px.x > HIST_COLS - 0.5 || px.y > 63.5) { gl_FragColor = vec4(0.0); return; }
    vec4 old = IMG_NORM_PIXEL(inputImage, (px + 0.5) / size);
    if (!(old.r >= 0.0 && old.r < 10.0 && old.g >= 0.0 && old.g < 10.0)) old = vec4(0.0);   // NaN guard, undefined memory
    vec4 h = stateAt(PX_HIST);
    float last = h.r, now = h.g;
    float span = now - last;                                             // columns to write this frame
    if (!(span >= 0.0 && span <= HIST_COLS)) span = HIST_COLS;
    // is there a column c with last < c <= now and c mod 7200 == this column?
    float d = mod(px.x - (last + 1.0), HIST_COLS);
    if (d < span - 0.5) {
        // Band Blend: the band takes in its neighbours with a Gaussian weight (sigma up to 3 bands), so a swing runs
        // through several lines; weights are normalised, so a broad level stays as high as it was
        float n = clamp(floor(stateAt(PX_SHARED).b + 0.5), 1.0, 64.0);
        float sigma = 3.0 * clamp(bandBlend, 0.0, 1.0);
        // below 60 fps one frame spans several columns: interpolate from the last frame's values to this frame's
        float t = (d + 1.0) / max(span, 1.0);
        float sum = 0.0, wsum = 0.0;
        for (int j = -6; j <= 6; j++) {
            float bj = px.y + float(j);
            if (bj < 0.0 || bj > n - 0.5) continue;
            float wj = sigma > 0.01 ? exp(-0.5 * float(j * j) / (sigma * sigma)) : (j == 0 ? 1.0 : 0.0);
            vec4 s1 = stateAt1(bj + 1.0);
            float v = mix(s1.r, s1.b, t);
            if (!(v >= 0.0 && v < 10.0)) v = 0.0;
            sum += wj * v;
            wsum += wj;
        }
        float lvl = wsum > 1e-5 ? sum / wsum : 0.0;
        vec4 f4 = stateAt(PX_FLOOR);
        float fl = mix(f4.g, f4.r, t);
        if (!(lvl >= 0.0 && lvl < 10.0)) lvl = 0.0;                      // NaN guards
        if (!(fl >= 0.0 && fl < 10.0)) fl = 0.0;
        gl_FragColor = vec4(lvl, fl, 0.0, 1.0);
    } else {
        gl_FragColor = old;
    }
}
