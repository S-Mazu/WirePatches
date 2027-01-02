/*{
  "DESCRIPTION": "Take On Me: draws the clip with a pencil, a needle or an ink brush, redrawn at its own pace",
  "CREDIT": "Stefan Mazur, https://github.com/S-Mazu/WirePatches",
  "ISFVSN": "2",
  "CATEGORIES": ["Effect"],
  "INPUTS": [
    { "NAME": "inputImage", "TYPE": "image" },
    { "NAME": "maskImage", "TYPE": "image" },
    { "NAME": "plainImage", "TYPE": "image" },
    { "NAME": "scale", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 10.0 },
    { "NAME": "clockM", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 60.0 },
    { "NAME": "clockS", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 60.0 },
    { "NAME": "clockMs", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1000.0 },
    { "NAME": "beats", "TYPE": "float", "DEFAULT": 0.0, "MIN": -1000000.0, "MAX": 1000000.0 },
    { "NAME": "drawingRate", "TYPE": "float", "DEFAULT": 12.0, "MIN": 1.0, "MAX": 60.0 },
    { "NAME": "beatSync", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "drawingsPerBeat", "TYPE": "float", "DEFAULT": 4.0, "MIN": 0.0, "MAX": 16.0 },
    { "NAME": "cutoutOn", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "sceneryOpacity", "TYPE": "float", "DEFAULT": 0.25, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "lineThreshold", "TYPE": "float", "DEFAULT": 0.5, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "shadowLift", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "lineWidth", "TYPE": "float", "DEFAULT": 0.01, "MIN": 0.003, "MAX": 0.06 },
    { "NAME": "lineJitter", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "lineColor", "TYPE": "color", "DEFAULT": [0.125, 0.125, 0.125, 1.0] },
    { "NAME": "hatchingThreshold", "TYPE": "float", "DEFAULT": 0.5, "MIN": 0.0, "MAX": 1.0 },
    { "NAME": "strokeLook", "TYPE": "float", "DEFAULT": 0.0, "MIN": 0.0, "MAX": 2.0 },
    { "NAME": "background", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 2.0 },
    { "NAME": "frameOn", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 1.0 }
  ],
  "PASSES": [
    { "TARGET": "state", "PERSISTENT": true, "FLOAT": true, "WIDTH": "24", "HEIGHT": "1" },
    { "TARGET": "held", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "rowMax", "PERSISTENT": true, "FLOAT": true, "WIDTH": "1", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "colMax", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "1" },
    { "TARGET": "bars", "PERSISTENT": true, "FLOAT": true, "WIDTH": "4", "HEIGHT": "1" },
    { "TARGET": "sm1", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "sm2", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "sm3", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "level", "PERSISTENT": true, "FLOAT": true, "WIDTH": "1", "HEIGHT": "1" },
    { "TARGET": "tens", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "tensH", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "flow", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "dogA", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "lineA", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "dogB", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "lineB", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "longness", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "ink", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))),1.0)" },
    { "TARGET": "pack", "PERSISTENT": true, "FLOAT": true, "WIDTH": "2.0*max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/4.0),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/4.0),1.0)" },
    { "TARGET": "blurH", "PERSISTENT": true, "FLOAT": true, "WIDTH": "2.0*max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/4.0),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/4.0),1.0)" },
    { "TARGET": "blur", "PERSISTENT": true, "FLOAT": true, "WIDTH": "2.0*max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/4.0),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/4.0),1.0)" },
    { "TARGET": "shadeMap", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/4.0),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/4.0),1.0)" },
    { "TARGET": "marks", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/2.0),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/2.0),1.0)" },
    { "TARGET": "brushPath", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/2.0),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/2.0),1.0)" },
    { "TARGET": "near0", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/2.0),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/2.0),1.0)" },
    { "TARGET": "near1", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/2.0),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/2.0),1.0)" },
    { "TARGET": "near2", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/2.0),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/2.0),1.0)" },
    { "TARGET": "near3", "PERSISTENT": true, "FLOAT": true, "WIDTH": "max(floor($WIDTH*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/2.0),1.0)", "HEIGHT": "max(floor($HEIGHT*min(1.0,min(1080.0/$HEIGHT,3840.0/$WIDTH))/2.0),1.0)" },
    { "TARGET": "drawing", "PERSISTENT": true, "FLOAT": true },
    {}
  ]
}*/

// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2027 Stefan Mazur. Additional permission for Resolume: see LICENSE-EXCEPTION.md in the repository.
//
// Written from the papers, no code taken over:
// - lines: flow-based difference of Gaussians. H. Kang, S. Lee, C. Chui, "Flow-Based Image Abstraction", 2009;
//   J. E. Kyprianidis, J. Doellner, "Image Abstraction by Structure Adaptive Filtering", 2008
// - a second run over the picture with the lines laid on it closes gaps (Kang 2009)
// - long lines are drawn heavier, short ones dropped: D. DeCarlo, A. Santella, "Stylization and Abstraction of
//   Photographs", 2002
// - scratches: single strokes on a grid, laid along the lines. A. Hertzmann, "Painterly Rendering with Curved Brush
//   Strokes of Multiple Sizes", 1998, and "A Survey of Stroke-Based Rendering", 2003
// - Line Jitter: the place where a line is read is shifted by noise. M. Nienhaus, J. Doellner, "Sketchy Drawings", 2004
// - grooves in a scratch: noise stretched along the stroke. B. Cabral, L. Leedom, "Imaging Vector Fields Using Line
//   Integral Convolution", 1993
// - ink brush: bristles that run out of ink one by one. S. Strassmann, "Hairy Brushes", 1986; texture laid along the length
//   of a stroke: R. Kalnins et al., "Coherent Stylized Silhouettes", 2003; the nearest line of every place by jump flooding:
//   G. Rong, T.-S. Tan, "Jump Flooding in GPU with Applications to Voronoi Diagram and Distance Transform", 2006
//
// Arena allows 32 textures in one shader: 3 images and 29 buffers, so there is no room for another pass with a buffer.
// The clip is taken over only when a new drawing starts (pass "held"); everything else is drawn from that buffer.
// The finished drawing is kept (pass "drawing"). Between two drawings the passes in front of it do nothing, unless
// a control was moved.
// Lengths marked "px" are pixels of a 720 line picture at Scale 1 (360 px = 1 scene unit).

const float HATCH_MAX = 12.0;        // the hatching is redrawn at most this often per second, more would flicker
const float PX = 360.0;
const float JITTER = 48.0;           // px, span of the shift at Line Jitter 1
const float BROAD = 3.0;             // width of the brush against the pencil
const float SWEEP = 330.0;           // px, size of the patches in which a brush stroke stays; longer lines are cut
const float CELL_PX = 15.0;          // grid of the scratches, one per cell

float safe(float x, float lo, float hi, float d) { return x >= lo ? (x <= hi ? x : hi) : (x < lo ? lo : d); }   // d for NaN
float scl() { return safe(scale, 0.05, 1000.0, 1.0); }
float k(vec2 s) { return 0.5 * s.y * scl() / PX; }      // texels per px in a buffer of size s
float sst(float a, float b, float x) { float t = clamp((x - a) / (b - a), 0.0, 1.0); return t * t * (3.0 - 2.0 * t); }
float gs(float x, float s) { return exp(-x * x / (2.0 * s * s)); }
float hash(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }
float gauss(vec3 p) { return (hash(p) + hash(p + 17.3) + hash(p + 41.9) - 1.5) * 2.0; }
float vnoise(vec2 p, float seed) {
    vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(vec3(i, seed)), hash(vec3(i + vec2(1.0, 0.0), seed)), f.x),
               mix(hash(vec3(i + vec2(0.0, 1.0), seed)), hash(vec3(i + 1.0, seed)), f.x), f.y);
}
float labL(vec3 c) {
    c = clamp(c, 0.0, 1.0);
    c = mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
    float y = dot(c, vec3(0.2126, 0.7152, 0.0722));
    return y > 0.008856 ? 116.0 * pow(y, 1.0 / 3.0) - 16.0 : 903.3 * y;
}

// float buffers are not filtered by Wire: nearest (n) and bilinear (b) reads, p in texels
vec4 n_held(vec2 p, vec2 s) { return IMG_NORM_PIXEL(held, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 n_sm1(vec2 p, vec2 s) { return IMG_NORM_PIXEL(sm1, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 n_sm2(vec2 p, vec2 s) { return IMG_NORM_PIXEL(sm2, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 n_sm3(vec2 p, vec2 s) { return IMG_NORM_PIXEL(sm3, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 b_sm3(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_sm3(i, s), n_sm3(i + vec2(1.0, 0.0), s), f.x), mix(n_sm3(i + vec2(0.0, 1.0), s), n_sm3(i + 1.0, s), f.x), f.y); }
vec4 n_tens(vec2 p, vec2 s) { return IMG_NORM_PIXEL(tens, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 b_tens(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_tens(i, s), n_tens(i + vec2(1.0, 0.0), s), f.x), mix(n_tens(i + vec2(0.0, 1.0), s), n_tens(i + 1.0, s), f.x), f.y); }
vec4 n_tensH(vec2 p, vec2 s) { return IMG_NORM_PIXEL(tensH, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 b_tensH(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_tensH(i, s), n_tensH(i + vec2(1.0, 0.0), s), f.x), mix(n_tensH(i + vec2(0.0, 1.0), s), n_tensH(i + 1.0, s), f.x), f.y); }
vec4 n_flow(vec2 p, vec2 s) { return IMG_NORM_PIXEL(flow, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 n_dogA(vec2 p, vec2 s) { return IMG_NORM_PIXEL(dogA, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 b_dogA(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_dogA(i, s), n_dogA(i + vec2(1.0, 0.0), s), f.x), mix(n_dogA(i + vec2(0.0, 1.0), s), n_dogA(i + 1.0, s), f.x), f.y); }
vec4 n_lineA(vec2 p, vec2 s) { return IMG_NORM_PIXEL(lineA, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 b_lineA(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_lineA(i, s), n_lineA(i + vec2(1.0, 0.0), s), f.x), mix(n_lineA(i + vec2(0.0, 1.0), s), n_lineA(i + 1.0, s), f.x), f.y); }
vec4 n_dogB(vec2 p, vec2 s) { return IMG_NORM_PIXEL(dogB, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 b_dogB(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_dogB(i, s), n_dogB(i + vec2(1.0, 0.0), s), f.x), mix(n_dogB(i + vec2(0.0, 1.0), s), n_dogB(i + 1.0, s), f.x), f.y); }
vec4 n_lineB(vec2 p, vec2 s) { return IMG_NORM_PIXEL(lineB, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 b_lineB(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_lineB(i, s), n_lineB(i + vec2(1.0, 0.0), s), f.x), mix(n_lineB(i + vec2(0.0, 1.0), s), n_lineB(i + 1.0, s), f.x), f.y); }
vec4 n_longness(vec2 p, vec2 s) { return IMG_NORM_PIXEL(longness, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 n_ink(vec2 p, vec2 s) { return IMG_NORM_PIXEL(ink, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 b_ink(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_ink(i, s), n_ink(i + vec2(1.0, 0.0), s), f.x), mix(n_ink(i + vec2(0.0, 1.0), s), n_ink(i + 1.0, s), f.x), f.y); }
// Arena allows a shader 32 textures, so pack, blurH and blur hold two quarter size pictures each: A on the left, B on the right
vec4 n_packA(vec2 p, vec2 s) { return IMG_NORM_PIXEL(pack, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / (s * vec2(2.0, 1.0))); }
vec4 n_packB(vec2 p, vec2 s) { return IMG_NORM_PIXEL(pack, (clamp(floor(p), vec2(0.0), s - 1.0) + vec2(s.x, 0.0) + 0.5) / (s * vec2(2.0, 1.0))); }
vec4 b_packB(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_packB(i, s), n_packB(i + vec2(1.0, 0.0), s), f.x), mix(n_packB(i + vec2(0.0, 1.0), s), n_packB(i + 1.0, s), f.x), f.y); }
vec4 n_blurAH(vec2 p, vec2 s) { return IMG_NORM_PIXEL(blurH, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / (s * vec2(2.0, 1.0))); }
vec4 n_blurBH(vec2 p, vec2 s) { return IMG_NORM_PIXEL(blurH, (clamp(floor(p), vec2(0.0), s - 1.0) + vec2(s.x, 0.0) + 0.5) / (s * vec2(2.0, 1.0))); }
vec4 b_blurBH(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_blurBH(i, s), n_blurBH(i + vec2(1.0, 0.0), s), f.x), mix(n_blurBH(i + vec2(0.0, 1.0), s), n_blurBH(i + 1.0, s), f.x), f.y); }
vec4 n_blurA(vec2 p, vec2 s) { return IMG_NORM_PIXEL(blur, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / (s * vec2(2.0, 1.0))); }
vec4 b_blurA(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_blurA(i, s), n_blurA(i + vec2(1.0, 0.0), s), f.x), mix(n_blurA(i + vec2(0.0, 1.0), s), n_blurA(i + 1.0, s), f.x), f.y); }
vec4 n_blurB(vec2 p, vec2 s) { return IMG_NORM_PIXEL(blur, (clamp(floor(p), vec2(0.0), s - 1.0) + vec2(s.x, 0.0) + 0.5) / (s * vec2(2.0, 1.0))); }
vec4 b_blurB(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_blurB(i, s), n_blurB(i + vec2(1.0, 0.0), s), f.x), mix(n_blurB(i + vec2(0.0, 1.0), s), n_blurB(i + 1.0, s), f.x), f.y); }
vec4 n_shadeMap(vec2 p, vec2 s) { return IMG_NORM_PIXEL(shadeMap, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }
vec4 b_shadeMap(vec2 p, vec2 s) { vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i; return mix(mix(n_shadeMap(i, s), n_shadeMap(i + vec2(1.0, 0.0), s), f.x), mix(n_shadeMap(i + vec2(0.0, 1.0), s), n_shadeMap(i + 1.0, s), f.x), f.y); }
float ld() { return 1.0 - safe(lineThreshold, 0.0, 1.0, 0.5); }   // 0 = few lines, 1 = many
float thin() { return exp2((ld() - 0.5) * 3.0); }          // low Line Threshold: weaker edges count
float keepFrom() { return 0.40 - (ld() - 0.5) * 0.7; }   // and shorter lines stay
// Dark places brighter, black and white stay: logarithmic curve, its slope at black is limited (a power curve would only raise noise there)
float lifted(float l) {
    float a = exp2(5.5 * safe(shadowLift, 0.0, 1.0, 0.0)) - 1.0;
    return a < 1e-3 ? l : 100.0 * log(1.0 + a * l * 0.01) / log(1.0 + a);
}
// The persistent buffers feed themselves: one invalid value would stay for ever, so every read is checked.
// Written as "inside the range", which is false for NaN and infinity alike.
bool valid(float x, float lo, float hi) { return x >= lo && x <= hi; }
float st(int i) { float v = IMG_NORM_PIXEL(state, vec2((float(i) + 0.5) / 24.0, 0.5)).r; return valid(v, -1e8, 1e8) ? v : 0.0; }
float bar(int i) { return IMG_NORM_PIXEL(bars, vec2((float(i) + 0.5) / 4.0, 0.5)).r; }   // left, right, bottom, top (share)

// what the drawing depends on besides the clip; a change calls for a new pass over the same picture
float look(int i) {
    vec2 h = IMG_SIZE(plainImage);
    float v = i == 0 ? scale : i == 1 ? lineThreshold : i == 2 ? shadowLift : i == 3 ? lineWidth : i == 4 ? hatchingThreshold
            : i == 5 ? sceneryOpacity : i == 6 ? frameOn : i < 11 ? bar(i - 7) : i == 11 ? h.x : i == 12 ? h.y : i == 13 ? strokeLook : lineJitter;
    return safe(v, -1e6, 1e6, 0.0);
}

// keeps a position inside the picture between black bars, so that they leave no edge
vec2 inside(vec2 p, vec2 s) {
    if (frameOn > 0.5) return p;
    vec2 m = vec2(max(12.0 * k(s), 4.0));       // the edge of a film is frayed
    vec2 lo = vec2(bar(0), bar(2)) * s, hi = s - vec2(bar(1), bar(3)) * s;
    return clamp(p, lo + m, hi - m);
}
float lumAt(vec2 p, vec2 s, int it) {
    if (it == 0) return lifted(n_held(inside(p, s), s).r);
    if (it == 1) return n_sm1(p, s).r;
    return n_sm2(p, s).r;
}
// bilateral filter: flattens skin, cloth and film grain, keeps edges
float bilateral(vec2 p, vec2 s, int it) {
    float c = lumAt(p, s, it), a = 0.0, w = 0.0, q = k(s);
    for (int y = -4; y <= 4; y++) for (int x = -4; x <= 4; x++) {
        vec2 o = vec2(float(x), float(y));
        if (dot(o, o) > 20.5) continue;
        float v = lumAt(p + o * q, s, it);
        float g = gs(length(o), 5.0) * gs(v - c, 3.1);
        a += g * v; w += g;
    }
    return a / w;
}
bool brushed() { return strokeLook >= 1.5; }
float drawnWidth() { return safe(lineWidth, 0.003, 1.0, 0.01) * (brushed() ? BROAD : 1.0); }   // a brush is broader than a pencil
float toLevel() { return 90.0 / max(IMG_NORM_PIXEL(level, vec2(0.5)).r, 15.0); }
float lineSigma() { return 1.7 * clamp(drawnWidth() / 0.01, 0.3, 6.0); }
float lumLine(vec2 p, vec2 s, int run) {
    float v = b_sm3(p, s).r;
    return run == 0 ? v : v * (1.0 - 0.8 * sst(0.9, 2.0, b_lineA(p, s).r));
}
// difference of Gaussians across the edge
float across(vec2 p, vec2 s, int run) {
    vec2 t = n_flow(p, s).rg, nrm = vec2(-t.y, t.x);
    float se = lineSigma(), sk = se * 1.6, st_ = max(sk * 2.2 / 8.0, 0.5), a = 0.0, b = 0.0, wa = 0.0, wb = 0.0, q = k(s);
    for (int i = -8; i <= 8; i++) {
        float x = float(i) * st_, v = lumLine(p + nrm * x * q, s, run), ga = gs(x, se), gb = gs(x, sk);
        a += ga * v; wa += ga; b += gb * v; wb += gb;
    }
    return (b / wb - a / wa) * toLevel();
}
float src(vec2 p, vec2 s, int which) {
    if (which == 0) return b_dogA(p, s).r;
    if (which == 1) return b_dogB(p, s).r;
    return sst(0.9, 2.0, b_lineB(p, s).r * thin());
}
vec2 flowAt(vec2 p, vec2 s, vec2 ref) {
    vec2 q = p - 0.5, i = floor(q) + 0.5, f = q + 0.5 - i, sum = vec2(0.0);
    for (int y = 0; y < 2; y++) for (int x = 0; x < 2; x++) {
        vec2 o = vec2(float(x), float(y)), t = n_flow(i + o, s).rg, w = mix(1.0 - f, f, o);
        sum += (dot(t, ref) < 0.0 ? -t : t) * w.x * w.y;
    }
    float m = length(sum);
    return m > 1e-3 ? sum / m : ref;
}
// Gaussian average along the edge
float along(vec2 p, vec2 s, int which, float sigma, float stepPx, int n) {
    float a = src(p, s, which), w = 1.0, q = k(s) * stepPx;
    vec2 t0 = n_flow(p, s).rg;
    for (int d = 0; d < 2; d++) {
        vec2 v = d == 0 ? t0 : -t0, x = p;
        for (int i = 1; i <= n; i++) {
            x += v * q;
            v = flowAt(x, s, v);
            float g = gs(float(i) * stepPx, sigma);
            a += g * src(x, s, which); w += g;
        }
    }
    return a / w;
}
vec3 tensor(vec2 p, vec2 s) {
    float q = max(k(s), 1.0), v[9]; int j = 0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { v[j] = b_sm3(p + vec2(float(x), float(y)) * q, s).r; j++; }
    float gx = (v[2] + 2.0 * v[5] + v[8] - v[0] - 2.0 * v[3] - v[6]) * 0.25;
    float gy = (v[6] + 2.0 * v[7] + v[8] - v[0] - 2.0 * v[1] - v[2]) * 0.25;
    return vec3(gx * gx, gx * gy, gy * gy);
}
vec3 flowOf(vec3 e) {
    float l1 = 0.5 * (e.x + e.z + sqrt((e.x - e.z) * (e.x - e.z) + 4.0 * e.y * e.y));
    vec2 t = e.x < e.z ? vec2(l1 - e.x, -e.y) : vec2(-e.y, l1 - e.z);   // of the two equal forms the one without cancellation
    float m = length(t);
    return vec3(m > 1e-6 ? t / m : vec2(0.0, 1.0), sqrt(max(l1, 0.0)));
}

bool scratched() { return strokeLook > 0.5 && strokeLook < 1.5; }


// Line Jitter: a random shift, new with every drawing; the same field for both looks. x and result in px
vec2 jitterAt(vec2 x) {
    float a = safe(lineJitter, 0.0, 1.0, 0.0), sd = st(0);
    if (a <= 0.0) return vec2(0.0);
    vec2 w = vec2(vnoise(x / 95.0 + 40.0, sd + 0.5), vnoise(x / 95.0 + 90.0, sd + 7.5)) - 0.5
           + 0.3 * (vec2(vnoise(x / 38.0 + 140.0, sd + 13.5), vnoise(x / 38.0 + 190.0, sd + 21.5)) - 0.5);
    return w * a * JITTER;
}

// One scratch of a needle: u along, v across, ln half length, hw half width (px). Width swells and shrinks, the edges break
// out, the ends are blunt with a burr, grooves run along the stroke, some emulsion stays in it, sometimes the needle went twice.
float needle(float u, float v, float ln, float hw, vec3 id) {
    float aa = max(0.55, 0.5 / k(RENDERSIZE)), r = hash(id + 31.0);
    float e = abs(u) / ln;
    if (e > 1.15) return 0.0;
    float w = hw * (0.55 + 0.9 * vnoise(vec2(u / 11.0, 3.0), id.x * 1.3 + id.y * 7.7 + id.z));
    w *= 1.0 + 0.5 * r * sst(0.7, 0.95, e);
    if (hash(id + 37.0) < 0.15) {                    // a second track beside the first
        float off = w * (1.1 + 0.8 * hash(id + 41.0));
        v = abs(v + 0.5 * off) < abs(v - 0.5 * off) ? v + 0.5 * off : v - 0.5 * off; w *= 0.45;
    }
    float side = v < 0.0 ? 11.0 : 57.0, sd = id.x * 3.1 + id.y * 5.3 + id.z;
    float ragged = (vnoise(vec2(u / 1.9, side), sd) - 0.5) * 1.6 + (vnoise(vec2(u / 5.5, side + 9.0), sd) - 0.6) * 1.8;
    float body = 1.0 - sst(-aa, aa, abs(v) - w - ragged * clamp(w / 4.0, 0.3, 1.0));
    body *= 1.0 - sst(-aa, aa, abs(u) - ln + 2.5 * vnoise(vec2(v / 1.5, side), sd + 3.0));
    float groove = vnoise(vec2(u / 34.0, v / 1.7 + 60.0), sd + 5.0);
    float rest = vnoise(vec2(u / 3.2 + 30.0, v / 1.6 + 80.0), sd + 9.0);
    float deep = sst(1.2, 4.0, w);                   // fine scratches have no room for grooves
    return body * (1.0 - 0.6 * deep * sst(0.6, 0.85, groove)) * (1.0 - 0.75 * sst(0.74, 0.86, rest));
}

// Lines as single scratches: every cell of a grid holds one straight stroke along the line it meets (pass "marks")
float cellPx(vec2 sz) { return max(CELL_PX * clamp(safe(lineWidth, 0.003, 1.0, 0.01) / 0.012, 1.0, 2.6), 1.02 * max(360.0 * 2.0 / (scl() * sz.y), 360.0 * 2.0 * RENDERSIZE.x / (RENDERSIZE.y * scl() * sz.x))); }
float scratches(vec2 x) {
    vec2 sz = IMG_SIZE(marks), h = IMG_SIZE(ink), hf = IMG_SIZE(flow), mid = floor(0.5 * sz);
    float C = cellPx(sz), best = 0.0, kh = k(h);
    vec2 c0 = floor(x / C);
    for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) {
        vec2 c = c0 + vec2(float(i), float(j)), tx = (c + mid + 0.5) / sz;
        if (tx.x <= 0.0 || tx.y <= 0.0 || tx.x >= 1.0 || tx.y >= 1.0) continue;
        vec3 q = IMG_NORM_PIXEL(marks, tx).rgb;
        if (!(q.b > 0.15)) continue;
        vec2 p0 = (c + q.rg) * C, at = p0 * kh + 0.5 * h;
        vec3 id = vec3(c + 500.0, st(0));
        float heavy = n_ink(at, h).g, ln = C * mix(0.75, 1.25, hash(id + 1.0));
        vec2 d = n_flow(at / h * hf, hf).rg;
        float a = radians(7.0) * gauss(id + 2.0); d = mat2(cos(a), sin(a), -sin(a), cos(a)) * d;
        vec2 e0 = p0 - d * ln, e1 = p0 + d * ln; e0 += jitterAt(e0); e1 += jitterAt(e1);
        vec2 m = 0.5 * (e0 + e1), dd = e1 - e0; float L = max(0.5 * length(dd), 1.0); dd /= 2.0 * L;
        vec2 r0 = x - m;
        float hw = max(0.5 * 360.0 * safe(lineWidth, 0.003, 1.0, 0.01), 0.7) * (0.75 + 0.45 * heavy) * mix(0.7, 1.35, hash(id + 4.0));
        best = max(best, needle(dot(r0, dd), dot(r0, vec2(-dd.y, dd.x)), L, hw, id) * min(1.0, 0.45 + q.b));
    }
    return best;
}

// A stroke of an ink brush: u from its start, v across, L length, hw half width (px). It begins wet and swells; towards the
// end the ink runs out (past: way beyond a place where the line breaks off, rounds the outline there): it turns lighter, one bristle after the other stops, and the ground shows through in streaks.
float brush(float u, float v, float L, float hw, float sd, float past) {
    float aa = max(0.55, 0.5 / k(RENDERSIZE)), t = clamp(u / L, 0.0, 1.0);
    float w = hw * mix(0.35, 1.0, sst(0.0, 0.35, t)) * mix(1.0, 0.6, sst(0.55, 1.0, t)) * (0.8 + 0.4 * vnoise(vec2(u / 60.0, 5.0), sd));
    float over = max(max(-u, u - L), 0.0);                                // beyond the ends: round start, open end
    float d = past > 0.0 ? length(vec2(v, past)) : u > L ? max(abs(v), over) : length(vec2(v, over));
    float side = v < 0.0 ? 11.0 : 57.0, dry = clamp((t - 0.3) / 0.7, 0.0, 1.0);
    float body = 1.0 - sst(-aa, aa, d - w - (vnoise(vec2(u / 22.0, side), sd) - 0.5) * (0.5 + 2.5 * dry) * min(w / 5.0, 1.0));
    float hair = 0.65 * vnoise(vec2(u / 70.0, v / 1.5 + 60.0), sd + 5.0) + 0.35 * vnoise(vec2(u / 28.0, v / 0.8 + 90.0), sd + 9.0);
    hair -= 0.16 * sst(0.5, 1.0, abs(v) / max(w, 0.1));                   // the outer bristles run dry first
    float left = 1.0 - sst(-0.07, 0.07, mix(-0.1, 0.72, dry) - hair);    // ink left in this bristle
    return body * left * mix(1.0, 0.55, dry * dry);
}

// Where a stroke is cut: patches with wavy edges, a line that crosses into the next one is taken up anew there
vec2 sweep(vec2 x) { return floor((x + 150.0 * (vec2(vnoise(x / 170.0 + 20.0, 3.0), vnoise(x / 170.0 + 70.0, 8.0)) - 0.5)) / SWEEP + 0.37); }
// onto the middle of the line: x in px, d along the line
vec2 centred(vec2 x, vec2 d, vec2 h, float kh, out float top) {
    vec2 nr = vec2(-d.y, d.x); float rr = 0.5 * lineSigma(), sum = 0.0, n = 1e-4; top = 0.0;
    for (int i = -3; i <= 3; i++) { float e = float(i) * rr, f = n_ink((x + nr * e) * kh + 0.5 * h, h).r; top = max(top, f); f *= max(n_lineB((x + nr * e) * kh + 0.5 * h, h).r, 0.0); f *= f; sum += f * e; n += f; }
    return x + nr * sum / n;
}
vec2 flowPx(vec2 x, vec2 ref) { vec2 s = IMG_SIZE(flow); return flowAt(x * k(s) + 0.5 * s, s, ref); }
// does a stroke end at z (on the way v)? No line any more, the next patch, or a sharp bend. c: z on the middle of the line
bool ends(vec2 z, vec2 v, vec2 cell, vec2 h, float kh, out vec2 c) {
    float f; c = centred(z, v, h, kh, f);
    return f < 0.2 || any(notEqual(sweep(c), cell)) || dot(flowPx(c + v * 9.0, v), flowPx(c - v * 9.0, v)) < 0.6;
}
vec4 n_path(vec2 p, vec2 s) { return IMG_NORM_PIXEL(brushPath, (clamp(floor(p), vec2(0.0), s - 1.0) + 0.5) / s); }

// half width of a stroke of length L: short ones are made with the tip
float brushHalf(float L) { return 180.0 * drawnWidth() * mix(0.22, 1.0, sst(10.0, 220.0, L)); }

// A seed is a cell of brushPath on the middle of a line. How far x lies outside its stroke; u, v, L, past of x in it
float toStroke(vec2 x, vec2 seed, vec2 s, out vec4 uvL) {
    vec3 b = n_path(seed, s).rgb; uvL = vec4(0.0, 1e4, 1.0, 0.0);
    if (!(abs(b.g) > 1.0)) return 1e6;
    vec2 c = (seed - 0.5 * s) / k(s), hf = IMG_SIZE(flow), d = n_flow(seed / s * hf, hf).rg;
    c += vec2(-d.y, d.x) * b.b; if (b.g < 0.0) d = -d;
    vec2 q = x - c; float L = abs(b.g);
    float past = max(abs(dot(q, d)) - 3.0, 0.0);
    uvL = vec4(b.r + dot(q, d), dot(q, vec2(-d.y, d.x)), L, b.r > 6.0 && b.r < L - 6.0 ? past : 0.0);
    return length(q) - brushHalf(L);
}
// Neighbours along a stroke measure its ends a little differently: their average counts, and who stands alone drops out
vec3 balanced(vec2 w, vec2 s) {
    vec3 b = IMG_NORM_PIXEL(marks, w / s).rgb; float L = abs(b.g), q = k(s), n = 0.0, met = 0.0;
    if (!(L > 1.0)) return vec3(0.0);
    vec2 hf = IMG_SIZE(flow), d = n_flow(w / s * hf, hf).rg; if (b.g < 0.0) d = -d;
    vec2 nr = vec2(-d.y, d.x); vec3 sum = vec3(0.0); float st_ = max(2.5 * q, 1.0);
    for (int i = -6; i <= 6; i++) {
        vec3 c; vec2 z; float a = 1e9;
        for (int j = -2; j <= 2; j++) {                                  // the place on the line next to this one
            vec2 y = floor(w + d * float(i) * st_ + nr * float(j)) + 0.5; vec3 g = IMG_NORM_PIXEL(marks, clamp(y, vec2(0.5), s - 0.5) / s).rgb;
            if (abs(g.g) > 1.0 && abs(g.b) < a) { a = abs(g.b); c = g; z = y; }
        }
        if (a > 1e8) continue;
        met += gs(float(i), 3.0);
        vec2 e = n_flow(z / s * hf, hf).rg, to = (z - w) / q + vec2(-e.y, e.x) * c.b; if (c.g < 0.0) e = -e; float Li = abs(c.g);
        float g = gs(float(i), 3.0) * step(0.5, dot(e, d)) * step(abs(Li - L), 0.3 * L + 8.0) * step(abs(c.r - dot(to, d) - b.r), 0.2 * L + 6.0);
        sum += g * vec3(c.r - dot(to, d), Li, dot(to, nr)); n += g;
    }
    if (n < max(2.0, 0.5 * met)) return vec3(0.0);
    sum /= n;
    return vec3(sum.r, b.g < 0.0 ? -sum.g : sum.g, b.g < 0.0 ? -sum.b : sum.b);
}
vec2 brushLine(vec2 x) {                     // amount of ink, heaviness of the line
    vec2 s = IMG_SIZE(near3), q = x * k(s) + 0.5 * s, i0 = floor(q - 0.5) + 0.5, got = vec2(0.0);
    for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
        vec3 c = IMG_NORM_PIXEL(near3, clamp(i0 + vec2(float(i), float(j)), vec2(0.5), s - 0.5) / s).rgb; vec4 a;
        if (!(c.b > 0.5)) continue;
        if (toStroke(x, c.rg, s, a) > 3.0) continue;
        vec2 cell = sweep((c.rg - 0.5 * s) / k(s)), h = IMG_SIZE(ink);
        float v = brush(a.x, a.y, a.z, brushHalf(a.z), cell.x * 3.1 + cell.y * 7.7 + 50.0, a.w);
        vec2 f = 1.0 - abs(q - i0 - vec2(float(i), float(j)));
        got += vec2(v, n_ink(c.rg / s * h, h).g) * f.x * f.y;
    }
    return got;
}

// hatching: clusters of parallel strokes on a jittered grid, each stroke tapered, its pressure follows the shade
float hatching(vec2 x, float seed) {       // x in px from the centre of the frame
    const float CELL = 46.0;
    vec2 c0 = floor(x / CELL), sz = IMG_SIZE(shadeMap);
    vec2 toTex = vec2(k(sz));
    float here = clamp(b_shadeMap(x * toTex + 0.5 * sz, sz).r, 0.0, 1.0);
    if (here < 0.03 && !brushed()) return 0.0;
    float best = 0.0;
    for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) {
        vec2 c = c0 + vec2(float(i), float(j));
        vec3 id = vec3(c + 500.0, seed);
        vec2 ctr = (c + 0.5) * CELL + (vec2(hash(id), hash(id + 3.1)) - 0.5) * 32.0;
        float s = clamp(n_shadeMap(ctr * toTex + 0.5 * sz, sz).r, 0.0, 1.0);
        if (s < 0.12 || hash(id + 7.7) > 0.35 + 0.75 * s) continue;
        float a = radians(52.0 + 9.0 * gauss(id + 11.0));
        vec2 dir = vec2(cos(a), sin(a)), r = x - ctr;
        float u = dot(r, dir), v = dot(r, vec2(-dir.y, dir.x));
        float cnt = 5.0 + floor(hash(id + 13.0) * 5.0), gap = 7.0 * (1.25 - 0.5 * s);
        float n0 = floor(v / gap + 0.5 * cnt + 0.5);
        for (int m = -1; m <= 1; m++) {
            float n = n0 + float(m);
            if (n < 0.0 || n >= cnt) continue;
            vec3 is = id + vec3(n * 1.7, n * 2.3, 19.0);
            float ln = mix(38.0, 84.0, hash(is)) * (1.0 - 0.35 * abs(n - 0.5 * cnt) / cnt);
            float t = (u - 7.0 * gauss(is + 1.0)) / ln;
            if (abs(t) > 0.5) continue;
            float off = (n - 0.5 * cnt) * gap + 1.1 * gauss(is + 2.0) + 3.5 * gauss(is + 5.0) * (1.0 - 4.0 * t * t);
            float at = here;
            if (brushed()) {                     // a brush stroke stays whole: the shade at its middle counts
                at = clamp(n_shadeMap((ctr + dir * 7.0 * gauss(is + 1.0) + vec2(-dir.y, dir.x) * off) * toTex + 0.5 * sz, sz).r, 0.0, 1.0);
                if (at < 0.12) continue;
            }
            float pr = mix(0.45, 1.0, hash(is + 8.0)) * min(1.0, at * 1.5) * (1.0 - pow(abs(2.0 * t), 3.0) * 0.7);
            float wd = mix(0.5, 1.1, sst(0.3, 0.8, pr)), aa = max(0.6, 0.5 / k(RENDERSIZE));
            if (scratched()) best = max(best, min(1.0, 0.5 + pr) * needle(t * ln, v - off, 0.5 * ln, 1.0 + 0.5 * pr, is));
            else if (brushed()) best = max(best, min(1.0, 0.55 + pr) * brush(t * ln + 0.5 * ln, v - off, ln, 1.9 + 1.3 * pr, is.x * 3.1 + is.y * 7.7 + is.z, 0.0));
            else best = max(best, pr * (1.0 - sst(wd - 0.5 * aa, wd + aa, abs(v - off))));
        }
    }
    return best;
}

void main() {
    vec2 uv = isf_FragNormCoord, s = RENDERSIZE, p = uv * s;
    vec4 o = vec4(0.0, 0.0, 0.0, 1.0);
    float q = k(s);

    if (PASSINDEX == 0) {
        // 0 number of the drawing, 1 new drawing?, 2 number of the hatching, 3 seconds since it was redrawn,
        // 4 time, 5 share of the current drawing that has passed, 6 beat step, 7 frame time, 8 draw in this frame?,
        // 9 to 23 what the drawing depends on
        float now = safe(clockM * 60.0 + clockS + clockMs * 0.001, 0.0, 3600.0, 0.0);
        float dt = mod(now - st(4) + 3600.0, 3600.0); dt = min(dt, 0.5);   // slow frames must not stop the clock
        float rate = safe(drawingRate, 0.0, 1000.0, 12.0), ph = st(5) + dt * rate;
        float stp = floor(safe(beats, -1e6, 1e6, 0.0) * safe(drawingsPerBeat, 0.0, 64.0, 4.0) + 0.001);
        bool fresh = beatSync > 0.5 ? abs(stp - st(6)) > 0.5 : (ph >= 1.0 || rate > 59.5);
        float since = min(st(3) + dt, 10.0);
        bool due = fresh && since >= 0.97 / HATCH_MAX;
        int i = int(floor(p.x));
        o.r = i == 0 ? mod(st(0) + (fresh ? 1.0 : 0.0), 9973.0) : i == 1 ? (fresh ? 1.0 : 0.0)
            : i == 2 ? mod(st(2) + (due ? 1.0 : 0.0), 977.0) : i == 3 ? (due ? 0.0 : since)
            : i == 4 ? now : i == 5 ? fract(ph) : i == 6 ? stp : i == 7 ? dt : 0.0;
        if (i == 8) {
            bool work = fresh || !valid(IMG_NORM_PIXEL(drawing, vec2(0.5)).a, 0.5, 1.5);
            for (int j = 0; j < 15; j++) work = work || abs(look(j) - st(9 + j)) > 1e-6;
            o.r = work ? 1.0 : 0.0;
        } else if (i > 8 && i < 24) o.r = look(i - 9);
    } else if (PASSINDEX == 1) {           // held: brightness and mask of the clip at the start of the drawing
        vec4 old = IMG_NORM_PIXEL(held, uv);
        if (st(1) > 0.5 || !valid(old.b, 0.5, 1.5) || !valid(old.r, 0.0, 100.5) || !valid(old.g, 0.0, 1.0)) {
            vec3 c = vec3(0.0); float m = 0.0;
            bool cut = cutoutOn > 0.5;             // the detection delivers the clip together with its mask, but only while it runs
            for (int y = 0; y < 2; y++) for (int x = 0; x < 2; x++) {
                vec2 w = uv + (vec2(float(x), float(y)) - 0.5) * 0.5 / s;
                vec4 t = cut ? IMG_NORM_PIXEL(inputImage, w) : IMG_NORM_PIXEL(plainImage, w);
                c += t.rgb * 0.25; m += IMG_NORM_PIXEL(maskImage, w).r * 0.25;
            }
            o = vec4(safe(labL(c), 0.0, 100.0, 0.0), cut ? safe(m, 0.0, 1.0, 0.0) : 1.0, 1.0, 1.0);
        } else o = vec4(old.rgb, 1.0);
    } else if (PASSINDEX == 2) {           // lit samples per row
        vec2 h = IMG_SIZE(held); float n = 0.0;
        for (int i = 0; i < 256; i++) n += step(4.0, IMG_NORM_PIXEL(held, vec2((float(i) + 0.5) / 256.0, uv.y)).r);
        o.r = n;
    } else if (PASSINDEX == 3) {           // lit samples per column
        float n = 0.0;
        for (int i = 0; i < 256; i++) n += step(4.0, IMG_NORM_PIXEL(held, vec2(uv.x, (float(i) + 0.5) / 256.0)).r);
        o.r = n;
    } else if (PASSINDEX == 4) {           // black bars: shrink at once, grow slowly (short dark shots are no bars)
        int i = int(floor(p.x)); bool col = i < 2;
        float n = col ? IMG_SIZE(colMax).x : IMG_SIZE(rowMax).y, j = 0.0;
        for (int a = 0; a < 2048; a++) {
            j = float(a);
            if (j > 0.45 * n) { j = 0.0; break; }        // nothing lit up to the middle: a black picture, not a bar
            float c = (j + 0.5) / n; if (i == 1 || i == 3) c = 1.0 - c;
            if ((col ? IMG_NORM_PIXEL(colMax, vec2(c, 0.5)).r : IMG_NORM_PIXEL(rowMax, vec2(0.5, c)).r) >= 2.0) break;
        }
        j /= n;
        vec4 old = IMG_NORM_PIXEL(bars, uv);
        bool first = !valid(old.b, 0.5, 1.5) || !valid(old.r, 0.0, 0.5) || !valid(old.g, 0.0, 100.0);
        float wait = first ? 9.0 : (j > old.r + 0.003 ? old.g + st(7) : 0.0);
        o = vec4(j < old.r || wait > 2.0 ? j : old.r, wait > 2.0 ? 0.0 : wait, 1.0, 1.0);
    } else if (PASSINDEX < 28 && st(8) < 0.5) {   // the drawing stands: nothing to do
    } else if (PASSINDEX == 5) o.r = bilateral(p, s, 0);
    else if (PASSINDEX == 6) o.r = bilateral(p, s, 1);
    else if (PASSINDEX == 7) o.r = bilateral(p, s, 2);
    else if (PASSINDEX == 8) {             // bright level of the figure: 95 % of it is darker
        float lo = 0.0, hi = 100.0;
        for (int b = 0; b < 8; b++) {
            float mid = 0.5 * (lo + hi), n = 0.0, d = 0.0, n1 = 0.0;
            for (int y = 0; y < 27; y++) for (int x = 0; x < 48; x++) {
                vec2 w = (vec2(float(x), float(y)) + 0.5) / vec2(48.0, 27.0);
                float v = IMG_NORM_PIXEL(sm3, w).r, m = step(0.5, IMG_NORM_PIXEL(held, w).g);
                n += m; d += m * step(v, mid); n1 += step(v, mid);
            }
            float sh = n > 26.0 ? d / n : n1 / 1296.0;
            if (sh < 0.95) lo = mid; else hi = mid;
        }
        o.r = 0.5 * (lo + hi);
    } else if (PASSINDEX == 9) o.rgb = tensor(p, s);
    else if (PASSINDEX == 10 || PASSINDEX == 11) {
        vec3 a = vec3(0.0); float w = 0.0, calm = brushed() ? clamp(37.0 * drawnWidth(), 1.0, 3.0) : 1.0;   // a brush turns slowly
        for (int i = -8; i <= 8; i++) {
            float g = gs(float(i), 4.0);
            a += g * (PASSINDEX == 10 ? b_tens(p + vec2(float(i) * q * calm, 0.0), s).rgb : b_tensH(p + vec2(0.0, float(i) * q * calm), s).rgb); w += g;
        }
        o.rgb = PASSINDEX == 10 ? a / w : flowOf(a / w);
    } else if (PASSINDEX == 12) o.r = across(p, s, 0);
    else if (PASSINDEX == 13) o.r = along(p, s, 0, 6.0, 1.0, 12);
    else if (PASSINDEX == 14) o.r = across(p, s, 1);
    else if (PASSINDEX == 15) o.r = max(n_lineA(p, s).r, 0.5 * along(p, s, 1, 7.0, 1.0, 14));
    else if (PASSINDEX == 16) o.r = along(p, s, 2, 30.0, 2.0, 30);
    else if (PASSINDEX == 17) {            // line, heaviness, crumbs
        float d = n_lineB(p, s).r * thin(), sup = 0.0, lo = keepFrom();
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++)          // the long steps along the edge leave a fine pattern
            sup += n_longness(p + vec2(float(x), float(y)), s).r * (x == 0 ? 2.0 : 1.0) * (y == 0 ? 2.0 : 1.0) / 16.0;
        float raw = sst(0.9, 2.0, d), keep = sst(lo, lo + 0.2, sup);
        o.rgb = vec3(max(raw, sst(0.3, 0.9, d) * sst(lo + 0.05, lo + 0.25, sup)) * keep, sst(0.68, 0.92, sup), raw * (1.0 - keep));
    } else if (PASSINDEX >= 18 && PASSINDEX <= 20) {
        vec2 hs = s * vec2(0.5, 1.0), c = p; bool left = p.x < hs.x; if (!left) c.x -= hs.x;       // A or B
        if (PASSINDEX == 18) {             // quarter size: A line, crumbs, brightness, B brightness, mask
            vec2 h = IMG_SIZE(ink); vec3 a = vec3(0.0);
            for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) {
                vec2 w = c / hs + (vec2(float(x), float(y)) - 1.5) / h;
                vec3 f = IMG_NORM_PIXEL(ink, w).rgb; float v = IMG_NORM_PIXEL(sm3, w).r * toLevel();
                a += (left ? vec3(f.r, f.b, v) : vec3(v, IMG_NORM_PIXEL(held, w).g, 0.0)) / 16.0;
            }
            o.rgb = a;
        } else {                           // softened, along x and along y
            vec3 sg = left ? vec3(34.0, 8.0, 16.0) : vec3(6.0, 6.0, 6.0), a = vec3(0.0), w = vec3(0.0); bool first = PASSINDEX == 19;
            for (int i = -18; i <= 18; i++) {
                float x = float(i) * (left ? 4.0 : 1.0);
                vec2 d = c + (first ? vec2(x * q, 0.0) : vec2(0.0, x * q));
                vec3 v = left ? (first ? n_packA(d, hs).rgb : n_blurAH(d, hs).rgb) : (first ? b_packB(d, hs).rgb : b_blurBH(d, hs).rgb);
                vec3 g = exp(-x * x / (2.0 * sg * sg)); a += g * v; w += g;
            }
            o.rgb = a / w;
        }
    } else if (PASSINDEX == 21) {          // where the hatching goes: dark places near lines, and the crumbs
        vec3 a = n_blurA(p, s).rgb, b = n_blurB(p, s).rgb;
        vec2 x = (p - 0.5 * s) / q; float seed = st(2), hd = 1.0 - safe(hatchingThreshold, 0.0, 1.0, 0.5);   // 0 = no hatching
        float near = clamp(a.r / (brushed() ? 0.07 * BROAD : 0.07) * mix(0.3, 1.7, hd), 0.0, 1.0);
        float sh = sst(0.0, 20.0, 72.0 * hd - b.r) * near * 0.95
                 + sst(0.08, 0.22, a.g) * sst(0.0, 22.0, 66.0 - b.r) * 0.6;
        float gp = (vnoise(x / 95.0, seed) + 0.5 * vnoise(x / 47.0 + 9.0, seed + 3.0) - 0.75) / 0.25;
        sh *= sst(-1.0, 0.3, gp) * sst(0.0, 0.05, hd);
        o.r = clamp(sh, 0.0, 1.0) * sst(0.15, 0.45, b.g);
    } else if (PASSINDEX == 22) {          // scratches, one per cell: place on the line (share of the cell), strength
        if (scratched()) {
            vec2 h = IMG_SIZE(ink), c = floor(p) - floor(0.5 * s); float C = cellPx(s), kh = k(h), top = 0.0; vec2 at = vec2(0.5);
            bool used = all(lessThan(abs(c + 0.5) * C * kh, 0.5 * h + 3.0 * C * kh));       // most cells lie outside the picture
            if (used) for (int y = 0; y < 8; y++) for (int x = 0; x < 8; x++) {
                vec2 w = (vec2(float(x), float(y)) + 0.5) / 8.0;
                float f = n_ink((c + w) * C * kh + 0.5 * h, h).r, sc = f * (0.8 + 0.2 * hash(vec3(c + w * 8.0 + 300.0, st(0))));
                if (sc > top) { top = sc; at = w; }
            }
            if (top > 0.15) {                       // onto the middle of the line; a cell that only touches its edge stays empty
                vec2 hf = IMG_SIZE(flow); float rr = 0.75 * lineSigma();
                for (int g = 0; g < 3; g++) {
                    vec2 q0 = (c + at) * C, d = n_flow((q0 * kh + 0.5 * h) / h * hf, hf).rg, nr = vec2(-d.y, d.x);
                    float sum = 0.0, n = 1e-4;
                    for (int i = -4; i <= 4; i++) { float e = float(i) * rr, f = n_ink((q0 + nr * e) * kh + 0.5 * h, h).r; f *= f; sum += f * e; n += f; }
                    at += nr * sum / n / C;
                }
                if (at.x < -0.12 || at.y < -0.12 || at.x > 1.12 || at.y > 1.12) top = 0.0;
            }
            o.rgb = vec3(at, min(top, 1.0));
        }
        else if (brushed()) {              // brush strokes: for places on a line the distance from the start of the stroke, its
                                           // length (negative: the flow runs towards the start), the way to the middle of the line
            vec2 h = IMG_SIZE(ink), x = (p - 0.5 * s) / q, hf = IMG_SIZE(flow), d = n_flow(uv * hf, hf).rg; float kh = k(h), top;
            vec2 c = x; c = centred(c, d, h, kh, top);
            if (top > 0.3) {
                c = centred(c, d, h, kh, top); float e = dot(c - x, vec2(-d.y, d.x));
                if (abs(e) * q < 0.9) {
                    vec2 cell = sweep(c), at[2], mids[18]; int seen[2]; float len[2]; const float STEP = 6.0;
                    for (int g = 0; g < 2; g++) {
                        vec2 v = g == 0 ? d : -d, y = c; float n = 0.0;
                        for (int i = 0; i < 9; i++) mids[g * 9 + i] = y;
                        seen[g] = 0;
                        for (int i = 0; i < 72; i++) {
                            vec2 z;
                            if (ends(y + v * STEP, v, cell, h, kh, z)) {    // the exact place of the end, not the last full step
                                float a = 0.0, b = STEP;
                                for (int j = 0; j < 5; j++) { float m = 0.5 * (a + b); if (ends(y + v * m, v, cell, h, kh, z)) b = m; else a = m; }
                                n += a; y += v * a; break;
                            }
                            n += length(z - y); y = z; v = flowPx(z, v);
                            if (i < 8) { mids[g * 9 + i + 1] = y; seen[g] = i + 1; }
                        }
                        at[g] = y; len[g] = n;
                    }
                    float L = len[0] + len[1]; bool fwd = dot(at[0] - at[1], vec2(0.45, -0.89)) > 0.0;   // from the top, from the left
                    {                                // swing: the middle of the line averaged along the stroke
                        vec2 m = c; float w = 1.0; int both = min(seen[0], seen[1]);
                        for (int i = 1; i <= both; i++) { float g = gs(float(i), 3.5) * clamp(min(len[0], len[1]) / STEP - float(i), 0.0, 1.0); m += g * (mids[i] + mids[9 + i]); w += 2.0 * g; }
                        e = dot(m / w - x, vec2(-d.y, d.x));
                    }
                    if (L > 20.0 + 1.1 * 360.0 * drawnWidth()) o.rgb = vec3(fwd ? len[1] : len[0], fwd ? L : -L, e);
                }
            }
        }
    } else if (PASSINDEX == 23) {          // the measurements of a stroke balanced along it
        if (brushed()) o.rgb = balanced(p, s);
    } else if (PASSINDEX >= 24 && PASSINDEX <= 27) {   // the nearest stroke of every place: from wide steps to single ones
        if (brushed()) {
            float far = (brushHalf(1e3) * 1.2 + 4.0) * q / 2.5, m = 1e5, e; int n = PASSINDEX - 24;
            far = max(floor(pow(max(far, 1.0), 1.0 - float(n) / 3.0) + 0.5), 1.0);
            vec3 best = vec3(0.0); vec4 a;
            for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) {
                vec2 w = clamp(p + vec2(float(x), float(y)) * far, vec2(0.5), s - 0.5), z = w / s;
                vec3 c = n == 0 ? vec3(w, abs(n_path(w, s).g) > 1.0 ? 1.0 : 0.0) : n == 1 ? IMG_NORM_PIXEL(near0, z).rgb : n == 2 ? IMG_NORM_PIXEL(near1, z).rgb : IMG_NORM_PIXEL(near2, z).rgb;
                if (!(c.b > 0.5)) continue;
                e = toStroke((p - 0.5 * s) / q, c.rg, s, a);
                if (e < m) { m = e; best = vec3(c.rg, 1.0); }
            }
            o.rgb = best;
        }
    } else if (PASSINDEX == 28) {          // the finished drawing: amount of pencil
        vec4 old = IMG_NORM_PIXEL(drawing, uv);
        if (st(8) < 0.5) { gl_FragColor = vec4(safe(old.r, 0.0, 1.0, 0.0), 0.0, 0.0, old.a); return; }
        vec2 h = IMG_SIZE(ink), x = (uv - 0.5) * s / k(s), a = uv * h - jitterAt(x) * k(h);
        float seed = st(2);
        vec3 f = b_ink(a, h).rgb;
        float l = f.r, dl = 0.0, r = 1.0 * k(h);
        for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) if (i * j == 0) dl = max(dl, b_ink(a + vec2(float(i), float(j)) * r, h).r);
        vec2 qs = IMG_SIZE(blur) * vec2(0.5, 1.0);
        vec3 ba = b_blurA(uv * qs, qs).rgb, bb = b_blurB(uv * qs, qs).rgb;
        float v = b_sm3(uv * h, h).r * toLevel();
        float spot = sst(13.0, 22.0, ba.b - v) * sst(0.0, 20.0, 60.0 - v);
        float line = max(l * (0.5 + 0.5 * f.g), dl * f.g), heavy = f.g;
        if (scratched()) {
            line = scratches(x); heavy = line > 0.0 ? sst(0.0, 0.5, b_ink(uv * h, h).g + dl) : 0.0;
            vec2 g = vec2(dot(x, vec2(0.62, 0.79)), dot(x, vec2(-0.79, 0.62)));
            spot = sst(0.42, 0.58, spot + 0.5 * (vnoise(x / 3.0, seed + 31.0) - 0.5)) * (1.0 - 0.6 * sst(0.5, 0.75, vnoise(vec2(g.x / 30.0, g.y / 1.3), seed + 33.0)));
        }
        else if (brushed()) {
            vec2 b = brushLine(x - jitterAt(x)); line = b.x; heavy = b.y;
            vec2 g = vec2(dot(x, vec2(0.62, 0.79)), dot(x, vec2(-0.79, 0.62)));
            { float vs = mix(v, bb.r, 0.75); spot = sst(13.0, 22.0, ba.b - vs) * sst(0.0, 20.0, 60.0 - vs); };      // from the softened picture: round edges, no specks
            spot = sst(0.38, 0.62, spot + 0.3 * (vnoise(vec2(g.x / 26.0, g.y / 2.2), seed + 31.0) - 0.5));
        }
        float fig = sst(0.15, 0.45, bb.g);
        float inkv = max(max(line, spot * 0.9), 0.8 * hatching(x, seed)) * fig;
        inkv = max(inkv, line * heavy * safe(sceneryOpacity, 0.0, 1.0, 0.25) * (1.0 - fig));
        if (frameOn < 0.5) {
            vec2 m = vec2(12.0 * k(s)) / s, a0 = uv - vec2(bar(0), bar(2)), a1 = 1.0 - vec2(bar(1), bar(3)) - uv;
            vec2 e = smoothstep(0.7 * m, 1.1 * m, a0) * smoothstep(0.7 * m, 1.1 * m, a1);
            inkv *= e.x * e.y;
        }
        float gr = (vnoise(x / 1.7, seed + 5.0) + vnoise(x / 1.1 + 7.0, seed + 8.0) - 1.0) * 2.4;
        o.r = clamp(inkv * (1.0 + (strokeLook > 0.5 ? 0.05 : 0.2) * gr), 0.0, 1.0);
    } else {
        float inkv = safe(IMG_NORM_PIXEL(drawing, uv).r, 0.0, 1.0, 0.0);
        vec3 pen = vec3(safe(lineColor.r, 0.0, 1.0, 0.125), safe(lineColor.g, 0.0, 1.0, 0.125), safe(lineColor.b, 0.0, 1.0, 0.125));
        inkv *= safe(lineColor.a, 0.0, 1.0, 1.0);
        float bg = safe(background, 0.0, 2.0, 1.0);          // 0 off, 1 paper, 2 film
        o = bg > 0.5 ? vec4(mix(vec3(bg > 1.5 ? 0.0 : 0.969), pen, inkv), 1.0) : vec4(pen * inkv, inkv);
    }
    gl_FragColor = o;
}
